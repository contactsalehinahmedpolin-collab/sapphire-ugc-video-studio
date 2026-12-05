"""Loopback-only control UI. Same-origin writes, no CORS, no secret form fields."""
import secrets
import threading
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from .io import EngineError, read_json, settings
from .engine import load_product, make_plan, run_batch
from .models import Template, Matrix, Rates


class BatchRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    product: str
    template: str
    matrix: str
    out: str
    count: int = Field(default=20, ge=1, le=200)
    preset: str = 'meta'
    mode: str = 'local'
    render: bool = False
    preview: bool = True
    rates: str = ''
    max_cost_usd: float = Field(default=0, ge=0, allow_inf_nan=False)


def create_app(env_path='.env', port=8765):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse({'error': 'Invalid request fields'}, status_code=422)

    token = secrets.token_urlsafe(32)
    jobs, mutex = {}, threading.Lock()
    root = Path.cwd().resolve()
    web = Path(__file__).parent / 'web'
    origins = {f'http://127.0.0.1:{port}', f'http://localhost:{port}'}

    @app.middleware('http')
    async def protect(request: Request, call_next):
        host = request.headers.get('host', '')
        if host not in {f'127.0.0.1:{port}', f'localhost:{port}'}:
            return JSONResponse({'error': 'Invalid host'}, status_code=403)
        if request.method == 'POST':
            if request.headers.get('origin') not in origins or request.headers.get('x-sapphire-token') != token:
                return JSONResponse({'error': 'Same-origin token required'}, status_code=403)
            if int(request.headers.get('content-length', '0')) > 16000:
                return JSONResponse({'error': 'Request too large'}, status_code=413)
        response = await call_next(request)
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'"
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Cache-Control'] = 'no-store'
        return response

    def local_path(value):
        path = (root / value).resolve()
        if path != root and root not in path.parents:
            raise EngineError('UI paths must be inside the current workspace')
        return path

    @app.get('/')
    def index():
        return FileResponse(web / 'index.html')

    @app.get('/app.js')
    def js():
        return FileResponse(web / 'app.js')

    @app.get('/style.css')
    def css():
        return FileResponse(web / 'style.css')

    @app.get('/api/session')
    def session():
        return {'token': token, 'workspace': root.name}

    @app.post('/api/batches')
    def batch(data: BatchRequest):
        try:
            product = load_product(local_path(data.product))
            for path in [*product.images, product.brand.font, product.brand.logo]:
                local_path(path)
            plan = make_plan(product, Template.model_validate(read_json(local_path(data.template))),
                             Matrix.model_validate(read_json(local_path(data.matrix))), data.count, data.preset, data.mode,
                             Rates.model_validate(read_json(local_path(data.rates))) if data.rates else Rates())
            out = local_path(data.out)
            with mutex:
                if any(v['status'] == 'running' for v in jobs.values()):
                    return JSONResponse({'error': 'A batch is already running'}, status_code=409)
                job_id = secrets.token_hex(8)
                jobs[job_id] = {'status': 'running'}
            def worker():
                try:
                    result = run_batch(plan, out, settings(env_path), not data.render, data.max_cost_usd, data.preview)
                    with mutex:
                        jobs[job_id] = {'status': 'complete', 'result': result, 'output': str(out.relative_to(root))}
                except Exception:
                    with mutex:
                        jobs[job_id] = {'status': 'failed', 'error': 'Batch rejected. Check input paths, budget, rates and provider configuration.'}
            threading.Thread(target=worker, daemon=True).start()
            return {'job': job_id}
        except Exception:
            return JSONResponse({'error': 'Invalid input. Check JSON schemas and paths inside this workspace.'}, status_code=400)

    @app.get('/api/batches/{job_id}')
    def status(job_id: str):
        with mutex:
            return jobs.get(job_id, {'status': 'missing'})

    return app
