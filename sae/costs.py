"""Operator pricing, conservative approval checks, append-only attempt ledger."""
import csv
import json
import os
from decimal import Decimal
from pathlib import Path
from .common import Error, number, save, stamp

LEDGER_FIELDS = ['variant_id', 'backend', 'model', 'units', 'usd', 'timestamp', 'event', 'job_id', 'actual_usd']
MODELS = {'image': 'fal-ai/flux/schnell', 'clip': 'fal-ai/ltx-2.3/image-to-video',
          'tts': 'fal-ai/elevenlabs/tts/multilingual-v2'}


def clip_seconds(seconds):
    if seconds > 10:
        raise Error('fal scenes must be at most 10 seconds; split the format shot')
    return 6 if seconds <= 6 else 8 if seconds <= 8 else 10


def tasks(plan):
    items = []
    for v in plan['variants']:
        prompt_prefix = ('Fictional AI presenter, no customer experience or endorsements. No text, logos, '
                         'packaging, products, medical imagery or physical outcome comparisons. ')
        for i, shot in enumerate(plan['format']['shots']):
            prompt = prompt_prefix + v['avatar']['description'] + '. ' + shot['visual'] + '. ' + v['broll']
            items.append({'variant_id': v['id'], 'kind': 'image', 'name': f'image-{i:02}.png', 'units': 1,
                          'model': MODELS['image'], 'prompt': prompt, 'shot': i, 'references': []})
            items.append({'variant_id': v['id'], 'kind': 'clip', 'name': f'clip-{i:02}.mp4',
                          'units': clip_seconds(shot['duration_s']), 'duration_s': shot['duration_s'],
                          'model': MODELS['clip'], 'prompt': prompt + ' Silent background, natural camera motion.', 'shot': i,
                          'references': [{'file': f'image-{i:02}.png', 'role': 'unbranded_start_frame'}]})
        spoken = ' '.join(v['lines'][s['slot']] for s in plan['format']['shots'])
        items.append({'variant_id': v['id'], 'kind': 'tts', 'name': 'voice.mp3', 'units': len(spoken),
                      'model': MODELS['tts'], 'prompt': spoken})
    return items


def estimate(plan, pricing, backend):
    if backend not in ['prompt-pack', 'fal', 'higgsfield']:
        raise Error('Unknown backend')
    result = {'backend': backend, 'images': 0, 'clips': 0, 'seconds': 0, 'tts_characters': 0,
              'usd': 0.0, 'pricing_configured': True, 'models': MODELS,
              'cost_basis': 'Operator estimate, not an invoice. Actual vendor charges UNKNOWN until reconciled.'}
    all_tasks = tasks(plan)
    result['images'] = sum(t['kind'] == 'image' for t in all_tasks)
    result['clips'] = sum(t['kind'] == 'clip' for t in all_tasks)
    result['seconds'] = sum(t['units'] for t in all_tasks if t['kind'] == 'clip')
    result['tts_characters'] = sum(t['units'] for t in all_tasks if t['kind'] == 'tts')
    if backend == 'prompt-pack':
        result['cost_basis'] = 'No API calls. Manual generation costs excluded and UNKNOWN.'
        return result
    if backend == 'higgsfield':
        result['models'] = {kind: 'Operator-selected MCP model (UNKNOWN)' for kind in MODELS}
    rates = pricing.get('backends', {}).get(backend, {})
    valid = rates.get('configured') is True
    for key in ['image_usd', 'clip_second_usd', 'tts_character_usd']:
        value = rates.get(key)
        if value is not None:
            number(value, key)
        valid = valid and isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    if not valid:
        result.update(usd=None, pricing_configured=False)
        return result
    result['usd'] = float(sum((Decimal(str(t['units'])) * Decimal(str(rate_for(t, rates))) for t in all_tasks), Decimal(0)))
    result['usd'] = round(result['usd'], 8)
    return result


def rate_for(task, rates):
    return rates[{'image': 'image_usd', 'clip': 'clip_second_usd', 'tts': 'tts_character_usd'}[task['kind']]]


def approve(estimate_, amount):
    if not estimate_['pricing_configured'] or estimate_['usd'] is None:
        raise Error('Configure positive backend rates in pricing.yaml before spending')
    if amount is None:
        raise Error('Paid rendering requires --approve-cost at least equal to the estimate')
    number(amount, 'approved cost')
    if Decimal(str(amount)) < Decimal(str(estimate_['usd'])):
        raise Error('Approved cost is below the batch estimate; no generation started')


def ledger(path, task, usd, event, job_id=''):
    path = Path(path)
    exists = path.exists()
    with path.open('a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow({'variant_id': task['variant_id'], 'backend': 'fal', 'model': task['model'],
                         'units': task['units'], 'usd': f'{usd:.8f}', 'timestamp': stamp(),
                         'event': event, 'job_id': job_id, 'actual_usd': 'UNKNOWN'})
        f.flush(); os.fsync(f.fileno())
