"""FFmpeg composition from local clips. Exact PNG packshots are overlaid last."""
import json
import re
import shutil
import tempfile
import textwrap
from pathlib import Path
from .common import Error, ffmpeg, probe, save, sha, load
from .config import font_path, AI_DISCLOSURE
from .planner import read_plan, gate_plan


def audio_measure(path):
    result = ffmpeg(['-i', Path(path).resolve(), '-vn', '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'])
    matches = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', result.stderr.decode(errors='replace'), re.S)
    if not matches:
        raise Error('Could not measure audio loudness')
    return json.loads(matches[-1])


def normalize_audio(source, out):
    stats = audio_measure(source)
    if stats['input_i'] in ('-inf', 'inf'):
        raise Error('Silent or invalid narration cannot be loudness-normalized')
    filter_ = ('loudnorm=I=-14:TP=-1:LRA=11:linear=true:print_format=json:'
               f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}:"
               f"measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}")
    ffmpeg(['-i', Path(source).resolve(), '-vn', '-af', filter_, '-ar', '44100', '-c:a', 'pcm_s16le', out])


def transcript(path, use_whisper=False):
    if not use_whisper:
        return None
    try:
        import whisper
    except ImportError:
        raise Error('Install the optional openai-whisper extra to transcribe') from None
    # Local processing; Whisper's model download may be required once.
    result = whisper.load_model('base').transcribe(str(path), word_timestamps=True, fp16=False, verbose=False)
    return {'text': result['text'], 'words': [{'word': w['word'], 'start': w['start'], 'end': w['end']}
                                             for s in result['segments'] for w in s.get('words', [])],
            'source': 'local_whisper', 'media_sha256': sha(path)}


def caption_events(variant, format_, transcription=None):
    if transcription and transcription.get('words'):
        records = transcription['words']
        events = []
        for i in range(0, len(records), 5):
            group = records[i:i+5]
            events.append((float(group[0]['start']), float(group[-1]['end']), ' '.join(w['word'].strip() for w in group)))
        return events
    return [(s['start_s'], s['start_s'] + s['duration_s'], variant['lines'][s['slot']]) for s in format_['shots']]


