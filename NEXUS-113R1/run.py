"""NEXUS-113R1 owner entry point: isolated verifier and split checks."""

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
    'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111',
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


def _parse_table(lines, title, metrics):
    lines += ['', f'## {title}', '',
              '| Metric | Value | Total |', '|---|---:|---:|',
              f"| Parse exact | {metrics['parse_exact']} | {metrics['total']} |",
              f"| Novel-combo parse exact | {metrics['novel_parse_exact']} | {metrics['novel_total']} |",
              f"| Seen-combo parse exact | {metrics['seen_parse_exact']} | {metrics['seen_total']} |",
              f"| Intent | {metrics['intent']} | {metrics['total']} |",
              f"| Relation | {metrics['relation']} | {metrics['total']} |",
              f"| Structure | {metrics['structure']} | {metrics['total']} |",
              f"| Polarity | {metrics['polarity']} | {metrics['total']} |",
              f"| Constraints exact | {metrics['constraints_exact']} | {metrics['total']} |",
              f"| Arguments bound | {metrics['arguments']} | {metrics['total']} |"]


def report(folder, data):
    lines = [f"# NEXUS-113R1 — {data['status']}", '',
             'Production promotion — none.',
             f"Arm — split=`{data.get('split')}`, verifier=`{data.get('verifier')}`; Semantic Contract v2 staged 128x2.",
             'Verifier checks are isolated: original split vs shifted split, and active parser vs frozen Stage-A parser.']
    _parse_table(lines, 'Active model parse', data.get('parse_active'))
    _parse_table(lines, 'Frozen Stage-A parser parse', data.get('parse_teacher'))
    if data.get('verifier') == 'active':
        lines += ['', 'Realization/contract verification below uses the **active model parser** as verifier.']
    else:
        lines += ['', 'Realization/contract verification below uses the **frozen Stage-A parser** as verifier.']
    realization = data.get('realization')
    if realization:
        lines += ['', '## Realization (reparsed by selected verifier)', '',
                  '| Variant | Seen | Seen total | Novel | Novel total | Overall rate |',
                  '|---|---:|---:|---:|---:|---:|']
        for name in ('greedy', 'beam_top_reverse', 'beam_verified', 'beam_oracle'):
            item = realization.get(name)
            if not item:
                continue
            lines.append(
                f"| {name} | {item['seen']} | {item['seen_total']} | "
                f"{item['novel']} | {item['novel_total']} | {item['rate']:.4f} |")
        lines += ['', '`beam_oracle` only diagnoses whether a correct candidate exists in the beam; it is not a deployable decoder.']
    contract = data.get('contract')
    if contract:
        lines += ['', '## Contract v2 probes (selected verifier)', '',
                  '| Pair | Contrast | Schema distinct | Left verifier | Right verifier | Left active | Right active | Left verified | Right verified | Left fidelity | Right fidelity |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for item in contract['records']:
            lines.append(
                f"| {item['label']} | {item['contrast']} | {item['observed_schema_distinct']} | "
                f"{item['left_parse_exact_verifier']} | {item['right_parse_exact_verifier']} | "
                f"{item['left_parse_exact_active']} | {item['right_parse_exact_active']} | "
                f"{item['left_chosen_exact']} | {item['right_chosen_exact']} | "
                f"{item['left_fidelity_preserved']} | {item['right_fidelity_preserved']} |")
        lines += ['', f"Schema distinct correct: {contract['schema_distinct_correct']}/{contract['total_pairs']}; "
                      f"fidelity tokens preserved: {contract['left_fidelity_preserved'] + contract['right_fidelity_preserved']}/{contract['fidelity_total']}; "
                      f"verifier left/right exact: {contract['left_parse_exact_verifier']}/{contract['total_pairs']} / {contract['right_parse_exact_verifier']}/{contract['total_pairs']}; "
                      f"active left/right exact: {contract['left_parse_exact_active']}/{contract['total_pairs']} / {contract['right_parse_exact_active']}/{contract['total_pairs']}."]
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
                zip.write(path, 'source/NEXUS-113R1/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--split', choices=('original', 'shifted'), default='original')
    parser.add_argument('--verifier', choices=('active', 'teacher'), default='active')
    parser.add_argument('--updates', type=int, choices=(128, 256, 512, 1024), default=512)
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--seed', type=int, default=113131)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-113R1/runs')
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
    result = dict(version='NEXUS-113R1', status='FAIL', promotion='NONE',
                  teacher_calls=0, split=args.split, verifier=args.verifier,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version='NEXUS-113R1', parent_sha256=PARENT_SHA,
                   split=args.split, verifier=args.verifier,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'all':
            write(args.out / 'competencies.json', inventory())
            prepared = args.prepared or args.out / 'prepared'
            if not args.prepared:
                from lessons113r1 import prepare
                prepare(prepared, args.split)
            from train113r1 import fit
            result.update(fit(core, args.out, prepared, args, emit))
            write(args.out / 'training.json', result)
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold = args.out / 'cold-exam'
            command = [sys.executable, '-u', '-B', str(HERE / 'run.py'), '--mode', 'exam',
                       '--device', args.device, '--beam', str(args.beam),
                       '--verifier', args.verifier,
                       '--fit-dir', str(args.out),
                       '--prepared', str(prepared), '--out', str(cold), '--child']
            proc = subprocess.run(command, cwd=ROOT, check=False)
            if (cold / 'summary.json').is_file():
                result.update({k: v for k, v in load(cold / 'summary.json').items()
                               if k != 'command'})
            result['cold_command'] = command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        else:
            from exam113r1 import examine
            result.update(examine(release, core, base, lexical, family, head,
                                  args.out, args.fit_dir, args.prepared, emit,
                                  args.beam, args.verifier))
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
