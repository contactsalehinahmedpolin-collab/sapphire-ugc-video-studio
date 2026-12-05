"""Deterministic variant matrix; no generated or inferred benefit claims."""
import random
import math
import json
import hashlib
from pathlib import Path
from .common import Error, words, save, csv_write, number
from .config import read_format, read_kit
from .compliance import allowed_claims, audit


def jaccard(a, b):
    a, b = set(words(a)), set(words(b))
    return len(a & b) / len(a | b) if a or b else 1.0


def dedupe(lines, threshold=.8):
    kept = []
    for line in lines:
        if not any(jaccard(line, other) > threshold for other in kept):
            kept.append(line)
    return kept


def variants(format_, kit, n):
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 200:
        raise Error('Choose 1–200 variants (30–200 for a production batch)')
    axes = [dedupe(kit['hooks']), dedupe(allowed_claims(kit)), kit['avatars'], dedupe(kit['ctas'])]
    total = math.prod(len(axis) for axis in axes)
    if total < n:
        raise Error(f'Only {total} unique combinations remain after deduplication; expand the kit')
    # Sample mixed-radix indices; never materialize a potentially huge Cartesian product.
    selected = random.Random(0).sample(range(total), n)
    results = []
    for i, index in enumerate(selected):
        choices = []
        for axis in reversed(axes):
            index, digit = divmod(index, len(axis))
            choices.append(axis[digit])
        hook, claim, avatar, cta = reversed(choices)
        lines = {'hook_line': hook, 'problem_line': kit['problem_line'], 'product_shot': kit['product_line'],
                 'benefit_line': claim, 'social_proof_line': kit['social_proof_line'], 'cta_line': cta}
        content_id = hashlib.sha256(json.dumps([format_['id'], lines, avatar], sort_keys=True).encode()).hexdigest()[:10]
        results.append({'id': f'v{i+1:04}-{content_id}', 'lines': lines, 'avatar': avatar,
                        'broll': kit.get('broll', 'Unbranded tabletop, no text or people')})
    return results


def plan(format_path, kit_path, n, out):
    out = Path(out)
    if (out / 'variants.json').exists():
        raise Error('Output already contains a plan; use a fresh directory')
    format_, kit = read_format(format_path), read_kit(kit_path)
    items = variants(format_, kit, n)
    out.mkdir(parents=True, exist_ok=True)
    # Relative source path makes the checked-in demo portable between clones.
    import os
    kit['_path'] = os.path.relpath(kit['_path'], out.resolve())
    value = {'version': 1, 'format': format_, 'kit': kit, 'variants': items}
    save(out / 'variants.json', value)
    rows = [dict(variant_id=v['id'], avatar=v['avatar']['id'], **v['lines']) for v in items]
    csv_write(out / 'variants.csv', rows, ['variant_id', 'avatar', *items[0]['lines']])
    for v in items:
        save(out / 'compliance' / (v['id'] + '.json'), audit(v, kit, format_))
    return value


def read_plan(path):
    from .common import load
    value = load(path)
    if value.get('version') != 1 or not isinstance(value.get('variants'), list) or not value['variants']:
        raise Error('Invalid plan')
    kit_path = (Path(path).resolve().parent / value['kit']['_path']).resolve()
    current = read_kit(kit_path)
    # Lock copy, approved claims and all asset digests; changing the source requires re-planning.
    snapshot = dict(value['kit']); snapshot['_path'] = str(kit_path)
    if current != snapshot:
        raise Error('Brand kit changed after planning; make a new plan')
    value['kit']['_path'] = str(kit_path)
    # Validate format and variants even if someone edited a plan between commands.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as temp:
        p = Path(temp) / 'format.yaml'; save(p, value['format']); read_format(p)
    ids = set()
    for v in value['variants']:
        if not isinstance(v, dict) or not isinstance(v.get('id'), str) or not __import__('re').fullmatch(r'v\d{4}-[a-f0-9]{10}', v['id']) or v['id'] in ids:
            raise Error('Invalid or duplicate variant id')
        ids.add(v['id'])
        if set(v.get('lines', {})) != set(['hook_line', 'problem_line', 'product_shot', 'benefit_line', 'social_proof_line', 'cta_line']):
            raise Error('Invalid script slots')
        if v.get('avatar') not in current['avatars']:
            raise Error('Avatar is not in the locked brand kit')
        for line in v['lines'].values():
            if not isinstance(line, str) or len(line) > 400:
                raise Error('Invalid script line')
    return value


def gate_plan(value, out):
    reports = [audit(v, value['kit'], value['format']) for v in value['variants']]
    for report in reports:
        save(Path(out) / 'compliance' / (report['variant_id'] + '.json'), report)
    return reports
