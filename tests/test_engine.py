import copy
import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from scripts.demo_engine import sample_assets
from sapphire_video.models import Template, Product, Matrix, Rates
from sapphire_video.engine import load_product, make_plan, run_batch
from sapphire_video.compliance import audit, scan
from sapphire_video.io import EngineError, read_json, settings
from sapphire_video.server import create_app
from sapphire_video.providers import FalVideo, ElevenVoice


@pytest.fixture
def inputs(tmp_path):
    path = sample_assets(tmp_path / 'inputs')
    return (load_product(path / 'product.json'), Template.model_validate(read_json(path / 'template.json')),
            Matrix.model_validate(read_json(path / 'matrix.json')))


def test_template_roundtrip(inputs):
    t = inputs[1]
    assert Template.model_validate_json(t.model_dump_json()) == t
    assert t.scenes[0].duration <= 2


@pytest.mark.parametrize('mutation', ['gap', 'overlap', 'duration', 'missing', 'hook', 'nan', 'extra', 'negative'])
def test_invalid_template(inputs, mutation):
    data = inputs[1].model_dump()
    if mutation == 'gap': data['scenes'][1]['start'] += 1
    if mutation == 'overlap': data['scenes'][1]['start'] -= 1
    if mutation == 'duration': data['duration'] += 1
    if mutation == 'missing': data['scenes'][2]['slot'] = 'product'
    if mutation == 'hook': data['scenes'][0]['slot'] = 'benefit'
    if mutation == 'nan': data['duration'] = float('nan')
    if mutation == 'extra': data['provider_key'] = 'do-not-accept'
    if mutation == 'negative': data['scenes'][0]['duration'] = -1
    with pytest.raises(ValidationError): Template.model_validate(data)


@pytest.mark.parametrize('text', ['Cures fatigue.', 'Treating diabetes.', 'Prevents cancer.', 'FDA approved.',
    'Before / after results.', 'Verified buyer says it works.', 'I tried it and felt better.',
    'Ｃｕｒｅ cancer.', 'cu\u200bre depression.', 'Healing support.', 'Reverses arthritis.', 'Guaranteed results.'])
def test_prohibited_language(text):
    assert scan(text)


def test_safe_batch(inputs):
    assert audit(*[inputs[i] for i in (0, 2, 1)])['text_gate_passed']


def test_unapproved_claim_denied_even_if_support_language(inputs):
    product, template, matrix = inputs
    matrix.hooks = ['Helps support weight management.']
    assert not audit(product, matrix, template)['text_gate_passed']


def test_approved_medical_claim_still_blocked(inputs):
    product, template, matrix = inputs
    product.approved_claims += ['Helps support diabetes treatment.']
    assert not audit(product, matrix, template)['text_gate_passed']


def test_reference_copy_is_not_reused(inputs):
    product, template, matrix = inputs
    template.scenes[0].reference_caption = 'Miracle cure cancer'
    template.scenes[0].reference_voiceover = 'I lost weight'
    plan = make_plan(product, template, matrix, 20, 'meta', 'local', Rates())
    assert plan['compliance']['text_gate_passed']
    for v in plan['variants']:
        assert all('cancer' not in s['text'] for s in v['scenes'])


def test_visual_claim_denied(inputs):
    product, template, matrix = inputs
    template.scenes[1].visual = 'Before and after transformation'
    assert not audit(product, matrix, template)['text_gate_passed']


def test_dry_run_no_providers_and_reports(inputs, tmp_path, monkeypatch):
    product, template, matrix = inputs
    plan = make_plan(product, template, matrix, 20, 'meta', 'paid', Rates())
    result = run_batch(plan, tmp_path / 'out')
    assert result['dry_run'] and result['rendered'] == 0
    assert len(list((tmp_path / 'out').glob('*/compliance.json'))) == 20
    assert not list((tmp_path / 'out').rglob('*.mp4'))
    assert result['actual_total_usd'] is None


