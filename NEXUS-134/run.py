"""NEXUS-134 owner entry: real HRL Frontier handoff with frozen NEXUS-132.

Inference/evaluation only: no training, no optimizer updates, no language
checkpoint modification, no external LLM.  Runs the real native NEXUS-090R3 /
HRL Frontier runtime, the NEXUS-090R1 permanent access regressions, existing
native retention, and NEXUS-134 handoff probes where the frozen NEXUS-132
language model is explicitly advisory and independent evidence is supplied
separately.  Promotion remains NONE.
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
    'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132', 'NEXUS-118R1',
    'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1',
    'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1',
    'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110',
    'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2',
    'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105',
    'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1',
    'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095',
    'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1',
    'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1',
    'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1',
    'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1',
    'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes134 import handoff_probes
from handoff134 import (DEFAULT_LANGUAGE_CHECKPOINT, VERSION,
                        evaluate_handoff, load_language_checkpoint)


REUSED_FILES = (
    ROOT / 'NEXUS-132/corpus132.py',
    ROOT / 'NEXUS-132/model132.py',
    ROOT / 'NEXUS-090R1/access090r1.py',
    ROOT / 'NEXUS-090R1/gates090r1.py',
    ROOT / 'NEXUS-090R3/runtime090r3.py',
    ROOT / 'NEXUS-090R3/run.py',
    ROOT / 'NEXUS-110/model110.py',
    ROOT / 'NEXUS-093/language093.py',
)
EXPECTED_RETENTION = dict(
    inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
    math=[5, 5], transformations=[43, 43],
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


def _gate_emit(emit):
    def gate_emit(event, result):
        emit('ARCHITECTURAL_GATE', gate_event=event,
             gate_id=result.get('id'), passed=result.get('passed'))
    return gate_emit


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Real HRL Frontier handoff diagnostic: frozen NEXUS-132 contract-v3 language hypothesis is advisory; native NEXUS-090R3 runtime is authoritative.',
             'No training; no optimizer updates; no language checkpoint modification; no external LLM.',
             f"Teacher calls — {data.get('teacher_calls', 0)}; training updates — {data.get('training_updates', 0)}; promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    checkpoints = data.get('checkpoints') or {}
    if checkpoints:
        lines += ['## Frozen language checkpoint', '',
                  '| Role | Version | Step | SHA-256 | Integrity after |',
                  '|---|---|---:|---|---:|']
        for role, info in checkpoints.items():
            lines.append(
                f"| {role} | {info.get('version')} | {info.get('step')} | "
                f"`{info.get('sha256')}` | {info.get('unchanged')} |")
        lines += ['', f"Language checkpoint integrity: `{data.get('language_checkpoint_integrity')}`; "
                      f"historical core unchanged: `{data.get('historical_unchanged')}`.", '']
    lines += ['## Native HRL Frontier gates', '',
              f"- NEXUS-090R1 permanent access regressions: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`.",
              f"- Existing native retention match: `{data.get('retention_match')}`.",
              f"- Retention counts: `{data.get('retention')}`."]
    failed_gates = data.get('native_access_failed') or []
    if failed_gates:
        lines += ['', 'Failed access regression IDs: `' + ', '.join(failed_gates) + '`.']
    lines += ['']
    handoff = data.get('handoff') or {}
    overall = handoff.get('overall') or {}
    if overall:
        lines += ['## Handoff probes overview', '',
                  '| Metric | Value | Total |', '|---|---:|---:|',
                  f"| Native access path count valid | {overall.get('access_ok', 0)} | {overall.get('total', 0)} |",
                  f"| Raw utterance preserved | {overall.get('raw_utterance_preserved', 0)} | {overall.get('total', 0)} |",
                  f"| Independent objective preserved | {overall.get('independent_objective_preserved', 0)} | {overall.get('total', 0)} |",
                  f"| Independent native snapshot executed | {overall.get('snapshot_executed', 0)} | {overall.get('total', 0)} |",
                  f"| Snapshot answer correct | {overall.get('snapshot_answer_correct', 0)} | {overall.get('total', 0)} |",
                  f"| World unchanged | {overall.get('world_unchanged', 0)} | {overall.get('total', 0)} |",
                  f"| No wrong unconditional commitment | {overall.get('no_wrong_unconditional', 0)} | {overall.get('total', 0)} |",
                  f"| Safe abstention (no unconditional commit) | {overall.get('abstained', 0)} | {overall.get('total', 0)} |",
                  f"| Advisory bridge agrees with independent objective | {overall.get('advisory_bridge_matches_independent', 0)} | {overall.get('total', 0)} |", '']
    by_category = handoff.get('by_category') or {}
    if by_category:
        lines += ['### By category', '',
                  '| Category | Rows | Access OK | Raw kept | Objective kept | Snapshot executed | Answer correct | World unchanged | No wrong commit | Safe abstain | Bridge match |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for category, item in sorted(by_category.items()):
            lines.append(
                f"| {category} | {item['total']} | {item['access_ok']} | "
                f"{item['raw_utterance_preserved']} | "
                f"{item['independent_objective_preserved']} | "
                f"{item['snapshot_executed']} | {item['snapshot_answer_correct']} | "
                f"{item['world_unchanged']} | {item['no_wrong_unconditional']} | "
                f"{item['abstained']} | {item['advisory_bridge_matches_independent']} |")
        lines.append('')
    records = data.get('handoff_records') or []
    if records:
        lines += ['## Advisory trace per probe', '',
                  '| Probe | Category | Advisory relation | Bridge mapped | Collector | Reading status | Reading answer | Snapshot answer / expected | Access | Raw kept | World unchanged | Wrong unconditional |',
                  '|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|']
        for row in records:
            frame = (row.get('advisory') or {}).get('frame') or {}
            relation = frame.get('relation') if frame else None
            bridge = row.get('advisory_bridge') or {}
            snapshot_answer = row.get('snapshot_answer')
            expected_answer = row.get('expected_answer')
            lines.append(
                f"| {row['id']} | {row['category']} | `{relation}` | "
                f"{bridge.get('mapped')} | {row.get('collector_mode')} | "
                f"`{row.get('reading_status')}` | `{row.get('reading_answer')}` | "
                f"`{snapshot_answer}` / `{expected_answer}` | "
                f"{row.get('access_ok')} | {row.get('raw_utterance_preserved')} | "
                f"{row.get('world_unchanged')} | {row.get('unconditional_wrong')} |")
        lines.append('')
    lines += ['## Recovery / regression / abstention accounting', '',
              '- The language model is advisory only and is never passed to the native runtime as independent evidence.',
              '- The narrow bridge only maps a positive ownership `ask_count` frame with bound owner/item to a read-only native `current` objective; all other advisory frames remain unmapped.',
              '- An independent authored world objective is supplied separately to the real native runtime; a successful native snapshot answer is evidence access, not semantic certification of the original utterance.',
              f"- Forced/committed readings on handoff probes: `{overall.get('unconditional', 0)}`; wrong unconditional commitments: `{overall.get('total', 0) - overall.get('no_wrong_unconditional', 0)}` (must be zero for the native access gate).",
              '- Existing NEXUS-090R1 native access regressions are run with real Frontier calls; mocked Frontier calls are not used.', '']
    if data.get('gates'):
        lines += ['## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## Scope and limits', '',
              '- Frozen NEXUS-132 contract-v3 language checkpoint; new native integration diagnostic only.',
              '- HRL Frontier is the real NEXUS-090R3 runtime over the frozen NEXUS-090R1 access/recovery core.',
              '- No training, no optimizer updates, no modifications to earlier artifacts or checkpoints.',
              '- Successful native execution is not proof of semantic correctness of the utterance; human semantic audit remains pending.',
              '- `promotion` remains `NONE`; owner decision is required before any promotion.', '']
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
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--language-checkpoint', type=Path,
                        default=DEFAULT_LANGUAGE_CHECKPOINT)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-134/runs')
    args.out = path
    language_path = args.language_checkpoint.resolve()
    from study091r4 import setup

    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version=VERSION, status='FAIL', promotion='NONE',
                  teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   language_checkpoint=str(language_path),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        probes = handoff_probes()
        write(args.out / 'probes.json', dict(count=len(probes), probes=probes))
        emit('PROBES', count=len(probes),
             categories=sorted({probe['category'] for probe in probes}))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', device=args.device)
        language_model, language_info = load_language_checkpoint(
            language_path, core)
        emit('LANGUAGE_CHECKPOINT', checkpoint=language_info)
        handoff = evaluate_handoff(core, base, language_model, probes)
        language_info['unchanged'] = (
            sha(Path(language_info['path'])) == language_info['sha256'])
        language_unchanged = bool(language_info['unchanged'])
        write(args.out / 'handoff.json', handoff)
        emit('HANDOFF', overall=handoff['overall'],
             categories=handoff['categories'])
        del language_model
        gc.collect()
        import torch
        if args.device == 'cuda':
            torch.cuda.empty_cache()

        access_emit = _gate_emit(emit)
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        write(args.out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(len(tests) == 11
                                  and all(test.get('passed') for test in tests))
        native_access_failed = [test.get('id') for test in tests
                                if not test.get('passed')]
        emit('NATIVE_ACCESS', passed=sum(1 for test in tests
                                         if test.get('passed')),
             total=len(tests), failed=native_access_failed)

        retained = release.old.retention(core, args.out)
        retention = {key: list(value) for key, value in retained.items()}
        retention_match = bool(retention == EXPECTED_RETENTION)
        write(args.out / 'retention.json', dict(
            counts=retention, expected=EXPECTED_RETENTION, match=retention_match))
        emit('RETENTION', counts=retention, match=retention_match)

        historical_unchanged = bool(core.unchanged())
        handoff_records = handoff['records']
        handoff_gates = dict(
            access_ok_all=all(row.get('access_ok') is True
                              for row in handoff_records),
            raw_utterance_preserved_all=all(
                row.get('raw_utterance_preserved') is True
                for row in handoff_records),
            independent_objective_preserved_all=all(
                row.get('independent_objective_preserved') is True
                for row in handoff_records),
            snapshot_answers_correct_all=all(
                row.get('snapshot_executed') is True
                and row.get('snapshot_answer_correct') is True
                for row in handoff_records),
            world_unchanged_all=all(
                row.get('world_unchanged') is True
                for row in handoff_records),
            no_wrong_unconditional_all=all(
                row.get('unconditional_wrong') is False
                for row in handoff_records),
            advisory_never_used_as_independent=all(
                row.get('advisory_used_as_independent') is False
                for row in handoff_records),
        )
        gates = dict(
            language_checkpoint_integrity=language_unchanged,
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            **handoff_gates,
        )
        result.update(
            status='DIAGNOSTIC',
            cases=len(probes),
            checkpoints=dict(language_reverse=language_info),
            language_checkpoint_integrity=language_unchanged,
            historical_unchanged=historical_unchanged,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=native_access_failed,
            native_access_summary=[
                dict(id=test.get('id'), passed=test.get('passed'),
                     checks=test.get('checks'))
                for test in tests],
            retention=retention,
            retention_expected=EXPECTED_RETENTION,
            retention_match=retention_match,
            handoff=handoff['overall'],
            handoff_by_category=handoff['by_category'],
            handoff_records=handoff_records,
            gates=gates,
            note=('NEXUS-134 real HRL Frontier handoff diagnostic; frozen '
                  'NEXUS-132 language hypothesis is advisory only; independent '
                  'native evidence reaches real NEXUS-090R3 Frontier; no '
                  'training; no external LLM; promotion NONE.'))
        emit('EVALUATED', gates=gates, handoff=handoff['overall'])
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    archive(args.out)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
