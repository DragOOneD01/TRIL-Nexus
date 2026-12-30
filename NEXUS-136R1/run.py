"""NEXUS-136R1 owner entry: concept-grounded language acquisition fix.

Fixes the NEXUS-136 study pair construction bug: attribute surfaces
(red/green/blue/yellow) are now paired with object surfaces instead of concept
IDs (attr:red/...).  Model, training, exam, budget and protocol are unchanged
from NEXUS-136 read-only modules.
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
    'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1',
    'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2',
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


VERSION = 'NEXUS-136R1'
REUSED_FILES = (
    ROOT / 'NEXUS-136/model136.py',
    ROOT / 'NEXUS-136/train136.py',
    ROOT / 'NEXUS-136/exam136.py',
    ROOT / 'NEXUS-136/lessons136.py',
    ROOT / 'NEXUS-090R1/access090r1.py',
    ROOT / 'NEXUS-090R1/gates090r1.py',
    ROOT / 'NEXUS-090R3/runtime090r3.py',
    ROOT / 'NEXUS-090R3/run.py',
    ROOT / 'NEXUS-086R1/quant086.py',
    ROOT / 'NEXUS-090/head090.py',
)


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True,
                          allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def _rate(value):
    return f"{value:.1%}" if isinstance(value, (int, float)) else 'n/a'


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Concept-grounded language acquisition: learned concept memory + lexical association + HRL grounding.',
             'NEXUS-136R1 fixes the corpus study-pair surface lookup; model, curriculum, budget and evaluation are unchanged from NEXUS-136.',
             'Arms: concept_first / direct x frozen native core / frozen native core + trainable NEXUS-136 HRL grounding adapter.',
             'No external LLM; historical checkpoints, native core weights and all older artifacts are read-only.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    lines += ['## Integrity and native HRL gates', '',
              f"- Historical core unchanged: `{data.get('historical_unchanged')}`.",
              f"- NEXUS-090R1 native access regressions: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`.",
              f"- Native retention match: `{data.get('retention_match')}`.",
              f"- Retention counts: `{data.get('retention')}`.", '']
    arms = data.get('arms') or {}
    selections = data.get('selections') or {}
    if arms:
        lines += ['## Cold exam (held-out attribute-object compositions)', '',
                  '| Arm | Selected step | Candidate recall | Objective exact | Native executed | Answer correct |',
                  '|---|---:|---:|---:|---:|---:|']
        for arm in sorted(arms):
            item = arms[arm]['overall'] if 'overall' in arms[arm] else arms[arm]
            selection = selections.get(arm, {})
            lines.append(
                f"| {arm} | {selection.get('step', '?')} | "
                f"{_rate(item.get('candidate_recall_rate'))} | "
                f"{_rate(item.get('objective_exact_rate'))} | "
                f"{_rate(item.get('native_executed_rate'))} | "
                f"{_rate(item.get('answer_correct_rate'))} |")
        lines.append('')
        lines += ['### By action concept', '',
                  '| Arm | Action | Total | Candidate recall | Objective exact | Native executed | Answer correct |',
                  '|---|---|---:|---:|---:|---:|---:|']
        for arm in sorted(arms):
            by_action = (arms[arm].get('by_action') or {})
            for action, item in sorted(by_action.items()):
                lines.append(
                    f"| {arm} | {action} | {item['total']} | "
                    f"{_rate(item['candidate_recall_rate'])} | "
                    f"{_rate(item['objective_exact_rate'])} | "
                    f"{_rate(item['native_executed_rate'])} | "
                    f"{_rate(item['answer_correct_rate'])} |")
        lines.append('')
    if selections:
        lines += ['## Selection (behavioral development)', '']
        for arm, selection in sorted(selections.items()):
            metrics = selection.get('metrics') or {}
            lines.append(
                f"- `{arm}`: step `{selection.get('step')}`, dev objective exact "
                f"`{metrics.get('objective_exact')}/{metrics.get('total')}`, "
                f"answer correct `{metrics.get('answer_correct')}/{metrics.get('total')}`.")
        lines.append('')
    if data.get('gates'):
        lines += ['## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## Scope and limits', '',
              '- New concept-grounded candidate architecture; synthetic formal-inventory curriculum.',
              '- Concept labels/surfaces are curriculum data; no hardcoded answer table at runtime.',
              '- `frozen` keeps the native core read-only; `trainable` trains a new NEXUS-136 HRL grounding adapter, not historical core weights.',
              '- Cold exam uses held-out attribute-item compositions of seen concepts; gold objectives/answers are evaluator-only.',
              '- Successful native execution is not semantic certification; human semantic audit remains pending.',
              '- `promotion` remains `NONE`; owner decision required before any promotion.', '']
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
        for path in REUSED_FILES:
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, choices=(256, 512, 1024, 2048),
                        default=2048)
    parser.add_argument('--seed', type=int, default=136031)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-136R1/runs')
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
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'all':
            write(args.out / 'competencies.json', inventory())
            prepared = args.prepared or (args.out / 'prepared')
            if not args.prepared:
                from lessons136 import prepare
                prepare(prepared)
            from train136 import fit
            result.update(fit(core, args.out, prepared, args, emit))
            write(args.out / 'training.json', result)
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold = args.out / 'cold-exam'
            command = [
                sys.executable, '-u', '-B', str(HERE / 'run.py'),
                '--mode', 'exam', '--device', args.device,
                '--fit-dir', str(args.out), '--prepared', str(prepared),
                '--out', str(cold), '--child',
            ]
            proc = subprocess.run(command, cwd=ROOT, check=False)
            if (cold / 'summary.json').is_file():
                result.update({key: value for key, value
                               in load(cold / 'summary.json').items()
                               if key != 'command'})
            result['cold_command'] = command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        else:
            from exam136 import examine
            result.update(examine(release, core, base, lexical, family, head,
                                  args.out, args.fit_dir, args.prepared, emit,
                                  args))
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
