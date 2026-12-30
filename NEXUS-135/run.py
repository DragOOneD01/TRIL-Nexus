"""NEXUS-135 owner entry: autonomous objective grounding, 3 implementations x 4 arms.

Inference/evaluation only.  Three distinct implementations (L132, N090, BOTH)
are evaluated under four arms (A raw+memory, B advisory proposal, C wrong
proposal, D independent objective reference).  Correct objectives/answers are
evaluator-only in A/B/C.  HRL Frontier components are reused read-only from
NEXUS-090R3/NEXUS-090R1; no old version is rolled back and no parser veto or
deterministic objective router is added.  Promotion remains NONE.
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
    'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132',
    'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117',
    'NEXUS-116R1', 'NEXUS-116', 'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114',
    'NEXUS-113R1', 'NEXUS-113', 'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111',
    'NEXUS-110', 'NEXUS-109R1', 'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108',
    'NEXUS-107R2', 'NEXUS-107R1', 'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1',
    'NEXUS-105', 'NEXUS-100R1', 'NEXUS-100', 'NEXUS-099', 'NEXUS-098',
    'NEXUS-097R1', 'NEXUS-097', 'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1',
    'NEXUS-095', 'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093',
    'NEXUS-092R1', 'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2',
    'NEXUS-081R1', 'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2',
    'NEXUS-090R1', 'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2',
    'NEXUS-086R1', 'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E',
    'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes135 import grounding_probes
from grounding135 import (ARMS, DEFAULT_L132_CHECKPOINT, IMPLEMENTATIONS,
                          VERSION, evaluate_all, load_l132_checkpoint)


REUSED_FILES = (
    ROOT / 'NEXUS-132/corpus132.py',
    ROOT / 'NEXUS-132/model132.py',
    ROOT / 'NEXUS-090R1/access090r1.py',
    ROOT / 'NEXUS-090R1/gates090r1.py',
    ROOT / 'NEXUS-090R3/runtime090r3.py',
    ROOT / 'NEXUS-090R3/run.py',
    ROOT / 'NEXUS-086R1/quant086.py',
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


def _fraction(n, d):
    if not d:
        return 'n/a'
    return f'{n}/{d} ({n / d:.1%})'


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Autonomous objective grounding: three implementations (L132, N090, BOTH) x four arms (A raw+memory, B advisory proposal, C wrong proposal, D independent objective reference).',
             'Correct objectives/answers are evaluator-only in arms A/B/C; HRL Frontier components are real, read-only NEXUS-090R3/NEXUS-090R1; no parser veto and no deterministic objective router.',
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
    lines += ['## Native HRL Frontier checks', '',
              f"- NEXUS-090R1 permanent access regressions: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`.",
              f"- Existing native retention match: `{data.get('retention_match')}`.",
              f"- Retention counts: `{data.get('retention')}`.", '']
    cells = data.get('cells') or {}
    if cells:
        lines += ['## Three implementations × four arms', '',
                  'Rates are over answerable probes; `insufficient` abstention is over the two insufficient-evidence probes.  `D` is reference access only.', '',
                  '| Implementation | Arm | Candidate discovered | Objective selected | Entity roles | Relation | Native exec | Answer correct | Wrong uncond. | Justified abstention (insuff.) | Access OK | Raw kept |',
                  '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for implementation in IMPLEMENTATIONS:
            for arm in ARMS:
                item = cells.get(f'{implementation}-{arm}')
                if not item:
                    continue
                lines.append(
                    f"| {implementation} | {arm} | "
                    f"{_fraction(item['candidate_discovered'], item['answerable_total'])} | "
                    f"{_fraction(item['selected_objective_exact'], item['answerable_total'])} | "
                    f"{_fraction(item['entity_roles_exact'], item['answerable_total'])} | "
                    f"{_fraction(item['relation_exact'], item['answerable_total'])} | "
                    f"{_fraction(item['native_execution_correct'], item['answerable_total'])} | "
                    f"{_fraction(item['answer_correct'], item['answerable_total'])} | "
                    f"{item['wrong_unconditional']} | "
                    f"{_fraction(item['justified_abstention'], item['insufficient_total'])} | "
                    f"{item['access_ok']}/{item['total']} | "
                    f"{item['raw_utterance_preserved']}/{item['total']} |")
        lines.append('')
        lines += ['### Independent-objective reference arm D', '',
                  '| Implementation | Snapshot executed | Reference correct | Access OK | Raw kept | World unchanged |',
                  '|---|---:|---:|---:|---:|---:|']
        for implementation in IMPLEMENTATIONS:
            item = cells.get(f'{implementation}-D') or {}
            lines.append(
                f"| {implementation} | {item.get('snapshot_executed', 0)}/{item.get('total', 0)} | "
                f"{item.get('reference_correct', 0)}/{item.get('total', 0)} | "
                f"{item.get('access_ok', 0)}/{item.get('total', 0)} | "
                f"{item.get('raw_utterance_preserved', 0)}/{item.get('total', 0)} | "
                f"{item.get('world_unchanged', 0)}/{item.get('total', 0)} |")
        lines.append('')
    records = data.get('records') or []
    if records:
        lines += ['## Per-probe results (compact)', '',
                  '| Implementation | Arm | Probe | Reading | Selected exact | Candidate | Wrong uncond. | Justified abstention |',
                  '|---|---|---|---|---:|---:|---:|---:|']
        for row in records:
            lines.append(
                f"| {row['implementation']} | {row['arm']} | {row['probe_id']} | "
                f"`{row['reading_status']}` | {row['selected_objective_exact']} | "
                f"{row['candidate_discovered']} | {row['wrong_unconditional']} | "
                f"{row['justified_abstention']} |")
        lines.append('')
    if data.get('gates'):
        lines += ['## Diagnostic gates', '', f"`{data['gates']}`", '']
    lines += ['## Scope and limits', '',
              '- Objective grounding diagnostic only; no promotion.',
              '- No hidden deterministic objective router; proposals are advisory and HRL Frontier remains the access/recovery layer.',
              '- Implementations differ only in language proposal/recovery components; no old version was rolled back.',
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
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--language-checkpoint', type=Path,
                        default=DEFAULT_L132_CHECKPOINT)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-135/runs')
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
        probes = grounding_probes()
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   language_checkpoint=str(language_path),
                   implementations=list(IMPLEMENTATIONS), arms=list(ARMS),
                   probe_count=len(probes),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        write(args.out / 'probes.json', dict(count=len(probes), probes=probes))
        emit('PROBES', count=len(probes),
             categories=sorted({probe['category'] for probe in probes}))
        release, core, base, lexical, family, head = setup(args.device)
        emit('SETUP', device=args.device)
        l132_model, l132_info = load_l132_checkpoint(language_path, core)
        emit('LANGUAGE_CHECKPOINT', checkpoint=l132_info)
        evaluation = evaluate_all(core, base, l132_model)
        l132_info['unchanged'] = (
            sha(Path(l132_info['path'])) == l132_info['sha256'])
        language_unchanged = bool(l132_info['unchanged'])
        write(args.out / 'grounding.json', evaluation)
        emit('GROUNDING', cells={key: dict(
            candidate_discovered=value['candidate_discovered'],
            selected_objective_exact=value['selected_objective_exact'],
            native_execution_correct=value['native_execution_correct'],
            wrong_unconditional=value['wrong_unconditional'],
            justified_abstention=value['justified_abstention'],
            reference_correct=value['reference_correct'])
            for key, value in evaluation['cells'].items()})
        del l132_model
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

        records = evaluation['records']
        cells = evaluation['cells']
        gates = dict(
            language_checkpoint_integrity=language_unchanged,
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            access_ok_all=all(row.get('access_ok') is True for row in records),
            raw_utterance_preserved_all=all(
                row.get('raw_utterance_preserved') is True
                for row in records),
            world_unchanged_all=all(
                row.get('world_unchanged') is True for row in records),
            no_wrong_unconditional_all=all(
                row.get('wrong_unconditional') is False for row in records),
            reference_arm_correct=all(
                row.get('reference_correct') is True
                for row in records if row['arm'] == 'D'),
        )
        compact_records = [
            {key: row.get(key) for key in (
                'implementation', 'arm', 'probe_id', 'category',
                'reading_status', 'reading_answer',
                'selected_objective_exact', 'entity_roles_exact',
                'relation_exact', 'candidate_discovered',
                'native_attempt_correct', 'native_execution_correct',
                'answer_correct', 'wrong_unconditional',
                'justified_abstention', 'access_ok',
                'raw_utterance_preserved', 'world_unchanged',
                'proposal_provided', 'proposal_matches_expected',
                'snapshot_executed', 'reference_correct')}
            for row in records
        ]
        result.update(
            status='DIAGNOSTIC',
            cases=len(probes),
            checkpoints=dict(language_l132=l132_info),
            language_checkpoint_integrity=language_unchanged,
            historical_unchanged=historical_unchanged,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=native_access_failed,
            retention=retention,
            retention_expected=EXPECTED_RETENTION,
            retention_match=retention_match,
            cells=cells,
            records=compact_records,
            gates=gates,
            note=('NEXUS-135 autonomous objective grounding 3 implementations x '
                  '4 arms; no training; no external LLM; no old version rollback; '
                  'correct objectives evaluator-only in A/B/C; HRL Frontier real; '
                  'promotion NONE.'))
        emit('EVALUATED', gates=gates, cells=len(cells))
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
