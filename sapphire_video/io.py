import json
import ipaddress
import socket
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from dotenv import dotenv_values


class EngineError(Exception):
    """User-safe errors: never include provider bodies, credentials or URLs."""


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def settings(path='.env'):
    # Deliberately no os.environ fallback: credentials come only from the chosen .env.
    return {k: v for k, v in dotenv_values(path, interpolate=False).items() if v}


def public_url(url):
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password:
        raise EngineError('Only public HTTPS media URLs are accepted')
    try:
        addresses = socket.getaddrinfo(u.hostname, u.port or 443, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise EngineError('Private or reserved media addresses are blocked')
    except (OSError, ValueError):
        raise EngineError('Could not validate media host') from None
    return url


def download(url, target, max_bytes=80_000_000):
    # No redirects, no ambient proxy credentials, no forwarding provider auth.
    public_url(url)
    try:
        with httpx.Client(timeout=90, follow_redirects=False, trust_env=False) as client:
            with client.stream('GET', url) as response:
                if response.status_code != 200:
                    raise EngineError('Media download failed; provide a direct HTTPS file URL')
                size = 0
                with Path(target).open('wb') as f:
                    for chunk in response.iter_bytes():
                        size += len(chunk)
                        if size > max_bytes:
                            raise EngineError('Media exceeds download size limit')
                        f.write(chunk)
    except httpx.HTTPError:
        raise EngineError('Media download failed') from None
    except BaseException:
        Path(target).unlink(missing_ok=True)
        raise