def test_gate_before_provider_calls(inputs, tmp_path):
    product, template, matrix = inputs
    matrix.hooks = ['Cure cancer']
    result = run_batch(make_plan(product, template, matrix, 2, 'meta', 'paid', Rates()), tmp_path / 'out', dry_run=False)
    assert result['rejected'] == 2
    assert not (tmp_path / 'out' / 'costs.jsonl').exists()


def test_cost_rounded_generation_duration(inputs, tmp_path):
    product, template, matrix = inputs
    rates = Rates(configured=True, video_per_second=.1, voice_per_1000_characters=.2)
    plan = make_plan(product, template, matrix, 20, 'amazon', 'paid', rates)
    assert plan['variants'][0]['estimated_billable_video_seconds'] == 24
    assert plan['estimated_total_usd'] > 48
    with pytest.raises(EngineError, match='exceeds'):
        run_batch(plan, tmp_path / 'out', dry_run=False, max_cost=1)
    assert not (tmp_path / 'out' / 'costs.jsonl').exists()


def test_resume_rejects_changed_assets(inputs, tmp_path):
    product, template, matrix = inputs
    out = tmp_path / 'out'
    run_batch(make_plan(product, template, matrix, 2, 'meta', 'local', Rates()), out)
    Path(product.brand.logo).write_bytes(b'changed')
    with pytest.raises(EngineError, match='changed'):
        run_batch(make_plan(product, template, matrix, 2, 'meta', 'local', Rates()), out)


def test_lock_and_unique_count(inputs, tmp_path):
    product, template, matrix = inputs
    with pytest.raises(EngineError, match='unique'):
        make_plan(product, template, matrix, 21, 'meta', 'local', Rates())
    out = tmp_path / 'out'; out.mkdir(); (out / '.batch.lock').touch()
    with pytest.raises(EngineError, match='busy'):
        run_batch(make_plan(product, template, matrix, 2, 'meta', 'local', Rates()), out)


def test_credentials_only_dotenv(tmp_path, monkeypatch):
    monkeypatch.setenv('FAL_KEY', 'ambient-secret')
    assert settings(tmp_path / 'absent') == {}
    p = tmp_path / '.env'; p.write_text('FAL_KEY=local-only\nVALUE=${FAL_KEY}\n')
    assert settings(p)['VALUE'] == '${FAL_KEY}'
    assert settings(p)['FAL_KEY'] == 'local-only'


def test_ui_same_origin_host_and_unknown_fields():
    client = TestClient(create_app(), base_url='http://127.0.0.1:8765')
    assert client.get('/').status_code == 200
    assert client.post('/api/batches', json={}).status_code == 403
    assert client.get('/', headers={'host': 'evil.example'}).status_code == 403
    token = client.get('/api/session').json()['token']
    assert client.post('/api/batches', headers={'origin': 'https://evil.example', 'x-sapphire-token': token}, json={}).status_code == 403
    response = client.post('/api/batches', headers={'origin': 'http://127.0.0.1:8765', 'x-sapphire-token': token},
                           json={'product': '/etc/passwd', 'template': 'missing', 'matrix': 'missing', 'out': 'outputs/test'})
    assert response.status_code == 400
    assert 'passwd' not in response.text


def test_fal_saved_job_does_not_resubmit(tmp_path, monkeypatch):
    import sapphire_video.providers as p
    calls = []
    class Response:
        def __init__(self, data): self.data = data
        def json(self): return self.data
    def fake(method, url, **kwargs):
        calls.append((method, url, kwargs))
        if method == 'POST': return Response({'request_id': 'job-1'})
        if url.endswith('/status'): return Response({'status': 'COMPLETED'})
        return Response({'video': {'url': 'https://example.com/media.mp4'}})
    monkeypatch.setattr(p, 'request', fake)
    monkeypatch.setattr(p, 'download', lambda url, out, **kw: out.write_bytes(b'video'))
    provider = FalVideo({'FAL_KEY': 'test-only'})
    provider.generate('safe background', 2, '9:16', tmp_path / 'bg.mp4', tmp_path / 'receipt.json')
    provider.generate('safe background', 2, '9:16', tmp_path / 'bg.mp4', tmp_path / 'receipt.json')
    assert sum(method == 'POST' for method, _, _ in calls) == 1
    assert calls[0][2]['json']['duration'] == 6
    assert not calls[0][2]['json']['generate_audio']


