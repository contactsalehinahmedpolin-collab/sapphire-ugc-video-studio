"""Pre-spend gate, immutable execution fingerprint and resumable backend work."""
import hashlib
import json
import os
from pathlib import Path
from .common import Error, save, load, lock
from .config import verify_kit
from .planner import read_plan, gate_plan
from .costs import tasks, estimate, approve, rate_for, ledger
from .backends import PromptPack, HiggsfieldInstructions, Fal
from .preflight import preflight, safe_media_folder
from .costs import MODELS


def render(plan_path, out, backend, pricing, approved=None):
    plan = read_plan(plan_path)
    out = Path(out).resolve()
    with lock(out):
        reports = gate_plan(plan, out)
        if any(not r['passed'] for r in reports):
            raise Error('Compliance gate failed; inspect compliance reports. No generation started.')
        verify_kit(plan['kit'])
        quote = estimate(plan, pricing, backend)
        save(out / 'estimate.json', quote)
        render_lock = {}
        if backend == 'fal':
            approve(quote, approved)
            render_lock = preflight(plan)
        fingerprint = hashlib.sha256(json.dumps({'plan': load(plan_path), 'backend': backend, 'pricing': pricing if backend == 'fal' else None, 'renderer': render_lock, 'models': MODELS}, sort_keys=True).encode()).hexdigest()
        state = out / 'execution.json'
        if state.exists() and load(state)['fingerprint'] != fingerprint:
            raise Error('Execution inputs changed; choose a new output directory')
        save(state, {'fingerprint': fingerprint, 'backend': backend, 'actual_usd': 'UNKNOWN' if backend == 'fal' else 0,
                     'manual_generation_cost': 'UNKNOWN', 'human_approval_required': True})
        provider = {'prompt-pack': PromptPack, 'higgsfield': HiggsfieldInstructions, 'fal': Fal}[backend]()
        root = Path(plan['kit']['_path']).parent
        for variant in plan['variants']:
            folder = safe_media_folder(out, variant['id']); folder.mkdir(exist_ok=True)
            save(folder / 'script.json', variant)
            save(folder / 'references.json', {'packaging_overlay_only': [os.path.relpath(root / p, folder) for p in plan['kit']['packshots']],
                                            'logo_overlay_only': os.path.relpath(root / plan['kit']['logo'], folder),
                                            'never_generate_packaging': True, 'asset_sha256': plan['kit']['_asset_hashes']})
        completed = 0
        for task in tasks(plan):
            folder = safe_media_folder(out, task['variant_id'])
            task['aspect'] = plan['format']['aspect'][0]
            if backend == 'fal':
                if (folder / task['name']).exists():
                    completed += 1; continue
                pending, receipt = folder / (task['name'] + '.pending'), folder / (task['name'] + '.job.json')
                if pending.exists() and not receipt.exists():
                    raise Error('Ambiguous request exists. Reconcile vendor billing before retrying.')
                if not receipt.exists():
                    usd = task['units'] * rate_for(task, pricing['backends']['fal'])
                    ledger(out / 'ledger.csv', task, usd, 'submitted_or_uncertain')
            method = {'image': 'generate_image', 'clip': 'generate_clip', 'tts': 'tts'}[task['kind']]
            getattr(provider, method)(task, folder)
            completed += 1
        return {'backend': backend, 'variants': len(plan['variants']), 'tasks_completed': completed,
                'estimated_usd': quote['usd'], 'delivery_approved': False}
