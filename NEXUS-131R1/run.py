"""NEXUS-131R1 owner entry: NEXUS-131 report fix.

Same parser vs reverse/realizer diagnostic as NEXUS-131, fixing the report
KeyError by retaining per-case records in the summary result passed to the
report writer. Frozen checkpoints, probes, metrics and protocol unchanged.
"""

import argparse
import gc
import importlib.util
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
    'NEXUS-131R1', 'NEXUS-131', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2',
    'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115',
    'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112',
    'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109',
    'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107',
    'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100',
    'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1',
    'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1',
    'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4',
    'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4',
    'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088',
    'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085',
    'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write


def _load_131():
    path = ROOT / 'NEXUS-131/run.py'
    spec = importlib.util.spec_from_file_location('nexus131_run_for_r1', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


M = _load_131()
M.VERSION = 'NEXUS-131R1'
M.HERE = HERE
VERSION = 'NEXUS-131R1'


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


def main():
    import torch
    from study091r4 import setup
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=8)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-131R1/runs')
    args.out = path
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  beam=args.beam, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={
                       str(p.relative_to(ROOT)): sha(p)
                       for p in (*M.SOURCE_FILES, ROOT / 'NEXUS-131/run.py',
                                 ROOT / 'NEXUS-131/probes131.py')
                       if p.is_file()}))
        cases, pairs = M.build_cases()
        write(args.out / 'cases.json', dict(
            count=len(cases), pairs=pairs, cases=cases))
        emit('CASES', dict(count=len(cases), pairs=len(pairs),
                           categories=sorted({c['category'] for c in cases})))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        checkpoints = {}
        detailed = {}
        try:
            for name, ckpt_path in M.DEFAULT_CHECKPOINTS:
                model, info = M.load_checkpoint(ckpt_path, core)
                evaluated = M.evaluate_checkpoint(model, cases, pairs, args.beam)
                detailed[name] = evaluated['records']
                unchanged = sha(ckpt_path) == info['sha256']
                core_unchanged = bool(core.unchanged())
                checkpoints[name] = dict(
                    info=info,
                    checkpoint_unchanged=bool(unchanged),
                    core_unchanged=core_unchanged,
                    result=dict(
                        overall=evaluated['overall'],
                        by_category=evaluated['by_category'],
                        by_polarity=evaluated['by_polarity'],
                        error_classes=evaluated['error_classes'],
                        pairs=evaluated['pairs'],
                        records=evaluated['records'],
                    ),
                )
                emit('EVALUATED', dict(
                    checkpoint=name, overall=evaluated['overall'],
                    error_classes=evaluated['error_classes']))
                del model
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
            result.update(
                status='DIAGNOSTIC',
                cases=len(cases), pairs=len(pairs),
                checkpoints=checkpoints,
                historical_unchanged=bool(core.unchanged()),
                note=('NEXUS-131R1 parser vs reverse/realizer component diagnostic; '
                      'frozen checkpoints; fresh in-contract probes; no training; '
                      'promotion NONE.'),
            )
            write(args.out / 'results.json', dict(
                version=VERSION, checkpoints=detailed))
        finally:
            del release, core, base, lexical, family, head
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    M.report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    M.archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
