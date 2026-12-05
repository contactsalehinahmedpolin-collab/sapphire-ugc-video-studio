import math
import hashlib
import itertools
import json
import os
import time
from pathlib import Path
from PIL import Image, ImageFont
from .models import Product, Matrix, Template, Rates, PRESETS
from .compliance import audit
from .io import EngineError, read_json, write_json
from .media import overlay, render_scene, assemble, duration
from .providers import VIDEO_PROVIDERS, VOICE_PROVIDERS, IMAGE_PROVIDERS


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_product(path):
    path = Path(path).resolve()
    product = Product.model_validate(read_json(path))
    def asset(value):
        p = (path.parent / value).resolve()
        if not p.is_file():
            raise EngineError('Brand asset is missing; paths resolve relative to product.json')
        return str(p)
    product.images = [asset(p) for p in product.images]
    product.brand.logo = asset(product.brand.logo)
    product.brand.font = asset(product.brand.font)
    try:
        for p in [*product.images, product.brand.logo]:
            with Image.open(p) as im:
                im.verify()
        ImageFont.truetype(product.brand.font, 24)
    except (OSError, ValueError):
        raise EngineError('Invalid brand image or font') from None
    return product


def make_plan(product, template, matrix, count, preset, mode, rates):
    if not 1 <= count <= 200:
        raise EngineError('Count must be between 1 and 200')
    if preset not in PRESETS or mode not in ('local', 'paid'):
        raise EngineError('Unknown preset or mode')
    combinations = list(itertools.product(matrix.hooks, matrix.angles, matrix.avatars, matrix.ctas))
    if count > len(combinations):
        raise EngineError(f'Matrix has only {len(combinations)} unique variants; expand it or reduce count')
    if mode == 'paid' and any(s.duration > 10 for s in template.scenes):
        raise EngineError('Paid video scenes must be at most 10 seconds; split longer scenes')
    report = audit(product, matrix, template)
    costs_known = mode == 'local' or (rates.configured and rates.video_per_second > 0 and rates.voice_per_1000_characters > 0)
    variants = []
    # Spread requested subsets across the whole matrix rather than filling only the first hook.
    indices = [i * len(combinations) // count for i in range(count)]
    for i, index in enumerate(indices):
        hook, claim, avatar, cta = combinations[index]
        texts = {'hook': hook, 'product': product.name, 'benefit': claim, 'cta': cta}
        scenes = [dict(s.model_dump(), text=texts[s.slot]) for s in template.scenes]
        billable_seconds = sum(6 if s.duration <= 6 else 8 if s.duration <= 8 else 10 for s in template.scenes)
        chars = sum(len(s['text']) for s in scenes)
        estimated = billable_seconds * rates.video_per_second + chars / 1000 * rates.voice_per_1000_characters if mode == 'paid' else 0
        variants.append({'id': f'video-{i+1:03}', 'avatar': avatar.model_dump(), 'scenes': scenes,
                         'estimate_usd': round(estimated, 6) if costs_known else None, 'estimated_billable_video_seconds': billable_seconds if mode == 'paid' else 0})
    assets = {p: digest(p) for p in [*product.images, product.brand.logo, product.brand.font]}
    return {'version': 1, 'mode': mode, 'preset': preset, 'count': count, 'variants': variants,
            'template': template.model_dump(), 'product': product.model_dump(), 'asset_sha256': assets,
            'compliance': report, 'rates': rates.model_dump(),
            'estimated_total_usd': round(sum(v['estimate_usd'] for v in variants), 6) if costs_known else None,
            'actual_total_usd': None, 'cost_note': 'Operator-rate estimate; actual invoices must be reconciled. Analysis excluded.',
            'rates_missing': mode == 'paid' and (not rates.configured or rates.video_per_second <= 0 or rates.voice_per_1000_characters <= 0)}


def record(path, **data):
    with Path(path).open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(timestamp=time.time(), **data)) + '\n')
        f.flush()
        os.fsync(f.fileno())


def run_batch(plan, out, config=None, dry_run=True, max_cost=None, preview=False):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    lock = out / '.batch.lock'
    try:
        descriptor = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise EngineError('Batch directory is busy. After a crash, verify no worker is running before removing .batch.lock') from None
    os.close(descriptor)
    try:
        return _run(plan, out, config or {}, dry_run, max_cost, preview)
    finally:
        lock.unlink(missing_ok=True)


