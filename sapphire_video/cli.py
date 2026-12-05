import math
import argparse
import json
import sys
import tempfile
from pathlib import Path
from pydantic import ValidationError
from .models import Template, Matrix, Rates
from .engine import load_product, make_plan, run_batch, record
from .io import EngineError, read_json, write_json, settings, download
from .providers import LLM_PROVIDERS
from .media import duration, ffmpeg


def main(argv=None):
    parser = argparse.ArgumentParser(description='Sapphire Video Engine — local-first supplement creative batches')
    parser.add_argument('--env', default='.env', help='Only credential source; never sent to browser')
    sub = parser.add_subparsers(dest='command', required=True)
    analyze = sub.add_parser('analyze', help='Analyze a video file or direct URL with Gemini (paid)')
    analyze.add_argument('source')
    analyze.add_argument('--out', required=True, type=Path)
    analyze.add_argument('--allow-paid', action='store_true')
    analyze.add_argument('--max-cost-usd', type=float)
    analyze.add_argument('--rates', type=Path, required=True)
    validate = sub.add_parser('validate-template')
    validate.add_argument('template', type=Path)
    batch = sub.add_parser('batch')
    for name in ('product', 'template', 'matrix'):
        batch.add_argument('--' + name, required=True, type=Path)
    batch.add_argument('--out', required=True, type=Path)
    batch.add_argument('--count', type=int, default=20)
    batch.add_argument('--preset', choices=['meta', 'amazon'], default='meta')
    batch.add_argument('--mode', choices=['local', 'paid'], default='local')
    batch.add_argument('--rates', type=Path)
    batch.add_argument('--render', action='store_true', help='Omit for dry-run; paid mode spends only with this flag')
    batch.add_argument('--preview', action='store_true', help='One-third resolution for fast local review')
    batch.add_argument('--max-cost-usd', type=float)
    serve = sub.add_parser('serve')
    serve.add_argument('--port', type=int, default=8765)
    args = parser.parse_args(argv)
    try:
        if args.command == 'validate-template':
            value = Template.model_validate(read_json(args.template))
            print(json.dumps({'valid': True, 'duration': value.duration, 'scenes': len(value.scenes)}))
        elif args.command == 'batch':
            rates = Rates.model_validate(read_json(args.rates)) if args.rates else Rates()
            plan = make_plan(load_product(args.product), Template.model_validate(read_json(args.template)),
                             Matrix.model_validate(read_json(args.matrix)), args.count, args.preset, args.mode, rates)
            summary = run_batch(plan, args.out, settings(args.env), not args.render, args.max_cost_usd, args.preview)
            print(json.dumps(summary, indent=2))
            return 1 if summary['rejected'] or summary['failed'] else 0
        elif args.command == 'analyze':
            rates = Rates.model_validate(read_json(args.rates))
            if not args.allow_paid or not rates.configured or args.max_cost_usd is None or not math.isfinite(args.max_cost_usd) or not (0 < rates.llm_per_analysis <= args.max_cost_usd):
                raise EngineError('Analysis requires --allow-paid, configured rates, and sufficient --max-cost-usd')
            if args.out.exists():
                raise EngineError('Analysis output already exists; choose a new path')
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / 'reference.mp4'
                if args.source.startswith('https://'):
                    download(args.source, source)
                else:
                    from shutil import copyfile
                    original = Path(args.source)
                    if original.stat().st_size > 80_000_000:
                        raise EngineError('Reference too large; compress to under 80 MB first')
                    copyfile(original, source)
                # Normalize all reference containers to mp4, bound duration and inline size.
                length = duration(source)
                if not 4 <= length <= 60:
                    raise EngineError('MVP supports reference ads between 4 and 60 seconds')
                compressed = Path(tmp) / 'analysis.mp4'
                ffmpeg(['-i', source, '-vf', 'scale=640:-2', '-r', '12', '-c:v', 'libx264', '-crf', '30', '-c:a', 'aac', compressed])
                analyzer = LLM_PROVIDERS['gemini'](settings(args.env))
                record(args.out.with_suffix('.costs.jsonl'), provider='gemini', status='submitted_or_uncertain',
                       estimated_usd=rates.llm_per_analysis, actual_usd=None)
                template = analyzer.analyze(compressed)
                if abs(template.duration - length) > .5:
                    raise EngineError('Analyzer duration disagrees with source; review a manual template')
                write_json(args.out, template.model_dump())
                print(json.dumps({'template': str(args.out), 'review_required': True}))
        elif args.command == 'serve':
            import uvicorn
            from .server import create_app
            uvicorn.run(create_app(args.env, args.port), host='127.0.0.1', port=args.port, log_level='warning')
    except EngineError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (ValidationError, OSError, ValueError):
        # Pydantic errors can echo arbitrary input, so never dump them or a traceback.
        print('Input or execution rejected. Check schema, assets, budget and .env configuration; provider details are never logged.', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
