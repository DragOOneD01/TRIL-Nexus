"""NEXUS-117R1 owner entry point: hierarchical type curriculum revision.

Revision of NEXUS-117 fixing the post-step metric KeyError and making fresh
development/exam sampling category-balanced. Default --arm both trains two
matched 128x2 arms on the same fresh corpus:
  curriculum: identity/category -> subtype contrast -> full study
  direct:     full study from step 1
and runs a separate cold-exam child process per arm.
"""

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
from cognition094 import PARENT_SHA, inventory
from corpus091r3 import load, sha, write


def log(folder, display):
    def emit(stage, fields=None, **kwargs):
        payload = dict(stage=stage)
        if fields:
            payload.update(fields)
        payload.update(kwargs)
        line = json.dumps(payload, ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _metric_brief(metrics):
    if not metrics:
        return '-'
    return (f"parse {metrics.get('parse_exact', 0)}/{metrics.get('total', 0)}, "
            f"novel {metrics.get('novel_parse_exact', 0)}/{metrics.get('novel_total', 0)}, "
            f"constraints {metrics.get('constraints_exact', 0)}/{metrics.get('total', 0)}, "
            f"type_cat {metrics.get('type_category_exact', 0)}/{metrics.get('total', 0)}, "
            f"item_cat {metrics.get('item_category_exact', 0)}/{metrics.get('total', 0)}")


def report(folder, data):
    lines = [f"# NEXUS-117R1 — {data.get('status')}", '',
             'Production promotion — none.',
             'Hierarchical type curriculum (category supervision + ordered training vs direct).',
             f"Teacher calls — {data.get('teacher_calls', 0)}.", '']
    arms = data.get('arms') or {}
    for arm in sorted(arms):
        item = arms[arm]
        lines.append(f"## Arm: {arm}")
        lines.append('')
        lines.append(f"- Training status: `{item.get('status')}`; selection parse — "
                     f"`{(item.get('selection_parse') or {}).get('step')}`; reverse — "
                     f"`{(item.get('selection_reverse') or {}).get('step')}`.")
        cold = item.get('cold') or {}
        if cold:
            lines.append(f"- Cold status: `{cold.get('status')}`; promotion — `{cold.get('promotion')}`.")
            lines.append(f"- Parse active: {_metric_brief(cold.get('parse_active'))}.")
            realization = cold.get('realization') or {}
            for name in ('greedy', 'beam_top_reverse', 'beam_verified',
                         'beam_faithful', 'beam_oracle'):
                if name in realization:
                    r = realization[name]
                    lines.append(f"- {name}: seen {r.get('seen')}/{r.get('seen_total')}, "
                                 f"novel {r.get('novel')}/{r.get('novel_total')}, "
                                 f"overall {r.get('rate', 0):.4f}.")
            contract = cold.get('contract') or {}
            if contract:
                lines.append(f"- Contract distinct: {contract.get('schema_distinct_correct')}/"
                             f"{contract.get('total_pairs')}; fidelity: "
                             f"{contract.get('left_fidelity_preserved', 0) + contract.get('right_fidelity_preserved', 0)}/"
                             f"{contract.get('fidelity_total')}.")
            open_lex = cold.get('open_lexeme') or {}
            if open_lex:
                lines.append(f"- Unseen lexeme probes: active {open_lex.get('active_exact')}/"
                             f"{open_lex.get('total')}; teacher {open_lex.get('teacher_exact')}/"
                             f"{open_lex.get('total')}.")
            if cold.get('gates'):
                lines.append(f"- Gates: `{cold['gates']}`.")
        lines.append('')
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
                zip.write(path, 'source/NEXUS-117R1/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--arm', choices=('both', 'curriculum', 'direct'), default='both')
    parser.add_argument('--updates', type=int, choices=(64, 128, 256, 512), default=256)
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--seed', type=int, default=117031)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-117R1/runs')
    args.out = path
    for key in ('prepared', 'fit_dir'):
        item = getattr(args, key)
        if item is not None:
            setattr(args, key, item.resolve())
    if args.mode == 'exam' and (args.fit_dir is None or args.prepared is None):
        parser.error('exam mode requires --fit-dir and --prepared')
    if args.mode == 'all' and args.arm == 'both':
        arm_list = ['curriculum', 'direct']
    else:
        arm_list = [args.arm] if args.arm != 'both' else ['curriculum']
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-117R1', status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-117R1', parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'all':
            write(args.out / 'competencies.json', inventory())
            prepared = args.prepared or args.out / 'prepared'
            if not args.prepared:
                from lessons117r1 import prepare
                prepare(prepared)
            from train117r1 import fit
            fit_result = fit(core, args.out, prepared, args, emit)
            write(args.out / 'training.json', fit_result)
            result.update(status='TRAINED_DIAGNOSTIC', training=fit_result,
                          arms=fit_result.get('arms', {}))
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold_results = {}
            for arm in fit_result.get('arms', {}):
                cold_out = args.out / arm / 'cold-exam'
                command = [sys.executable, '-u', '-B', str(HERE / 'run.py'),
                           '--mode', 'exam', '--device', args.device, '--arm', arm,
                           '--beam', str(args.beam), '--fit-dir', str(args.out / arm),
                           '--prepared', str(prepared), '--out', str(cold_out), '--child']
                proc = subprocess.run(command, cwd=ROOT, check=False)
                if (cold_out / 'summary.json').is_file():
                    cold = load(cold_out / 'summary.json')
                    cold_results[arm] = cold
                    result['arms'][arm]['cold'] = cold
                    result['arms'][arm]['cold_command'] = command
                if proc.returncode:
                    raise RuntimeError(f'Cold examination failed for {arm}. See {cold_out}')
            if cold_results:
                result['status'] = 'DIAGNOSTIC'
                result['cold_arms'] = {arm: {
                    'status': c.get('status'),
                    'parse_active': c.get('parse_active'),
                    'realization': c.get('realization'),
                    'contract': c.get('contract'),
                    'open_lexeme': c.get('open_lexeme'),
                    'gates': c.get('gates')} for arm, c in cold_results.items()}
        else:
            fit_dir = args.fit_dir
            if args.arm == 'both':
                # explicit exam invocation with both arms is invalid; users pass fit-dir per arm
                parser.error('exam mode requires --arm curriculum or direct with matching --fit-dir')
            from exam117r1 import examine
            result.update(examine(release, core, base, lexical, family, head,
                                  args.out, fit_dir, args.prepared, emit, args.beam))
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    if not args.child:
        archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
