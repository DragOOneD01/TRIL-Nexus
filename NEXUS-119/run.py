"""NEXUS-119 owner entry point: continual language learning with REPLAY.

Compares a new lesson alone (`new_only`) with the same new lesson plus replay
of old NEXUS-115 study examples (`replay`), using hybrid structural masking,
a frozen NEXUS-115 baseline, a new disjoint development split and the frozen
NEXUS-118 probe suite. No sealed exam, external LLM or historical checkpoint
modification is used. Promotion remains NONE.
"""

import argparse
import gc
import json
import os
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-119', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1',
    'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1',
    'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1',
    'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1',
    'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106',
    'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099',
    'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096',
    'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094',
    'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3',
    'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3',
    'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087',
    'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from train119 import ARMS, STEPS, BASELINE, VERSION, fit


def log(folder):
    def emit(stage, fields=None, **kwargs):
        payload = dict(stage=stage)
        if fields:
            payload.update(fields)
        payload.update(kwargs)
        line = json.dumps(payload, ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        print(line, flush=True)
    return emit


def _rate(exact, total):
    return exact / max(1, total)


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Continual language acquisition: new lesson with/without REPLAY; hybrid structural mask; frozen NEXUS-115 baseline.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; total optimizer updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    base = data.get('baseline')
    if base:
        lines += ['## Frozen baseline (NEXUS-115 parse)', '',
                  f"- Old dev: {base['old_dev_exact']}/{base['old_dev_total']}.",
                  f"- New dev: {base['new_dev_exact']}/{base['new_dev_total']}.",
                  f"- Frozen probes: {base['probes']['exact']}/{base['probes']['total']}.",
                  '']
        lines += ['### Frozen probe categories', '',
                  '| Category | Exact | Total | Rate |', '|---|---:|---:|---:|']
        for category, bucket in base['probes']['by_category'].items():
            lines.append(f"| {category} | {bucket['exact']} | {bucket['total']} | {bucket['rate']:.4f} |")
        lines.append('')
    for arm in ARMS:
        item = (data.get('arms') or {}).get(arm)
        if not item:
            continue
        sel = item.get('selection') or {}
        lines += [f"## Arm: {arm}", '',
                  f"- Status: `{item.get('status')}`; selected step: `{sel.get('step')}`; "
                  f"old-dev: {item['old_dev']['exact']}/{item['old_dev']['total']}; "
                  f"new-dev: {item['new_dev']['exact']}/{item['new_dev']['total']}; "
                  f"lost old-dev: {sel.get('lost')} (allowed {sel.get('allowed_loss')}).",
                  f"- Frozen probes: {item['probes']['exact']}/{item['probes']['total']} "
                  f"(rate {item['probes']['rate']:.4f}).", '',
                  '### Probe categories', '',
                  '| Category | Exact | Total | Rate |', '|---|---:|---:|---:|']
        for category, bucket in item['probes']['by_category'].items():
            lines.append(f"| {category} | {bucket['exact']} | {bucket['total']} | {bucket['rate']:.4f} |")
        lines += ['', f"- Gates: `{item.get('gates')}`.", '']
    lines += ['## Scope note', '',
              'This is a synthetic continual-learning diagnostic. It uses frozen historical checkpoints '
              'as initialization, new synthetic lesson data and read-only frozen probes. It does not '
              'modify historical artifacts and does not establish general language competence. '
              'Promotion remains NONE.', '']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def archive(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix != '.zip':
                zip.write(path, 'run/' + path.relative_to(folder).as_posix(),
                          compress_type=ZIP_STORED if path.suffix == '.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/' + VERSION + '/' + path.name)


def main():
    from study091r4 import setup
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, choices=(64, 128, 256, 512), default=256)
    parser.add_argument('--seed', type=int, default=119031)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-119/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   baseline_sha256=sha(BASELINE)))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        try:
            fitted = fit(core, args.out, args, emit)
            core_unchanged = core.unchanged()
            if not core_unchanged:
                raise ValueError('Frozen historical cognition changed')
            fitted['historical_unchanged'] = True
            write(args.out / 'results.json', fitted)
            arms = {}
            for arm, item in fitted['arms'].items():
                base_seen = fitted['baseline']['probes']['by_category'].get('seen_retention', {})
                arm_seen = item['probes']['by_category'].get('seen_retention', {})
                gates = dict(
                    historical_unchanged=bool(core_unchanged),
                    old_dev_loss_within_1pct=(
                        (item['selection'].get('lost', 0)
                         <= item['selection'].get('allowed_loss', 0))),
                    seen_retention_not_worse=(
                        arm_seen.get('exact', 0) >= base_seen.get('exact', 0)),
                    selected_has_real_checkpoint=(item['selection'].get('step', 0) > 0),
                )
                item['gates'] = gates
                arms[arm] = {k: v for k, v in item.items() if k != 'probe_records'}
            result.update(
                status='DIAGNOSTIC',
                baseline=fitted['baseline'],
                arms=arms,
                historical_unchanged=bool(core_unchanged),
                training_updates=args.updates * len(ARMS),
                note=('NEXUS-119 continual language acquisition diagnostic; '
                      'frozen baseline; no sealed exam; promotion NONE.'),
            )
        finally:
            del release, core, base, lexical, family, head
            gc.collect()
            if args.device == 'cuda':
                import torch
                torch.cuda.empty_cache()
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
