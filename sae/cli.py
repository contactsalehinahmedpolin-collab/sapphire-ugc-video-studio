"""Human and coding-agent CLI. No network calls before gate and paid approval."""
import argparse
import json
import sys
from pathlib import Path
from .common import Error, load, save
from .planner import plan, read_plan, gate_plan
from .costs import estimate
from .render import render
from .assembly import assemble
from .exports import export_video, PRESETS
from .qa import qa


def main(argv=None):
    p = argparse.ArgumentParser(prog='sae', description='Sapphire Supplement Ad Engine — human-reviewed creative batches')
    sub = p.add_subparsers(dest='command', required=True)
    cmd = sub.add_parser('plan')
    cmd.add_argument('--format', required=True)
    cmd.add_argument('--kit', required=True)
    cmd.add_argument('--n', type=int, default=50)
    cmd.add_argument('--out', default='outputs/plan')
    for name in ['gate', 'estimate', 'render']:
        cmd = sub.add_parser(name)
        cmd.add_argument('--plan', required=True, help='Path to variants.json')
        if name == 'gate':
            cmd.add_argument('--out', default='outputs/gate')
        else:
            cmd.add_argument('--pricing', default='pricing.yaml')
            cmd.add_argument('--backend', choices=['prompt-pack', 'fal', 'higgsfield', *(['all'] if name == 'estimate' else [])],
                             default='all' if name == 'estimate' else 'prompt-pack')
        if name == 'render':
            cmd.add_argument('--approve-cost', type=float)
            cmd.add_argument('--out', default='outputs/render')
    cmd = sub.add_parser('assemble')
    cmd.add_argument('--plan', required=True)
    cmd.add_argument('--media', required=True)
    cmd.add_argument('--out', default='outputs/assembled')
    cmd.add_argument('--aspect', choices=['9:16', '16:9', '4:5'], default='9:16')
    cmd.add_argument('--variant')
    cmd.add_argument('--whisper', action='store_true')
    cmd = sub.add_parser('export')
    cmd.add_argument('video')
    cmd.add_argument('--preset', choices=list(PRESETS), required=True)
    cmd.add_argument('--out', required=True)
    cmd.add_argument('--plan')
    cmd.add_argument('--media')
    cmd.add_argument('--variant')
    cmd = sub.add_parser('qa')
    cmd.add_argument('videos', nargs='+')
    cmd.add_argument('--preset', choices=list(PRESETS), required=True)
    cmd.add_argument('--out', default='outputs/qa')
    cmd.add_argument('--transcript', help='Independent human/Whisper transcript with exact media SHA-256')
    cmd.add_argument('--whisper', action='store_true')
    args = p.parse_args(argv)
    try:
        failed = False
        if args.command == 'plan':
            result = plan(args.format, args.kit, args.n, args.out)
            result = {'variants': len(result['variants']), 'plan': str(Path(args.out) / 'variants.json'),
                      'compliance_reports': str(Path(args.out) / 'compliance')}
        elif args.command == 'gate':
            reports = gate_plan(read_plan(args.plan), args.out)
            result = {'passed': sum(r['passed'] for r in reports), 'failed': sum(not r['passed'] for r in reports)}
            failed = bool(result['failed'])
        elif args.command == 'estimate':
            value, rates = read_plan(args.plan), load(args.pricing)
            backends = ['prompt-pack', 'fal', 'higgsfield'] if args.backend == 'all' else [args.backend]
            result = [estimate(value, rates, b) for b in backends]
        elif args.command == 'render':
            result = render(args.plan, args.out, args.backend, load(args.pricing), args.approve_cost)
        elif args.command == 'assemble':
            result = {'videos': assemble(args.plan, args.media, args.out, args.aspect, args.whisper, args.variant)}
        elif args.command == 'export':
            result = export_video(args.video, args.out, args.preset, args.plan, args.media, args.variant)
        elif args.command == 'qa':
            result = qa(args.videos, args.preset, args.out, args.transcript, args.whisper)
            failed = any(not r['passed'] for r in result)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 1 if failed else 0
    except Error as exc:
        print('sae: ' + str(exc), file=sys.stderr)
        return 2
    except Exception:
        # Never echo arbitrary configs, env vars, provider errors or raw tracebacks.
        print('sae: Invalid input or execution failure. Check schemas, assets, tools and provider dashboard.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
