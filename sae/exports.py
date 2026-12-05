"""Explicit delivery geometry and a testable ffprobe-only specification validator."""
from pathlib import Path
from fractions import Fraction
from .common import Error, ffmpeg, probe, sha, save, load

PRESETS = {
    'meta_9x16': {'width': 1080, 'height': 1920},
    'meta_4x5': {'width': 1080, 'height': 1350},
    'tiktok_9x16': {'width': 1080, 'height': 1920},
    'amazon_sb_16x9': {'width': 1920, 'height': 1080, 'sb': True},
    'amazon_sb_9x16': {'width': 1080, 'height': 1920, 'sb': True},
    'amazon_listing': {'width': 1920, 'height': 1080},
}


def spec_check(metadata, preset, file_size):
    if preset not in PRESETS:
        raise Error('Unknown export preset')
    cfg = PRESETS[preset]
    reasons, warnings = [], []
    if 'mp4' not in metadata.get('format', {}).get('format_name', '').split(','):
        reasons.append('Requires MP4 container')
    videos = [s for s in metadata.get('streams', []) if s.get('codec_type') == 'video']
    audio = [s for s in metadata.get('streams', []) if s.get('codec_type') == 'audio']
    if not videos:
        return {'passed': False, 'reasons': ['Missing video stream'], 'warnings': []}
    v = videos[0]
    if (v.get('width'), v.get('height')) != (cfg['width'], cfg['height']):
        reasons.append('Incorrect frame dimensions')
    if v.get('codec_name') != 'h264' or v.get('pix_fmt') != 'yuv420p':
        reasons.append('Requires H.264 yuv420p')
    if cfg.get('sb') and v.get('profile') != 'Main':
        reasons.append('Amazon SB preset requires H.264 Main')
    try:
        if abs(float(Fraction(v.get('avg_frame_rate', '0/1'))) - 24) > .01:
            reasons.append('Requires 24 fps')
    except (ValueError, ZeroDivisionError):
        reasons.append('Invalid frame rate')
    if v.get('sample_aspect_ratio', '1:1') not in ('1:1', 'N/A'):
        reasons.append('Non-square pixels')
    duration = float(metadata.get('format', {}).get('duration', 0))
    if duration <= 0:
        reasons.append('Invalid duration')
    if cfg.get('sb'):
        if not 6 <= duration <= 45:
            reasons.append('Amazon SB duration must be 6–45 seconds')
        if duration > 20:
            warnings.append('Amazon recommends 20 seconds or less')
        if file_size > 500_000_000:
            reasons.append('Amazon SB file exceeds 500 MB')
    if not audio:
        reasons.append('Missing audio stream')
    else:
        a = audio[0]
        if a.get('codec_name') != 'aac' or int(a.get('sample_rate', 0)) != 44100 or int(a.get('bit_rate', 0)) < 96000:
            reasons.append('Requires AAC 44.1 kHz at least 96 kbps')
    return {'passed': not reasons, 'reasons': reasons, 'warnings': warnings, 'duration_s': duration}


def export_video(source, out, preset, plan=None, media=None, variant_id=None):
    if preset not in PRESETS:
        raise Error('Unknown export preset')
    source, out = Path(source).resolve(), Path(out).resolve()
    if source == out:
        raise Error('Export must not overwrite its input')
    cfg = PRESETS[preset]
    sidecar = source.with_suffix('.assembly.json')
    provenance = load(sidecar) if sidecar.is_file() else None
    if provenance and provenance.get('media_sha256') != sha(source):
        raise Error('Assembly provenance does not match source video')
    desired = '9:16' if cfg['height'] == 1920 else '4:5' if cfg['height'] == 1350 else '16:9'
    import tempfile
    with tempfile.TemporaryDirectory(prefix='sae-export-') as temp:
        if provenance and provenance.get('aspect') != desired:
            if not plan or not media:
                raise Error('Aspect change requires --plan and --media to reassemble safe captions and packshots')
            from .assembly import assemble
            source = Path(assemble(plan, media, temp, desired, variant_id=variant_id or provenance['variant_id'])[0])
            provenance = load(source.with_suffix('.assembly.json'))
        out.parent.mkdir(parents=True, exist_ok=True)
        target = out.with_name(out.stem + '.partial.mp4')
        from .assembly import audio_measure
        # Export re-encodes AAC; apply final normalization and let QA measure the result.
        audio_measure(source)  # Fail on unreadable/no audio rather than fabricate a soundtrack.
        ffmpeg(['-i', source, '-vf', f"scale={cfg['width']}:{cfg['height']}:force_original_aspect_ratio=increase,crop={cfg['width']}:{cfg['height']},setsar=1",
                '-r', '24', '-c:v', 'libx264', '-profile:v', 'main', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'fast',
                '-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', target])
        check = spec_check(probe(target), preset, target.stat().st_size)
        if not check['passed']:
            target.unlink(missing_ok=True)
            raise Error('Export violates preset: ' + '; '.join(check['reasons']))
        target.replace(out)
    if provenance:
        provenance['media_sha256'] = sha(out)
        provenance['aspect'] = desired
        save(out.with_suffix('.assembly.json'), provenance)
    check['human_approval_required'] = True
    check['delivery_approved'] = False
    if not provenance:
        check['warnings'].append('Generic video center-cropped; inspect captions, framing and packaging manually')
    save(out.with_suffix('.export.json'), check)
    return check