def assemble_one(plan, variant, folder, out, aspect='9:16', use_whisper=False):
    from .preflight import preflight
    preflight(plan)
    kit, format_ = plan['kit'], plan['format']
    root, folder, out = Path(kit['_path']).parent, Path(folder).resolve(), Path(out).resolve()
    clips = [folder / f'clip-{i:02}.mp4' for i in range(len(format_['shots']))]
    if any(not c.is_file() for c in clips) or not (folder / 'voice.mp3').is_file():
        raise Error('Local clip-00.mp4… and voice.mp3 are required; prompt packs do not generate media')
    for clip, shot in zip(clips, format_['shots']):
        if float(probe(clip)['format']['duration']) + .04 < shot['duration_s']:
            raise Error('A source clip is shorter than its assigned shot')
    voice = folder / 'voice.mp3'
    if float(probe(voice)['format']['duration']) > format_['duration_s'] + .05:
        raise Error('Narration exceeds the template; do not silently cut spoken words')
    size = {'9:16': (1080, 1920), '16:9': (1920, 1080), '4:5': (1080, 1350)}[aspect]
    w, h = size
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sae-') as temp:
        temp = Path(temp)
        shutil.copyfile(font_path(kit), temp / 'brand.ttf')
        shutil.copyfile(root / kit['packshots'][0], temp / 'pack.png')
        shutil.copyfile(root / kit['logo'], temp / 'logo.png')
        # Normalize every clip before concat; end card uses brand ground, never a black tail.
        for i, (clip, shot) in enumerate(zip(clips, format_['shots'])):
            if i == len(clips) - 1:
                inputs = ['-f', 'lavfi', '-i', f"color=c={kit['colors']['background']}:s={w}x{h}:r=24"]
            else:
                inputs = ['-i', clip]
            ffmpeg([*inputs, '-t', str(shot['duration_s']), '-an', '-vf', f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1',
                    '-r', '24', '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', temp / f'{i:02}.mp4'])
        (temp / 'concat.txt').write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(len(clips))), encoding='utf-8')
        ffmpeg(['-f', 'concat', '-safe', '1', '-i', temp / 'concat.txt', '-c', 'copy', temp / 'joined.mp4'])
        normalize_audio(voice, temp / 'voice.wav')
        transcribed = transcript(voice, use_whisper)
        events = caption_events(variant, format_, transcribed)
        fg, bg = kit['colors']['foreground'], kit['colors']['background']
        caption_size = format_['caption_style']['font_size'] if h > w else 48
        ypos = int(h * (.64 if format_['caption_style']['position'] == 'lower' else .56))
        filters = [f'[1:v]scale={int(w*.45)}:{int(h*.36)}:force_original_aspect_ratio=decrease[pack]', '[2:v]scale=240:-1[logo]',
                   f'[0:v][pack]overlay=(W-w)/2:{int(h*.16)}[p]', f'[p][logo]overlay=70:70,drawbox=x=50:y={ypos-20}:w=iw-100:h={int(h*.17)}:color={bg}:t=fill[v0]']
        draw = []
        for i, (start, end, line) in enumerate(events):
            filename = f'caption-{i:03}.txt'
            (temp / filename).write_text('\n'.join(textwrap.wrap(line, width=32 if h > w else 60)), encoding='utf-8')
            draw.append(f"drawtext=fontfile=brand.ttf:textfile={filename}:expansion=none:fontsize={caption_size}:fontcolor={fg}:x=70:y={ypos}:line_spacing=8:enable='between(t,{start},{end})'")
        disclaimer = kit['required_disclaimer']
        (temp / 'disclaimer.txt').write_text('\n'.join(textwrap.wrap(disclaimer, 78 if h > w else 145)), encoding='utf-8')
        (temp / 'ai.txt').write_text(AI_DISCLOSURE, encoding='utf-8')
        draw += [f"drawbox=x=0:y=ih*.85:w=iw:h=ih*.15:color={bg}:t=fill",
                 f"drawtext=fontfile=brand.ttf:textfile=ai.txt:expansion=none:fontsize=26:fontcolor={fg}:x=70:y=h*.87",
                 f"drawtext=fontfile=brand.ttf:textfile=disclaimer.txt:expansion=none:fontsize=22:fontcolor={fg}:x=70:y=h*.91:line_spacing=4"]
        filters += ['[v0]' + ','.join(draw) + '[v]']
        target = out.with_name(out.stem + '.partial.mp4')
        ffmpeg(['-i', temp / 'joined.mp4', '-loop', '1', '-i', temp / 'pack.png', '-loop', '1', '-i', temp / 'logo.png',
                '-i', temp / 'voice.wav', '-filter_complex', ';'.join(filters), '-map', '[v]', '-map', '3:a',
                '-af', 'apad', '-t', str(format_['duration_s']), '-r', '24', '-c:v', 'libx264', '-profile:v', 'main',
                '-pix_fmt', 'yuv420p', '-preset', 'fast', '-crf', '20', '-c:a', 'aac', '-ar', '44100', '-b:a', '128k', '-movflags', '+faststart', target], cwd=temp)
        target.replace(out)
    save(out.with_suffix('.assembly.json'), {'variant_id': variant['id'], 'media_sha256': sha(out), 'aspect': aspect,
         'packshot_sha256': sha(root / kit['packshots'][0]), 'packshot_overlay_s': format_['duration_s'],
         'captions': [{'start': a, 'end': b, 'text': text} for a, b, text in events],
         'expected_spoken_text': ' '.join(variant['lines'][s['slot']] for s in format_['shots']),
         'transcript': transcribed, 'human_approval_required': True, 'delivery_approved': False})
    return out


def assemble(plan_path, media, out, aspect='9:16', use_whisper=False, variant_id=None):
    plan = read_plan(plan_path)
    reports = gate_plan(plan, out)
    if any(not r['passed'] for r in reports):
        raise Error('Compliance gate failed before assembly')
    selected = [v for v in plan['variants'] if not variant_id or v['id'] == variant_id]
    if not selected:
        raise Error('Variant id not found')
    return [str(assemble_one(plan, v, Path(media) / v['id'], Path(out) / (v['id'] + '.mp4'), aspect, use_whisper)) for v in selected]
