"""Measured QA; absent transcript/provenance is UNKNOWN and cannot earn a pass."""
import difflib
import json
import math
import re
from pathlib import Path
from .common import Error, ffmpeg, probe, sha, load, save, csv_write, words
from .exports import spec_check
from .assembly import audio_measure, transcript


def frame_is_black(path, second):
    result = ffmpeg(['-ss', str(second), '-i', Path(path).resolve(), '-frames:v', '1',
                     '-vf', 'scale=64:64,format=gray', '-f', 'rawvideo', '-'])
    data = result.stdout
    if len(data) != 4096:
        raise Error('Cannot decode boundary frame')
    return sum(v < 20 for v in data) / len(data) >= .98


def letterbox(path):
    # Sample three positions; cropdetect cannot prove the absence of stylized mattes.
    metadata = probe(path)
    length = float(metadata['format']['duration'])
    stream = next(s for s in metadata['streams'] if s.get('codec_type') == 'video')
    detected = []
    for fraction in [.1, .5, .9]:
        result = ffmpeg(['-ss', str(length * fraction), '-i', Path(path).resolve(), '-frames:v', '3',
                         '-vf', 'cropdetect=limit=24:round=2:reset=0', '-an', '-f', 'null', '-'])
        crops = re.findall(r'crop=(\d+):(\d+):(\d+):(\d+)', result.stderr.decode(errors='replace'))
        if crops:
            width, height, x, y = map(int, crops[-1])
            detected.append(width < stream['width'] * .98 or height < stream['height'] * .98)
    return all(detected) if len(detected) == 3 else None


def word_match(captions, spoken):
    expected, actual = words(captions), words(spoken)
    if not expected or not actual:
        return 0.0
    matches = sum(block.size for block in difflib.SequenceMatcher(None, expected, actual, autojunk=False).get_matching_blocks())
    return round(200 * matches / (len(expected) + len(actual)), 2)


def qa_one(path, preset, out, transcript_path=None, use_whisper=False):
    path, out = Path(path).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    metadata = probe(path)
    result = spec_check(metadata, preset, path.stat().st_size)
    reasons = list(result['reasons'])
    length = float(metadata['format']['duration'])
    first_black = frame_is_black(path, 0)
    last_black = frame_is_black(path, max(0, length - .08))
    if first_black or last_black:
        reasons.append('Black first/last frame')
    bars = letterbox(path)
    if bars is not False:
        reasons.append('Letterbox detected' if bars else 'Letterbox check UNKNOWN')
    try:
        stats = audio_measure(path)
        integrated, peak = float(stats['input_i']), float(stats['input_tp'])
        loudness_pass = math.isfinite(integrated) and abs(integrated + 14) <= 1 and peak <= -1
        if not loudness_pass:
            reasons.append('Audio must measure -14 LUFS ±1 and true peak <= -1 dBTP')
    except Error:
        integrated, peak = None, None
        reasons.append('Audio loudness UNKNOWN')
    sidecar_path = path.with_suffix('.assembly.json')
    provenance = load(sidecar_path) if sidecar_path.exists() else None
    valid_provenance = provenance and provenance.get('media_sha256') == sha(path)
    visible = provenance.get('packshot_overlay_s') if valid_provenance else None
    if visible is None or visible < 1:
        reasons.append('Packshot visibility >=1 s not verified from matching assembly provenance')
    transcription = None
    if transcript_path:
        transcription = load(transcript_path)
        if transcription.get('media_sha256') != sha(path) or transcription.get('source') not in ['human_transcript', 'local_whisper']:
            raise Error('Transcript must identify this exact media hash and its independent source')
    elif use_whisper:
        transcription = transcript(path, True)
        save(out / (path.stem + '.transcript.json'), transcription)
    captions = ' '.join(c['text'] for c in provenance.get('captions', [])) if valid_provenance else ''
    match = word_match(captions, transcription['text']) if transcription and captions else None
    if match is None or match < 95:
        reasons.append('Caption/transcript word match below 95% or UNKNOWN')
    sheet = out / (path.stem + '.contact.png')
    ffmpeg(['-i', path, '-vf', f'fps=6/{length},scale=320:-1,tile=3x2', '-frames:v', '1', sheet])
    final = {'file': path.name, 'preset': preset, 'passed': not reasons, 'reasons': reasons, 'warnings': result['warnings'],
             'duration_s': length, 'first_black': first_black, 'last_black': last_black, 'letterbox': bars,
             'integrated_lufs': integrated if integrated is not None and math.isfinite(integrated) else 'UNKNOWN',
             'true_peak_dbtp': peak if peak is not None and math.isfinite(peak) else 'UNKNOWN',
             'caption_word_match_pct': match if match is not None else 'UNKNOWN',
             'packshot_visible_s_from_provenance': visible if visible is not None else 'UNKNOWN',
             'human_approval_required': True, 'delivery_approved': False,
             'limitations': 'Packshot presence is compositor provenance, not computer vision. Contact sheet needs human visual review.'}
    save(out / (path.stem + '.qa.json'), final)
    return final


def qa(paths, preset, out, transcript_path=None, use_whisper=False):
    results = [qa_one(p, preset, out, transcript_path, use_whisper) for p in paths]
    csv_write(Path(out) / 'qa_scores.csv', [{'file': r['file'], 'passed': r['passed'],
        'reasons': '; '.join(r['reasons']), 'duration_s': r['duration_s'], 'integrated_lufs': r['integrated_lufs'],
        'true_peak_dbtp': r['true_peak_dbtp'], 'caption_word_match_pct': r['caption_word_match_pct'],
        'packshot_visible_s': r['packshot_visible_s_from_provenance'], 'human_approval_required': True} for r in results],
        ['file', 'passed', 'reasons', 'duration_s', 'integrated_lufs', 'true_peak_dbtp', 'caption_word_match_pct', 'packshot_visible_s', 'human_approval_required'])
    return results