def _run(plan, out, config, dry_run, max_cost, preview):
    fingerprint = hashlib.sha256(json.dumps({'plan': plan, 'preview': preview, 'voice_id': config.get('ELEVENLABS_VOICE_ID') if plan['mode'] == 'paid' else None}, sort_keys=True).encode()).hexdigest()
    existing = out / 'plan.json'
    if existing.exists() and read_json(existing).get('fingerprint') != fingerprint:
        raise EngineError('Batch inputs changed; choose a new output directory')
    write_json(existing, dict(plan, fingerprint=fingerprint, preview=preview))
    for variant in plan['variants']:
        folder = out / variant['id']
        folder.mkdir(exist_ok=True)
        write_json(folder / 'compliance.json', plan['compliance'])
        write_json(folder / 'script.json', variant)
    summary = {'count': plan['count'], 'rendered': 0, 'rejected': 0, 'failed': 0, 'dry_run': dry_run,
               'estimated_total_usd': None if plan['rates_missing'] else plan['estimated_total_usd'], 'actual_total_usd': None,
               'rates_missing': plan['rates_missing'],
               'publish_ready': False, 'review_required': True}
    if not plan['compliance']['text_gate_passed']:
        summary['rejected'] = plan['count']
        write_json(out / 'batch.json', summary)
        return summary
    if dry_run:
        write_json(out / 'batch.json', summary)
        return summary
    product = Product.model_validate(plan['product'])
    size = PRESETS[plan['preset']]
    if preview:
        size = tuple(int(x / 3) for x in size)
    video, voice = None, None
    if plan['mode'] == 'paid':
        if plan['rates_missing'] or max_cost is None or not math.isfinite(max_cost) or max_cost < 0 or plan['rates']['video_per_second'] <= 0 or plan['rates']['voice_per_1000_characters'] <= 0:
            raise EngineError('Paid rendering requires configured rates and --max-cost-usd')
        if plan['estimated_total_usd'] > max_cost:
            raise EngineError('Batch estimate exceeds maximum cost; no provider calls made')
        video = VIDEO_PROVIDERS['fal'](config)
        voice = VOICE_PROVIDERS['elevenlabs'](config)
    ledger = out / 'costs.jsonl'
    for variant in plan['variants']:
        folder = out / variant['id']
        final = folder / 'video.mp4'
        if final.exists() and (folder / 'render.json').exists():
            summary['rendered'] += 1
            continue
        try:
            clips = []
            for i, scene in enumerate(variant['scenes']):
                png, clip = folder / f'scene-{i:02}.png', folder / f'scene-{i:02}.mp4'
                clips.append(clip)
                if clip.exists():
                    continue
                # Never pass original transcript or product image to video generation.
                bg, speech = folder / f'background-{i:02}.mp4', folder / f'voice-{i:02}.mp3'
                if video and not bg.exists():
                    receipt = folder / f'video-job-{i:02}.json'
                    # Submission marker makes ambiguous network failures fail closed.
                    pending = folder / f'video-submit-{i:02}.pending'
                    if pending.exists() and not receipt.exists():
                        raise EngineError('Ambiguous video submission; reconcile provider dashboard before removing pending marker')
                    if not receipt.exists():
                        record(ledger, variant=variant['id'], scene=i, provider='fal', status='submitted_or_uncertain',
                               estimated_usd=round((6 if scene['duration'] <= 6 else 8 if scene['duration'] <= 8 else 10) * plan['rates']['video_per_second'], 6), actual_usd=None)
                    pending.touch()
                    video.generate('Silent lifestyle background. No text, logos, products, medical imagery or customer endorsements. ' +
                                   variant['avatar']['description'] + '. Composition: ' + scene['visual'],
                                   scene['duration'], '9:16' if size[1] > size[0] else '16:9', bg, receipt)
                if voice and not speech.exists():
                    pending = folder / f'voice-submit-{i:02}.pending'
                    if pending.exists():
                        raise EngineError('Ambiguous voice request; reconcile provider dashboard before removing pending marker')
                    record(ledger, variant=variant['id'], scene=i, provider='elevenlabs', status='submitted_or_uncertain',
                           estimated_usd=round(len(scene['text']) / 1000 * plan['rates']['voice_per_1000_characters'], 6), actual_usd=None)
                    pending.touch()
                    voice.generate(scene['text'], speech)
                if voice and duration(speech) > scene['duration'] - .05:
                    raise EngineError('Voice exceeds scene timing; shorten copy or extend template in a new batch')
                locked_image = folder / f'pack-{i:02}.image'
                IMAGE_PROVIDERS['locked']().prepare(Path(product.images[i % len(product.images)]), locked_image)
                overlay(png, product, locked_image, scene['text'], scene['slot'], size, transparent=bool(video))
                render_scene(png, clip, scene['duration'], size, bg if video else None, speech if voice else None, preview)
            assemble(clips, final)
            measured = duration(final)
            if abs(measured - plan['template']['duration']) > .15:
                final.unlink(missing_ok=True)
                raise EngineError('Output duration mismatch')
            write_json(folder / 'render.json', {'duration': measured, 'width': size[0], 'height': size[1],
                       'mode': plan['mode'], 'voice': 'elevenlabs' if voice else 'none (silent local demo)',
                       'estimate_usd': variant['estimate_usd'], 'actual_usd': 0 if not video else None,
                       'publish_ready': False, 'manual_visual_review_required': True})
            record(ledger, variant=variant['id'], status='rendered', estimated_usd=variant['estimate_usd'],
                   actual_usd=0 if not video else None, billable_event=False)
            (folder / 'error.json').unlink(missing_ok=True)
            summary['rendered'] += 1
        except Exception as exc:
            summary['failed'] += 1
            safe = str(exc) if isinstance(exc, EngineError) else 'Render failed; inspect local assets or provider dashboard'
            write_json(folder / 'error.json', {'error': safe})
        write_json(out / 'batch.json', summary)
    if plan['mode'] == 'local':
        summary['actual_total_usd'] = 0
    write_json(out / 'batch.json', summary)
    return summary
