"""NEXUS-130R1 owner entry: pair-invariance causal repair with fresh split fix.

Fixes NEXUS-130 preparation failure (template 6 surface pool exhausted) by
skipping exhausted template 6 and recording it; all other arms/protocol/
checkpoints unchanged. No historical checkpoint is modified; promotion NONE.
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
    'NEXUS-130R1', 'NEXUS-130', 'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115',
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
from prepare130 import prepare130
import train130
train130.VERSION = 'NEXUS-130R1'
from train130 import ARMS, ARM_DESCRIPTIONS, fit_arm


VERSION = 'NEXUS-130R1'
SOURCE_FILES = (
    ROOT / 'NEXUS-130/train130.py',
    ROOT / 'NEXUS-116R1/train116r1.py',
    ROOT / 'NEXUS-116R1/model116r1.py',
    ROOT / 'NEXUS-116R1/realizer116.py',
    ROOT / 'NEXUS-116R1/lessons116r1.py',
    ROOT / 'NEXUS-116R1/corpus116r1.py',
    ROOT / 'NEXUS-115/corpus115.py',
    ROOT / 'NEXUS-113/corpus113.py',
)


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


def write_json(path, data):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)


def _arm_summary(arm, training, cold):
    metrics = (training.get('selection') or {}).get('metrics') or {}
    cold = cold or {}
    parse = cold.get('parse_active') or {}
    realization = cold.get('realization') or {}
    beam = realization.get('beam_faithful') or {}
    gates = cold.get('gates') or {}
    return dict(
        arm=arm,
        description=ARM_DESCRIPTIONS[arm],
        selected_step=(training.get('selection') or {}).get('step'),
        selected_sha256=(training.get('selection') or {}).get('sha256'),
        dev_parse_exact=metrics.get('parse_exact'),
        dev_parse_total=metrics.get('total'),
        dev_novel_parse_exact=metrics.get('novel_parse_exact'),
        dev_realize_faithful=metrics.get('realize_faithful'),
        dev_composed=training.get('dev_composed', {}).get('realization', {}),
        exam_parse_exact=parse.get('parse_exact'),
        exam_parse_total=parse.get('total'),
        exam_novel_parse_exact=parse.get('novel_parse_exact'),
        exam_beam_faithful=f"{beam.get('seen', 0)}/{beam.get('seen_total', 0)} seen, "
                           f"{beam.get('novel', 0)}/{beam.get('novel_total', 0)} novel",
        exam_beam_faithful_rate=beam.get('rate'),
        gates=gates,
        gates_failed=[name for name, ok in gates.items() if not ok],
        training_seconds=training.get('seconds'),
        exam_seconds=cold.get('seconds'),
    )


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Pair-invariance causal repair with fresh prepared split; frozen NEXUS-115 source; fresh NEXUS-130R1 checkpoints; no historical modification.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; local training updates — {data.get('training_updates', 0)}.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    prep = data.get('prepared') or {}
    seal = load(Path(prep['path']) / 'seal.json') if prep.get('path') else {}
    lines += ['## Fresh split', '',
              f"- Study cases: `{((seal.get('partitions') or {}).get('study') or {}).get('cases')}`; "
              f"development cases: `{((seal.get('partitions') or {}).get('development') or {}).get('cases')}`; "
              f"exam cases: `{((seal.get('partitions') or {}).get('exam') or {}).get('cases')}`.",
              f"- Skipped templates: `{seal.get('skipped_templates')}`.",
              '- Cause: template 6 finite surface pool was exhausted by NEXUS-115, NEXUS-116 and NEXUS-116R1; NEXUS-130R1 records and skips it.', '']
    lines += ['## Arms', '',
              '| Arm | Description | Selected step | Dev parse | Dev novel parse | Dev faithful | Exam parse | Exam beam faithful | Failed gates |',
              '|---|---|---:|---:|---:|---:|---:|---|---|']
    for arm in data.get('arms', {}):
        item = data['arms'][arm]
        lines.append(
            f"| {arm} | {item['description']} | {item['selected_step']} | "
            f"{item['dev_parse_exact']}/{item['dev_parse_total']} | "
            f"{item['dev_novel_parse_exact']} | {item['dev_realize_faithful']} | "
            f"{item['exam_parse_exact']}/{item['exam_parse_total']} | "
            f"{item['exam_beam_faithful']} | `{item['gates_failed']}` |")
    lines += ['', '## Pair-invariance interpretation', '',
              '- A vs B (random batch) isolates buggy invariance vs no invariance under matched sampling.',
              '- C vs D (paired batch) isolates correct vs deranged partners under matched batch.',
              '- C vs E (paired batch) isolates correct invariance vs no invariance under matched batch.',
              '- B vs C changes both invariance and batch construction; not a pure causal contrast.', '']
    for arm, item in data.get('arms', {}).items():
        lines += [f"## Arm: {arm}", '',
                  f"- {item['description']}.",
                  f"- Selected checkpoint step `{item['selected_step']}` sha256 `{item['selected_sha256']}`.",
                  f"- Exam parse exact `{item['exam_parse_exact']}/{item['exam_parse_total']}`; novel `{item['exam_novel_parse_exact']}`; beam faithful `{item['exam_beam_faithful']}`.",
                  f"- Gates failed: `{item['gates_failed']}`.", '']
    lines += ['## Scope note', '',
              'Fresh split excludes NEXUS-115/NEXUS-116/NEXUS-116R1 prepared surfaces; template 6 is exhausted and skipped. Historical checkpoints remain frozen; only NEXUS-130R1 arms are trained. Promotion remains NONE.', '']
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
        for path in SOURCE_FILES:
            if path.is_file():
                zip.write(path, 'source/' + VERSION + '/reused/' + path.name)


def main():
    import torch
    from study091r4 import setup
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--updates', type=int, choices=(64, 128, 256, 512), default=256)
    parser.add_argument('--beam', type=int, choices=(4, 8, 16, 32), default=16)
    parser.add_argument('--seed', type=int, default=116131)
    parser.add_argument('--source-fit-dir', type=Path,
                        default=ROOT / 'NEXUS-115/runs/predicate-v1')
    parser.add_argument('--arms', default=','.join(ARMS))
    parser.add_argument('--skip-exam', action='store_true')
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-130R1/runs')
    args.out = path
    args.source_fit_dir = args.source_fit_dir.resolve()
    selected_arms = [arm.strip() for arm in args.arms.split(',') if arm.strip()]
    if not selected_arms or any(arm not in ARMS for arm in selected_arms):
        parser.error(f'arms must be subset of {ARMS}')
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0,
                  training_updates=args.updates * len(selected_arms),
                  arms_requested=selected_arms,
                  seed=args.seed, updates=args.updates,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   sources={p.name: sha(p) for p in HERE.iterdir()
                            if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in SOURCE_FILES if p.is_file()}))
        write(args.out / 'competencies.json', inventory())
        prepared = args.out / 'prepared'
        excluded = [ROOT / 'NEXUS-115/runs/predicate-v1/prepared']
        excluded += [p for p in ROOT.glob('NEXUS-116*/runs/*/prepared') if p.is_dir()]
        prepare130(prepared, excluded)
        write(args.out / 'prepared-exclusions.json',
              dict(excluded=[str(p) for p in excluded if p.is_dir()]))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', dict(device=args.device))
        arm_results = {}
        arm_summaries = {}
        try:
            for arm in selected_arms:
                arm_folder = args.out / 'arms' / arm
                arm_folder.mkdir(parents=True, exist_ok=False)
                emit('ARM_START', dict(arm=arm, updates=args.updates,
                                       prepared=str(prepared)))
                training = fit_arm(
                    core, arm_folder, prepared, args.source_fit_dir,
                    args, emit, arm)
                write(arm_folder / 'training.json', training)
                emit('ARM_TRAINED', dict(
                    arm=arm, selected_step=training['selection']['step']))
                cold = None
                if not args.skip_exam:
                    cold_folder = arm_folder / 'cold-exam'
                    command = [
                        sys.executable, '-u', '-B', str(HERE / 'exam130.py'),
                        '--device', args.device, '--beam', str(args.beam),
                        '--fit-dir', str(arm_folder),
                        '--prepared', str(prepared),
                        '--out', str(cold_folder),
                    ]
                    proc = subprocess.run(command, cwd=ROOT, check=False)
                    if proc.returncode or not (cold_folder / 'summary.json').is_file():
                        raise RuntimeError(f'Cold exam failed for arm {arm}; see {cold_folder}')
                    cold = load(cold_folder / 'summary.json')
                arm_results[arm] = dict(training=training, cold_exam=cold)
                arm_summaries[arm] = _arm_summary(arm, training, cold)
                emit('ARM_DONE', dict(arm=arm, summary=arm_summaries[arm]))
                del arm_results[arm]['training']['curves']
                gc.collect()
                if args.device == 'cuda':
                    torch.cuda.empty_cache()
        finally:
            del release, core, base, lexical, family, head
        result.update(
            status='DIAGNOSTIC',
            arms=arm_summaries,
            raw_arms=arm_results,
            prepared={'path': str(prepared),
                      'seal_sha256': sha(prepared / 'seal.json'),
                      'partitions': load(prepared / 'seal.json')['partitions']},
            note=('NEXUS-130R1 pair-invariance causal repair with fresh split; '
                  'arms A/B/C/D/E; cold exam separate process; promotion NONE.'),
        )
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', dict(detail=result['error']))
    result['seconds'] = time.monotonic() - start
    write_json(args.out / 'summary.json', result)
    write_json(args.out / 'results.json', result)
    report(args.out, result)
    emit('DONE', dict(status=result['status'], folder=str(args.out)))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
