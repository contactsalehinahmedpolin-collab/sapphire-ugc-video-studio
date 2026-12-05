"""Validate brand and format contracts; lock supplied packaging without generation."""
from pathlib import Path
import re
from .common import Error, load, text, number, sha

SLOTS = ['hook_line', 'problem_line', 'product_shot', 'benefit_line', 'social_proof_line', 'cta_line', 'avatar', 'broll']
FDA_DISCLAIMER = ('These statements have not been evaluated by the Food and Drug Administration. '
                  'This product is not intended to diagnose, treat, cure, or prevent any disease.')
AI_DISCLOSURE = 'AI actor. Not a customer testimonial.'


def read_format(path):
    path = Path(path)
    if not path.is_file():
        path = Path(__file__).parent / 'data' / (str(path) + '.yaml')
    value = load(path)
    for key in ['id', 'name', 'aspect', 'duration_s', 'slots', 'shots', 'caption_style']:
        if key not in value:
            raise Error(f'Format missing {key}')
    if not re.fullmatch(r'[a-z0-9-]{1,60}', value['id']):
        raise Error('Invalid format id')
    text(value['name'], 'format name', 100)
    if not value['aspect'] or any(x not in ['9:16', '16:9', '4:5'] for x in value['aspect']):
        raise Error('Unsupported aspect')
    number(value['duration_s'], 'duration', 6)
    if value['duration_s'] > 60 or set(value['slots']) != set(SLOTS):
        raise Error('Format requires all eight slots and at most 60 seconds')
    end = 0
    if not isinstance(value['shots'], list) or not 2 <= len(value['shots']) <= 30:
        raise Error('Invalid shot list')
    for shot in value['shots']:
        number(shot.get('start_s'), 'shot start')
        number(shot.get('duration_s'), 'shot duration', .1)
        if abs(shot['start_s'] - end) > .01 or shot.get('slot') not in SLOTS[:6]:
            raise Error('Shot timeline must be contiguous and use a spoken slot')
        text(shot.get('visual'), 'shot visual', 400)
        end = shot['start_s'] + shot['duration_s']
    if abs(end - value['duration_s']) > .01 or value['shots'][0]['slot'] != 'hook_line' or value['shots'][-1]['slot'] != 'cta_line':
        raise Error('Timeline must match duration, begin with hook and end with CTA')
    style = value['caption_style']
    if style.get('position') not in ['lower', 'center'] or not 24 <= style.get('font_size', 0) <= 80:
        raise Error('Invalid caption style')
    return value


def read_kit(path):
    path = Path(path).resolve()
    kit = load(path)
    required = ['name', 'colors', 'fonts', 'logo', 'packshots', 'approved_claims', 'banned_words',
                'required_disclaimer', 'product_facts', 'avatars', 'hooks', 'ctas', 'problem_line', 'social_proof_line', 'product_line']
    for key in required:
        if key not in kit:
            raise Error(f'Brand kit missing {key}')
    text(kit['name'], 'brand name', 80)
    for color in ['background', 'foreground', 'accent']:
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', kit['colors'].get(color, '')):
            raise Error('Use six-digit brand colors')
    text(kit['fonts'].get('primary'), 'primary font', 500)
    if not isinstance(kit['packshots'], list) or not kit['packshots']:
        raise Error('At least one real PNG packshot is required')
    paths = [kit['logo'], *kit['packshots']]
    if not kit['fonts']['primary'].startswith('system:'):
        paths += [kit['fonts']['primary']]
    manifest = {}
    for asset in paths:
        text(asset, 'asset path', 500)
        p = (path.parent / asset).resolve()
        if not p.is_file():
            raise Error('Brand asset missing; paths resolve relative to brand_kit.yaml')
        if asset in kit['packshots'] and p.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
            raise Error('Packshots must be real PNG files')
        manifest[asset] = sha(p)
    for key in ['approved_claims', 'hooks', 'ctas', 'banned_words', 'avatars']:
        if not isinstance(kit[key], list) or (key != 'banned_words' and not kit[key]):
            raise Error(f'Invalid {key} list')
    for value in [*kit['approved_claims'], *kit['hooks'], *kit['ctas'], *kit['banned_words'], kit['problem_line'], kit['social_proof_line'], kit['product_line']]:
        text(value, 'copy', 400)
    if not isinstance(kit['product_facts'], dict):
        raise Error('Product facts must be a mapping')
    if not isinstance(kit['required_disclaimer'], str):
        raise Error('Disclaimer must be text')
    if len({a.get('id') for a in kit['avatars']}) != len(kit['avatars']):
        raise Error('Avatar ids must be unique')
    for avatar in kit['avatars']:
        if not re.fullmatch(r'[a-z0-9-]{1,60}', avatar.get('id', '')):
            raise Error('Invalid avatar id')
        text(avatar.get('description'), 'avatar description', 400)
    kit['_path'] = str(path)
    kit['_asset_hashes'] = manifest
    return kit


def verify_kit(kit):
    root = Path(kit['_path']).parent
    for asset, expected in kit['_asset_hashes'].items():
        if not (root / asset).is_file() or sha(root / asset) != expected:
            raise Error('Brand assets changed after planning; create a new plan')


def font_path(kit):
    font = kit['fonts']['primary']
    if not font.startswith('system:'):
        return (Path(kit['_path']).parent / font).resolve()
    # Explicit demo-only fallback. Production kits should supply a licensed font file.
    for candidate in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                      '/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc']:
        if Path(candidate).is_file():
            return Path(candidate)
    raise Error('Set fonts.primary to a licensed local TTF/OTF file')