def test_paid_missing_rates_are_unknown(inputs, tmp_path):
    product, template, matrix = inputs
    plan = make_plan(product, template, matrix, 1, 'meta', 'paid', Rates())
    summary = run_batch(plan, tmp_path / 'out')
    assert summary['rates_missing']
    assert summary['estimated_total_usd'] is None
    with pytest.raises(EngineError):
        run_batch(plan, tmp_path / 'out', dry_run=False, max_cost=float('nan'))


def test_invalid_ui_input_not_echoed():
    client = TestClient(create_app(), base_url='http://127.0.0.1:8765')
    token = client.get('/api/session').json()['token']
    response = client.post('/api/batches', headers={'origin': 'http://127.0.0.1:8765', 'x-sapphire-token': token},
                           json={'api_key': 'sensitive-fixture'})
    assert response.status_code == 422
    assert 'sensitive-fixture' not in response.text


def test_media_download_blocks_private_host(tmp_path):
    from sapphire_video.io import download
    with pytest.raises(EngineError):
        download('https://127.0.0.1/private', tmp_path / 'media')
    assert not (tmp_path / 'media').exists()


def test_render_failure_is_isolated_and_reported(inputs, tmp_path, monkeypatch):
    import sapphire_video.engine as engine
    product, template, matrix = inputs
    monkeypatch.setattr(engine, 'render_scene', lambda *a, **k: (_ for _ in ()).throw(EngineError('Test render failure')))
    result = run_batch(make_plan(product, template, matrix, 2, 'meta', 'local', Rates()), tmp_path / 'out', dry_run=False)
    assert result['failed'] == 2 and result['rendered'] == 0
    assert len(list((tmp_path / 'out').glob('*/error.json'))) == 2


def test_voice_contract_writes_atomically(tmp_path, monkeypatch):
    import sapphire_video.providers as p
    calls = []
    class Response:
        content = b'complete-audio'
    def fake(method, url, **kwargs):
        calls.append((method, url, kwargs)); return Response()
    monkeypatch.setattr(p, 'request', fake)
    out = tmp_path / 'voice.mp3'
    ElevenVoice({'ELEVENLABS_API_KEY': 'test-only', 'ELEVENLABS_VOICE_ID': 'licensed-id'}).generate('Helps support daily energy.', out)
    assert out.read_bytes() == b'complete-audio'
    assert not out.with_suffix('.partial.mp3').exists()
    assert calls[0][2]['json']['text'] == 'Helps support daily energy.'
    assert calls[0][2]['json']['model_id'] == 'eleven_multilingual_v2'


def test_analysis_contract_validates_untrusted_response(inputs, tmp_path, monkeypatch):
    import sapphire_video.providers as p
    source = tmp_path / 'ref.mp4'; source.write_bytes(b'fake-video-for-contract-only')
    data = {'candidates': [{'content': {'parts': [{'text': inputs[1].model_dump_json()}]}}]}
    class Response:
        def json(self): return data
    monkeypatch.setattr(p, 'request', lambda *a, **k: Response())
    analyzer = p.GeminiAnalyzer({'GEMINI_API_KEY': 'test-only'})
    assert analyzer.analyze(source) == inputs[1]
    data['candidates'][0]['content']['parts'][0]['text'] = '{"duration": -1}'
    with pytest.raises(EngineError, match='invalid template'):
        analyzer.analyze(source)


def test_provider_errors_never_echo_body_or_key(monkeypatch):
    import sapphire_video.providers as p
    import httpx
    class Client:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def request(self, *args, **kwargs):
            return httpx.Response(401, text='private-provider-body test-key-secret')
    monkeypatch.setattr(p.httpx, 'Client', Client)
    with pytest.raises(EngineError) as error:
        p.request('POST', 'https://example.com', headers={'Authorization': 'test-key-secret'})
    assert 'test-key-secret' not in str(error.value)
    assert 'private-provider-body' not in str(error.value)
