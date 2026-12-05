"""No SDKs, dotenv loading or secret logging. FAL_KEY comes from environment only."""
from __future__ import annotations
import json
import base64
import os
import time
import re
import urllib.request
import urllib.error
from urllib.parse import urlsplit
from pathlib import Path
from typing import Protocol
from .common import Error, save, load


class Backend(Protocol):
    def generate_image(self, task, folder): ...
    def generate_clip(self, task, folder): ...
    def tts(self, task, folder): ...


class PromptPack:
    def generate_image(self, task, folder):
        save(Path(folder) / (task['name'] + '.prompt.json'), task)

    generate_clip = generate_image
    tts = generate_image


class HiggsfieldInstructions(PromptPack):
    """Instruction pack only. Never executes MCP or authorizes spending."""
    def generate_image(self, task, folder):
        super().generate_image(task, folder)
        (Path(folder) / 'HIGGSFIELD.md').write_text(
            '# Manual MCP handoff\n\nDiscover the connected Higgsfield tools and current model schema. '
            'Do not assume a tool name. Use the prompt JSON and reference manifest. '
            'Keep packshots out of generation. Present current costs and wait for explicit human approval '
            'before any generation. Save licensed outputs under the exact requested filenames. '
            'Never imply an AI actor used the product. Run sae assemble, qa and export afterward.\n', encoding='utf-8')

    generate_clip = generate_image
    tts = generate_image


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(method, url, payload=None, key=None):
    headers = {'Content-Type': 'application/json'}
    if key:
        headers['Authorization'] = 'Key ' + key
    req = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers=headers, method=method)
    try:
        # No proxy credentials, redirects or provider response bodies in errors.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(req, timeout=120) as response:
            return json.loads(response.read(4_000_000))
    except (OSError, ValueError, urllib.error.URLError):
        raise Error('Provider request failed; inspect the provider dashboard. Submission may still be billable.') from None


def download(url, path):
    u = urlsplit(url)
    # Media hosts are restricted to the provider CDN; auth is never forwarded.
    if u.scheme != 'https' or not u.hostname or not (u.hostname == 'fal.media' or u.hostname.endswith('.fal.media')) or u.username or u.password:
        raise Error('Provider returned an unsupported media host')
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(url, timeout=120) as response, Path(path).open('wb') as f:
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 500_000_000:
                    raise Error('Provider media exceeds 500 MB')
                f.write(chunk)
    except OSError:
        raise Error('Provider media download failed; saved job can be polled again') from None


class Fal:
    def __init__(self, voice='Rachel'):
        self.key = os.environ.get('FAL_KEY')
        if not self.key:
            raise Error('Set FAL_KEY in the environment; keys are never accepted in input files')
        self.voice = voice

    def generate_image(self, task, folder):
        size = 'landscape_16_9' if task.get('aspect') == '16:9' else 'portrait_16_9'
        return self._generate(task, folder, {'prompt': task['prompt'], 'image_size': size, 'num_images': 1,
                                           'output_format': 'png', 'enable_safety_checker': True}, 'images')

    def generate_clip(self, task, folder):
        image = Path(folder) / f"image-{task['shot']:02}.png"
        if not image.is_file():
            raise Error('Generate the unbranded start image before its clip')
        image_url = 'data:image/png;base64,' + base64.b64encode(image.read_bytes()).decode()
        return self._generate(task, folder, {'image_url': image_url, 'prompt': task['prompt'], 'duration': task['units'], 'resolution': '1080p',
                                           'aspect_ratio': '16:9' if task.get('aspect') == '16:9' else '9:16', 'fps': 24,
                                           'generate_audio': False, 'enable_safety_checker': True}, 'video')

    def tts(self, task, folder):
        return self._generate(task, folder, {'text': task['prompt'], 'voice': self.voice}, 'audio')

    def _generate(self, task, folder, payload, output_key):
        folder = Path(folder)
        target = folder / task['name']
        receipt = folder / (task['name'] + '.job.json')
        pending = folder / (task['name'] + '.pending')
        if receipt.exists():
            job_id = load(receipt)['request_id']
        else:
            if pending.exists():
                raise Error('Ambiguous submission. Reconcile billing before manually removing the pending marker.')
            pending.touch()
            data = request('POST', 'https://queue.fal.run/' + task['model'], payload, self.key)
            job_id = data.get('request_id', '')
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', job_id):
                raise Error('Provider returned an invalid job id; reconcile the pending submission')
            save(receipt, {'request_id': job_id, 'model': task['model']})
        root = '/'.join(task['model'].split('/')[:2])
        url = f'https://queue.fal.run/{root}/requests/{job_id}'
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            state = request('GET', url + '/status', key=self.key).get('status')
            if state == 'COMPLETED':
                data = request('GET', url, key=self.key)
                media = data[output_key][0] if output_key == 'images' else data[output_key]
                temp = target.with_name(target.name + '.partial')
                download(media['url'], temp)
                temp.replace(target)
                return job_id
            if state not in ['IN_QUEUE', 'IN_PROGRESS']:
                raise Error('Provider job failed; inspect saved receipt and billing')
            time.sleep(5)
        raise Error('Provider job timed out; rerun the same output directory to poll its saved job')
