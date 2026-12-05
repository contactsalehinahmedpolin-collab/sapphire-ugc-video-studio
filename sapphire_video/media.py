"""Deterministic packaging compositor and FFmpeg assembly (no shell commands)."""
import subprocess
import textwrap
import re
from pathlib import Path
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont
from .io import EngineError
from .models import DISCLOSURE


def ffmpeg(args):
    result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', *map(str, args)], capture_output=True)
    if result.returncode:
        # stderr may contain signed provider URLs or private paths.
        raise EngineError('FFmpeg failed; check local media formats, disk space and font assets')


def duration(path):
    # ffmpeg bundles avoid requiring a second system ffprobe installation.
    result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-i', str(path)], capture_output=True)
    match = re.search(rb'Duration: (\d+):(\d+):(\d+\.\d+)', result.stderr)
    if not match:
        raise EngineError('Cannot read media duration')
    h, m, s = map(float, match.groups())
    return h * 3600 + m * 60 + s


def fit_text(draw, text, font_path, max_width, initial, max_lines=4):
    # Pixel-width wrapping honors the supplied font and aspect ratio.
    for size in range(initial, 17, -2):
        font = ImageFont.truetype(str(font_path), size)
        lines, line = [], ''
        for word in text.split():
            candidate = (line + ' ' + word).strip()
            if draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
                if not line:
                    break
                lines.append(line)
                line = word
            else:
                line = candidate
        else:
            if line:
                lines.append(line)
            if len(lines) <= max_lines and all(draw.textbbox((0, 0), x, font=font)[2] <= max_width for x in lines):
                return '\n'.join(lines), font
    raise EngineError('Copy does not fit the caption safe area')


def overlay(path, product, image, text, slot, size, transparent=False):
    w, h = size
    base = Image.new('RGBA', size, (0, 0, 0, 0) if transparent else product.brand.background)
    draw = ImageDraw.Draw(base)
    margin = int(w * .07)
    font_path = Path(product.brand.font)
    # Persistent top identity, fixed product stage, restrained readable caption strip.
    logo = Image.open(product.brand.logo).convert('RGBA')
    logo.thumbnail((int(w * .24), int(h * .065)))
    base.alpha_composite(logo, (margin, int(h * .07)))
    pack = Image.open(image).convert('RGBA')
    pack.thumbnail((int(w * .49), int(h * .39)))
    base.alpha_composite(pack, ((w - pack.width) // 2, int(h * .20) + (int(h * .39) - pack.height) // 2))
    caption_y = int(h * .64)
    draw.rectangle((margin - 12, caption_y - 16, w - margin + 12, int(h * .85)), fill=product.brand.background)
    label, font = fit_text(draw, text, font_path, w - margin * 2, int(w * (.052 if h > w else .032)))
    draw.multiline_text((margin, caption_y), label, font=font, fill=product.brand.foreground, spacing=10)
    tiny = ImageFont.truetype(str(font_path), max(18, int(w * .019)))
    disc = 'AI-generated creative.\nNot a customer testimonial.' if h > w else DISCLOSURE
    draw.rectangle((0, int(h * .88), w, h), fill=product.brand.background)
    draw.multiline_text((margin, int(h * .90)), disc, font=tiny, fill=product.brand.foreground, spacing=5)
    base.save(path)


def render_scene(overlay_path, out, seconds, size, background=None, voice=None, preview=False):
    args = []
    if background:
        args += ['-stream_loop', '-1', '-i', background, '-loop', '1', '-i', overlay_path]
    else:
        args += ['-loop', '1', '-i', overlay_path]
    if voice:
        args += ['-i', voice]
    w, h = size
    filters = []
    if background:
        filters += [f'[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[bg]', '[bg][1:v]overlay=0:0:format=auto[v]']
    else:
        filters += ['[0:v]format=yuv420p[v]']
    if voice:
        audio_idx = 2 if background else 1
        filters += [f'[{audio_idx}:a]apad[a]']
    args += ['-filter_complex', ';'.join(filters), '-map', '[v]']
    args += ['-map', '[a]', '-c:a', 'aac'] if voice else ['-an']
    target = Path(out).with_suffix('.partial.mp4')
    args += ['-t', seconds, '-r', 24, '-c:v', 'libx264', '-preset', 'ultrafast' if preview else 'fast', '-crf', '25' if preview else '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', target]
    ffmpeg(args)
    target.replace(out)


def assemble(scenes, out):
    # Only internally generated, relative scene names enter the concat manifest.
    manifest = Path(out).parent / 'concat.txt'
    manifest.write_text(''.join(f"file '{Path(s).name}'\n" for s in scenes), encoding='utf-8')
    target = Path(out).with_suffix('.partial.mp4')
    ffmpeg(['-f', 'concat', '-safe', '1', '-i', manifest, '-c', 'copy', '-movflags', '+faststart', target])
    target.replace(out)
