"""Validate the complete batch locally before any paid request can be submitted."""
from pathlib import Path
from .common import Error, binary, ffmpeg, probe, sha
from .config import font_path, verify_kit
from .costs import MODELS


def contrast(first, second):
    def luminance(value):
        rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
        rgb = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
    a, b = sorted([luminance(first), luminance(second)])
    return (b + .05) / (a + .05)


def preflight(plan):
    """Prompt-pack mode does not require a renderer; actual generation does."""
    kit = plan['kit']
    verify_kit(kit)
    binary('ffprobe')
    filters = ffmpeg(['-filters']).stdout.decode(errors='replace')
    if not all(name in filters for name in ['drawtext', 'overlay', 'loudnorm', 'cropdetect']):
        raise Error('FFmpeg needs drawtext, overlay, loudnorm and cropdetect. On macOS use ffmpeg-full.')
    root = Path(kit['_path']).parent
    for asset in [kit['logo'], *kit['packshots']]:
        metadata = probe(root / asset)
        video = next((s for s in metadata['streams'] if s.get('codec_type') == 'video'), None)
        if not video or min(video['width'], video['height']) < 64:
            raise Error('Brand PNGs must be decodable and at least 64 pixels per side')
    font = font_path(kit)
    if contrast(kit['colors']['background'], kit['colors']['foreground']) < 4.5:
        raise Error('Caption/background contrast must be at least 4.5:1')
    return {'font_sha256': sha(font), 'models': MODELS}


def safe_media_folder(folder, variant_id):
    """Generated ids are also validated by read_plan; keep writes within the batch."""
    root = Path(folder).resolve()
    target = (root / variant_id).resolve()
    if root not in target.parents:
        raise Error('Unsafe variant output path')
    return target
