"""NEXUS-110 owner entry point: disentangled compositional-factorial translator."""

import argparse
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108',
    'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1',
    'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098',
    'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1',
    'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093',
    'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2',
    'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R1', 'NEXUS-090R2', 'NEXUS-090R3',
    'NEXUS-087', 'NEXUS-086R2', 'NEXUS-085', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
from cognition094 import PARENT_SHA, inventory
from corpus091r3 import load, sha, write


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def report(folder, data):
    lines = [f"# NEXUS-110 — {data['status']}", '',
             'Production promotion — none.',
             'Architecture — entity-masked parse + factor-specific attention + factor heads + additive factor embedding context; matched polarity pairs + contrastive/invariance auxiliary losses vs flat baseline; 128x2.']
    for label, key in (('Factorized', 'metrics_factorized'), ('Flat baseline', 'metrics_flat')):
        m = data.get(key)
        if not m:
            continue
        lines += ['', f'## {label}', '',
                  '| Metric | Value | Total |', '|---|---:|---:|',
                  f"| Parse exact | {m['parse_exact']} | {m['total']} |",
                  f"| Novel-combo parse exact | {m['novel_parse_exact']} | {m['novel_total']} |",
                  f"| Seen-combo parse exact | {m['seen_parse_exact']} | {m['seen_total']} |",
                  f"| Intent | {m['intent']} | {m['total']} |",
                  f"| Relation | {m['relation']} | {m['total']} |",
                  f"| Structure | {m['structure']} | {m['total']} |",
                  f"| Polarity | {m['polarity']} | {m['total']} |",
                  f"| Arguments bound | {m['arguments']} | {m['total']} |",
                  f"| Semantic realization | {m['realize_semantic']} | {m['total']} |",
                  f"| Novel-combo realization | {m['novel_realize_semantic']} | {m['novel_total']} |"]
    if data.get('gates'):
        lines += ['', f"Gates — {data['gates']}."]
    if data.get('error'):
        lines += ['', 'See summary.json for the blocking error.']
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
                zip.write(path, 'source/NEXUS-110/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, choices=(128, 256, 512, 1024, 2048), default=1024)
    parser.add_argument('--seed', type=int, default=110031)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-110/runs')
    args.out = path
    for key in ('prepared', 'fit_dir'):
        item = getattr(args, key)
        if item is not None:
            setattr(args, key, item.resolve())
    if args.mode == 'exam' and (args.fit_dir is None or args.prepared is None):
        parser.error('exam mode requires --fit-dir and --prepared')
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-110', status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-110', parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'all':
            write(args.out / 'competencies.json', inventory())
            prepared = args.prepared or args.out / 'prepared'
            if not args.prepared:
                from lessons110 import prepare
                prepare(prepared)
            from train110 import fit
            result.update(fit(core, args.out, prepared, args, emit))
            write(args.out / 'training.json', result)
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold = args.out / 'cold-exam'
            command = [sys.executable, '-u', '-B', str(HERE / 'run.py'), '--mode', 'exam',
                       '--device', args.device, '--fit-dir', str(args.out),
                       '--prepared', str(prepared), '--out', str(cold), '--child']
            proc = subprocess.run(command, cwd=ROOT, check=False)
            if (cold / 'summary.json').is_file():
                result.update({k: v for k, v in load(cold / 'summary.json').items()
                               if k != 'command'})
            result['cold_command'] = command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        else:
            from exam110 import examine
            result.update(examine(release, core, base, lexical, family, head,
                                  args.out, args.fit_dir, args.prepared, emit))
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    if not args.child:
        archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
