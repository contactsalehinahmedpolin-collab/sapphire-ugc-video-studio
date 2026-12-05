#!/usr/bin/env python3
"""Create fictional assets + 10 silent, local preview variants. No keys/network/spend."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from sapphire_video.models import NEUTRAL_HOOKS, CTAS, Product, Template, Matrix, Rates
from sapphire_video.engine import load_product, make_plan, run_batch
from sapphire_video.io import write_json


def sample_assets(out, font=None):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    candidates = [font, '/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc',
                  '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
    font = next((Path(p) for p in candidates if p and Path(p).is_file()), None)
    if not font:
        raise ValueError('Pass --font /path/to/licensed-font.ttf')
    from shutil import copyfile
    local_font = out / ('brand-font' + font.suffix)
    if local_font != font:
        copyfile(font, local_font)
    # Generated fictional packaging: never presented as an existing client's product.
    pack = Image.new('RGBA', (480, 680))
    d = ImageDraw.Draw(pack)
    d.rounded_rectangle((65, 40, 415, 660), radius=55, fill='#E8EADF')
    d.rounded_rectangle((100, 0, 380, 95), radius=12, fill='#203A39')
    d.rectangle((65, 220, 415, 515), fill='#203A39')
    f = ImageFont.truetype(str(local_font), 38)
    d.text((98, 270), 'DEMO DAILY', font=f, fill='white')
    d.text((110, 350), 'FICTIONAL', font=ImageFont.truetype(str(local_font), 28), fill='#B8E6CF')
    d.text((120, 410), 'NOT FOR SALE', font=ImageFont.truetype(str(local_font), 23), fill='white')
    pack.save(out / 'pack.png')
    logo = Image.new('RGBA', (480, 100))
    ImageDraw.Draw(logo).text((0, 10), 'DEMO / DAILY', font=f, fill='white')
    logo.save(out / 'logo.png')
    product = {'name': 'Demo Daily', 'images': ['pack.png'], 'amazon_url': 'https://www.amazon.com/dp/DEMO000000',
               'approved_claims': ['Helps support daily energy.', 'Helps support general wellbeing.'],
               'brand': {'font': local_font.name, 'logo': 'logo.png', 'background': '#102B32', 'foreground': '#FFFFFF', 'accent': '#B8E6CF'}}
    matrix = {'hooks': NEUTRAL_HOOKS, 'angles': product['approved_claims'],
              'avatars': [{'id': 'no-actor', 'description': 'An empty sunlit room, no people'}], 'ctas': CTAS[:2]}
    slots = [('hook', 2), ('product', 2), ('benefit', 4), ('cta', 3)]
    scenes, start = [], 0
    for slot, seconds in slots:
        scenes.append({'start': start, 'duration': seconds, 'slot': slot, 'visual': 'Slow push into a sunlit living room. No people or text.'})
        start += seconds
    template = {'version': 1, 'name': 'Fictional 11-second format', 'duration': start, 'scenes': scenes,
                'analysis_notes': 'Hand-authored demonstration, not extracted from a winning ad.'}
    for name, data in [('product', product), ('matrix', matrix), ('template', template)]:
        write_json(out / (name + '.json'), data)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=Path('outputs/demo'))
    p.add_argument('--font')
    p.add_argument('--count', type=int, default=10)
    p.add_argument('--preset', choices=['meta', 'amazon'], default='meta')
    p.add_argument('--full-resolution', action='store_true')
    args = p.parse_args()
    inputs = sample_assets(args.out / 'inputs', args.font)
    plan = make_plan(load_product(inputs / 'product.json'), Template.model_validate_json((inputs / 'template.json').read_text()),
                     Matrix.model_validate_json((inputs / 'matrix.json').read_text()), args.count, args.preset, 'local', Rates())
    result = run_batch(plan, args.out / 'batch', dry_run=False, preview=not args.full_resolution)
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if result['failed'] or result['rejected'] else 0)


if __name__ == '__main__':
    main()
