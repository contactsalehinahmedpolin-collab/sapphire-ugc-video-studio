"""Small, stdlib-only config, process and artifact helpers."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class Error(Exception):
    """Safe-to-display errors only. Provider responses must not enter these."""


def load(path):
    # JSON is a strict subset of YAML 1.2. No executable YAML tags or extra dependency.
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        raise Error('Cannot read configuration. Use the documented JSON-compatible YAML syntax.') from None
    reject_credentials(value)
    if not isinstance(value, dict):
        raise Error('Configuration must be a mapping')
    return value


def reject_credentials(value):
    """Catch accidental secret fields before a config is copied into an artifact."""
    forbidden = {'api_key', 'apikey', 'fal_key', 'authorization', 'password', 'secret', 'access_token', 'refresh_token'}
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).casefold().replace('-', '_') in forbidden:
                raise Error('Credentials are forbidden in configuration files; use environment variables only')
            reject_credentials(child)
    elif isinstance(value, list):
        for child in value:
            reject_credentials(child)


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
    tmp.replace(path)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def number(value, label, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise Error(f'{label} must be a finite number >= {minimum}')
    return value


def text(value, label, maximum=1000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or '\x00' in value:
        raise Error(f'Invalid {label}')
    return value


def words(value):
    return re.findall(r"[\w']+", value.casefold())


def run(args, *, cwd=None):
    try:
        result = subprocess.run(list(map(str, args)), capture_output=True, cwd=cwd, timeout=900)
    except (OSError, subprocess.TimeoutExpired):
        raise Error('Media command failed. Check ffmpeg/ffprobe installation and input files.') from None
    if result.returncode:
        raise Error('Media command failed. Check codec support, media, fonts and available disk space.')
    return result


def binary(name):
    result = os.environ.get(name.upper() + '_BIN') or shutil.which(name)
    if not result:
        # Homebrew is not on every desktop agent's PATH.
        candidate = Path('/opt/homebrew/bin') / name
        result = str(candidate) if candidate.is_file() else None
    if not result:
        raise Error(f'{name} is required on PATH (or set {name.upper()}_BIN)')
    return result


def ffmpeg(args, *, cwd=None):
    return run([binary('ffmpeg'), '-nostdin', '-hide_banner', '-y', *args], cwd=cwd)


def probe(path):
    try:
        return json.loads(run([binary('ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', Path(path).resolve()]).stdout)
    except ValueError:
        raise Error('ffprobe returned invalid metadata') from None


def csv_write(path, rows, fields):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def lock(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / '.sae.lock'
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Error('Directory is locked. After a crash, verify no worker is running before removing .sae.lock.') from None
    os.close(descriptor)
    try:
        yield
    finally:
        path.unlink(missing_ok=True)
