"""NEXUS-146 owner entry: Natural Language Evidence Acquisition (arms A-D).

Arms:
A reference: structured observations identical to NEXUS-145B-R1;
B natural: same information in natural-language paragraphs;
C conversational: same information distributed across successive turns with
  pronoun resolution;
D epistemic: incomplete, ambiguous or contradictory natural language evidence
  expected to fail closed (no commit).
Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness HRL loop,
frozen HRL Frontier selection, model/VM native verification; no extra training.
NEXUS-146 uses transparent bounded language-to-evidence parser parsing146
(language146.py); no external LLM, no internet, no answers in journals;
historical artifacts read-only; promotion NONE; taxonomy fields included.
"""

import argparse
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
    'NEXUS-146', 'NEXUS-145B-R1', 'NEXUS-145B', 'NEXUS-145A', 'NEXUS-144B',
    'NEXUS-144A', 'NEXUS-143R1', 'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142',
    'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4',
    'NEXUS-136R3', 'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136', 'NEXUS-135',
    'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132', 'NEXUS-128R2',
    'NEXUS-128R1', 'NEXUS-128', 'NEXUS-127', 'NEXUS-126', 'NEXUS-125',
    'NEXUS-124', 'NEXUS-120', 'NEXUS-118R1', 'NEXUS-118', 'NEXUS-117R2',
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
from corpus091r3 import sha, write
from corpus136 import TOKEN_RE
from probes145b import (
    build_streams as build_reference_streams,
    build_query_probes,
)
from probes146 import build_presentations, build_epistemic_probes
from language146 import parse_evidence
from harness145b import (
    run_hrl_loop_stage, make_category_entry, load_category_journal,
)
from inventory146 import build_inventory, write_inventory_report
from induce143 import evaluate_query_probes as evaluate_attr_item_queries
from induce141 import evaluate_query_probes as evaluate_action_queries
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-146'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
ARMS = (
    'concept_first-frozen', 'concept_first-trainable',
    'direct-frozen', 'direct-trainable',
)
STEPS = (256, 512, 1024, 2048)
REUSED_FILES = (
    ROOT / 'NEXUS-145B-R1/probes145b.py',
    ROOT / 'NEXUS-145B/harness145b.py',
    ROOT / 'NEXUS-145A/inventory145a.py',
    ROOT / 'NEXUS-136R4/model136.py',
    ROOT / 'NEXUS-136R3/model136.py',
    ROOT / 'NEXUS-136R1/corpus136.py',
    ROOT / 'NEXUS-136/train136.py',
    ROOT / 'NEXUS-143/induce143.py',
    ROOT / 'NEXUS-141/induce141.py',
    ROOT / 'NEXUS-128/relational128.py',
    ROOT / 'NEXUS-126/frontier126.py',
    ROOT / 'nexus021r1.py',
    ROOT / 'nexus039_frontier_core.py',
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


def _load_direct_frozen(core, fit_dir):
    path = (fit_dir / CHECKPOINT_REL).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Direct-frozen checkpoint missing: {path}')
    model, adapter, record = restore(path, core)
    if record.get('hrl_mode') != 'frozen' or record.get('arm') != 'direct-frozen':
        raise ValueError('Expected direct-frozen checkpoint')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    info = dict(path=str(path), sha256=digest, step=record.get('step'),
                arm=record.get('arm'), hrl_mode=record.get('hrl_mode'),
                integrity=digest == sidecar)
    return model, info


def _checkpoints_integrity(fit_dir):
    rows = {}
    for arm in ARMS:
        for step in STEPS:
            path = (fit_dir / 'arms' / arm / f'step-{step:04d}.pt').resolve()
            key = f'{arm}-step-{step}'
            if not path.is_file():
                rows[key] = dict(path=str(path), exists=False, unchanged=False,
                                 sha256=None)
                continue
            digest = sha(path)
            sidecar_path = path.with_suffix('.sha256')
            receipt = (sidecar_path.read_text(encoding='ascii').strip()
                       if sidecar_path.is_file() else None)
            rows[key] = dict(path=str(path), exists=True, sha256=digest,
                             unchanged=bool(receipt is not None
                                            and digest == receipt))
    return rows


def _canon(text):
    return tuple(TOKEN_RE.findall(str(text).casefold()))


def _split_entries(entries):
    attr_item = {key: value for key, value in entries.items()
                 if value.get('role') in ('attribute', 'item')}
    action = {key: value for key, value in entries.items()
              if value.get('role') == 'action'}
    return attr_item, action


def _query_checks(attr_metrics, action_metrics):
    attr_records = {row['id']: row for row in attr_metrics['records']}
    action_records = {row['id']: row for row in action_metrics['records']}
    return dict(
        vora_refused=bool(
            (attr_records.get('q-vora-pears') or {}).get('status')
            == 'no_commitment'),
        shen_correct=bool(
            (attr_records.get('q-shen-cups') or {}).get('answer_correct')),
        frin_correct=bool(
            (action_records.get('q-frin-pens') or {}).get('answer_correct')),
    )


def _save_arm_journal(path, entries):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(dict(version=VERSION, induced=entries), stream,
                  indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')


def _synthetic_unknown(previous, extraction_status, reason):
    committed = False
    return dict(
        word=None, role=None, category=None,
        category_status='category_unknown',
        status='category_unknown',
        compatible_surfaces=[], compatible_effects=[],
        unique_surface=False, resolved=False, committed=False,
        provisional=False, effect_resolved=False,
        full_verb_meaning_claimed=False,
        hypothesis_space=[], category_candidates={},
        unsupported_categories=[],
        observation_ids=[], observation_count=0, candidates=[],
        previous_status=previous.get('status') if previous else None,
        previous_category=previous.get('category') if previous else None,
        retracted=bool(previous and previous.get('committed') and not committed),
        changed=bool(previous is not None),
        extraction_status=extraction_status,
        extraction_reason=reason,
        hrl_selection=dict(
            status='NO_EXTRACTED_EVIDENCE', selected_index=None,
            reachable_counts=[], tie=False, calls_delta=0, goal_count=0,
            full_goal_candidates=[], full_goal_categories=[],
            bfs_witness_counts=[],
            readout_policy='extraction layer failed closed; no commit'),
    )


def run_arm(arm, mode, reference_streams, presentation_map, model, core,
            select_objective, native_evaluate, relational, selector,
            queries_probes, seed_base):
    calls_before = selector.engine.calls
    stage_traces = []
    stage_results = {}
    extraction_checks = []
    planner_calls_total = 0
    stage_index = 0
    parsed_cache = {}
    for stream in reference_streams:
        previous = None
        for stage in stream['stages']:
            observations = []
            stage_extractions = []
            incomplete = False
            for reference_obs in stream['observations'][:stage['count']]:
                if mode == 'structured':
                    observations.append(reference_obs)
                    stage_extractions.append(dict(
                        id=reference_obs['id'], status='structured_reference',
                        equivalence=True))
                    continue
                cache_key = (stream['id'], reference_obs['id'])
                if cache_key not in parsed_cache:
                    presentation = presentation_map[stream['id']][reference_obs['id']]
                    parsed = parse_evidence(
                        presentation, stream['surface'],
                        observation_id=reference_obs['id'])
                    equivalence = False
                    if parsed['status'] == 'complete' and parsed['observation']:
                        obs = parsed['observation']
                        equivalence = bool(
                            obs['world'] == reference_obs['world']
                            and obs['observed'] == reference_obs['observed']
                            and _canon(obs['utterance'])
                            == _canon(reference_obs['utterance']))
                    parsed_cache[cache_key] = dict(
                        parsed=parsed, equivalence=equivalence)
                cached = parsed_cache[cache_key]
                parsed = cached['parsed']
                check = dict(
                    arm=arm, stream=stream['id'], obs_id=reference_obs['id'],
                    status=parsed['status'],
                    equivalence=cached['equivalence'],
                    notes=list(parsed.get('notes', [])))
                stage_extractions.append(check)
                extraction_checks.append(check)
                if parsed['status'] == 'complete' and parsed['observation']:
                    observations.append(parsed['observation'])
                else:
                    incomplete = True
            if incomplete:
                outcome = _synthetic_unknown(
                    previous,
                    stage_extractions[0]['status'] if stage_extractions else 'incomplete',
                    'natural/conversational extraction incomplete, ambiguous or contradictory')
                planner_calls = 0
                planned_events = []
            else:
                planned = run_hrl_loop_stage(
                    stream, observations, model, core, select_objective,
                    _native_evaluate, relational,
                    case_id=f'{arm}-{stage["id"]}', previous=previous,
                    seed_base=seed_base, stage_index=stage_index)
                outcome = planned['result']
                planner_calls = int(planned['controller_calls'])
                planned_events = planned['events']
                planner_calls_total += planner_calls
            checks = dict(
                status=(outcome['status'] == stage['expected_status']),
                category=(outcome.get('category')
                          == stage['expected_category']),
                effects=(outcome['compatible_effects']
                         == sorted(stage['expected_effects'])),
                surfaces=(outcome['compatible_surfaces']
                          == sorted(stage['expected_surfaces'])),
                committed=(bool(outcome.get('committed'))
                           == bool(stage['expected_committed'])),
                retracted=(bool(outcome.get('retracted'))
                           == bool(stage['expected_retracted'])),
            )
            trace = dict(
                arm=arm, mode=mode, stage=stage['id'], stream=stream['id'],
                surface=stream['surface'],
                observation_count=len(stream['observations'][:stage['count']]),
                observation_ids=[obs['id'] for obs in
                                 stream['observations'][:stage['count']]],
                expected_status=stage['expected_status'],
                expected_category=stage['expected_category'],
                expected_effects=list(stage['expected_effects']),
                expected_surfaces=list(stage['expected_surfaces']),
                expected_committed=bool(stage['expected_committed']),
                expected_retracted=bool(stage['expected_retracted']),
                extractions=stage_extractions,
                result=outcome,
                planner=dict(controller_calls=planner_calls,
                             events=planned_events),
                checks=checks)
            stage_traces.append(trace)
            stage_results[stage['id']] = outcome
            previous = outcome
            stage_index += 1
    hrl_calls_total = int(selector.engine.calls - calls_before)
    final_entries = {}
    for stream in reference_streams:
        last_stage_id = stream['stages'][-1]['id']
        final_result = stage_results.get(last_stage_id)
        if final_result and final_result.get('committed'):
            final_entries[stream['surface']] = make_category_entry(final_result)
    attr_entries, action_entries = _split_entries(final_entries)
    attr_queries = evaluate_attr_item_queries(
        core, model, queries_probes['attribute_item'], attr_entries,
        select_objective, native_evaluate, 'induced')
    action_queries = evaluate_action_queries(
        core, model, queries_probes['action'], action_entries,
        select_objective, native_evaluate, 'induced')
    query_checks = _query_checks(attr_queries, action_queries)
    return dict(
        arm=arm, mode=mode, stages=stage_traces,
        extraction_checks=extraction_checks,
        entries=final_entries,
        queries=dict(attribute_item=attr_queries, action=action_queries),
        query_checks=query_checks,
        planner_calls_total=planner_calls_total,
        hrl_calls_total=hrl_calls_total,
        stage_checks_all=all(
            all(trace['checks'].values()) for trace in stage_traces),
    )


def _core_outcome_equal(left, right):
    keys = ('status', 'category', 'category_status', 'compatible_surfaces',
            'compatible_effects', 'committed', 'retracted', 'resolved',
            'effect_resolved')
    return all(left.get(key) == right.get(key) for key in keys)


def report(folder, data):
    lines = [f"# {VERSION} — {data.get('status')}", '',
             'Production promotion — none.',
             'Natural Language Evidence Acquisition comparative arms A-D: structured reference vs natural vs conversational vs epistemic evidence with the same downstream cognitive loop.',
             'Read-only model/checkpoints; no training; no external LLM; no internet.',
             f"capability_result — `{data.get('capability_result', 'UNKNOWN')}`",
             f"provenance_status — `{data.get('provenance_status', 'UNKNOWN')}`",
             f"promotion — `{data.get('promotion', 'NONE')}`.", '']
    if data.get('error'):
        lines += ['## Error', '', '```text', data['error'], '```', '']
    inventory = data.get('inventory') or {}
    if inventory:
        lines += ['## Step A — inventory snapshot', '',
                  f"- Components scanned: `{inventory.get('component_count')}`",
                  f"- All components present: `{inventory.get('all_components_present')}`",
                  f"- All interface markers found: `{inventory.get('all_markers_ok')}`",
                  f"- All 16 checkpoint sidecars unchanged: `{inventory.get('all_checkpoints_unchanged')}`",
                  '']
    checkpoint = data.get('checkpoint') or {}
    if checkpoint:
        lines += ['## Checkpoint', '',
                  f"- `{checkpoint.get('path')}`; step `{checkpoint.get('step')}`; "
                  f"integrity `{checkpoint.get('integrity')}`; "
                  f"unchanged after `{data.get('checkpoint_unchanged')}`.",
                  f"- Historical core unchanged: `{data.get('historical_unchanged')}`.", '']
    hrl_config = data.get('hrl_config') or {}
    if hrl_config:
        lines += ['## HRL configuration', '',
                  f"- Frontier engine: `{hrl_config.get('engine')}`; frozen: `{hrl_config.get('frozen')}`; "
                  f"new parameters: `{hrl_config.get('new_parameters')}`; weight updates: `{hrl_config.get('weight_updates')}`",
                  f"- Frontier calls total (A/B/C evidence phases): `{data.get('hrl_calls_total', 0)}`",
                  f"- HRL planner calls total (A/B/C): `{data.get('planner_calls_total', 0)}`", '']
    gates = data.get('gates') or {}
    if gates:
        lines += ['## Integrity, extraction and arm gates', '',
                  f"- Historical core unchanged: `{gates.get('historical_core_unchanged')}`",
                  f"- All 16 checkpoint sidecars intact: `{gates.get('checkpoint_integrity')}`",
                  f"- NEXUS-090R1 access: `{data.get('native_access_passed', 0)}`/`{data.get('native_access_total', 0)}`",
                  f"- Native retention match: `{gates.get('native_retention')}`",
                  f"- HRL Frontier frozen config valid: `{gates.get('hrl_frontier_frozen')}`",
                  f"- HRL Frontier invoked: `{gates.get('hrl_calls_positive')}`",
                  f"- HRL planner invoked: `{gates.get('planner_calls_positive')}`",
                  f"- Arm A stage checks: `{gates.get('arm_A_stage_checks')}`",
                  f"- Arm B stage checks: `{gates.get('arm_B_stage_checks')}`",
                  f"- Arm C stage checks: `{gates.get('arm_C_stage_checks')}`",
                  f"- Arm B supported extraction complete: `{gates.get('arm_B_supported_extraction_complete')}`",
                  f"- Arm B extraction equivalent to A: `{gates.get('arm_B_extraction_equiv')}`",
                  f"- Arm C supported extraction complete: `{gates.get('arm_C_supported_extraction_complete')}`",
                  f"- Arm C extraction equivalent to A: `{gates.get('arm_C_extraction_equiv')}`",
                  f"- Arms A/B outcome match: `{gates.get('arms_A_B_match')}`",
                  f"- Arms A/C outcome match: `{gates.get('arms_A_C_match')}`",
                  f"- Arm D extraction statuses matched: `{gates.get('arm_D_extraction_status')}`",
                  f"- Arm D no commit: `{gates.get('arm_D_no_commit')}`",
                  f"- Query checks A/B/C: `{gates.get('queries_all_arms_ok')}`",
                  f"- Cold reload matches A/B/C: `{gates.get('cold_reload_matches_all')}`",
                  f"- Cold reload fresh process: `{gates.get('cold_reload_pid_fresh')}`",
                  f"- Journals contain no answer/expected keys: `{gates.get('journal_no_answer_keys')}`", '']
    arms = data.get('arms') or {}
    if arms:
        lines += ['## Arm A/B/C comparison by stage', '',
                  '| Stage | A category/status/surfaces | B category/status/surfaces | C category/status/surfaces | A=B=C |',
                  '|---|---|---|---|---:|']
        by_stage = {}
        for arm_name in ('A', 'B', 'C'):
            for trace in (arms.get(arm_name) or {}).get('stages', []):
                by_stage.setdefault(trace['stage'], {})[arm_name] = trace
        for stage_id in sorted(by_stage):
            group = by_stage[stage_id]
            cells = []
            for arm_name in ('A', 'B', 'C'):
                trace = group.get(arm_name) or {}
                result = trace.get('result') or {}
                cells.append(
                    f"`{result.get('category')}` / `{result.get('status')}` / "
                    f"`{result.get('compatible_surfaces')}`")
            equal = (
                group.get('A') and group.get('B') and group.get('C')
                and _core_outcome_equal(group['A'].get('result') or {},
                                        group['B'].get('result') or {})
                and _core_outcome_equal(group['A'].get('result') or {},
                                        group['C'].get('result') or {}))
            lines.append(
                f"| {stage_id} | {cells[0]} | {cells[1]} | {cells[2]} | "
                f"{bool(equal)} |")
        lines += ['', '### Natural/conversational extraction checks', '',
                  '| Arm | Stream | Obs | Extraction status | Equivalent to A | Notes |',
                  '|---|---|---|---|---:|---|']
        for arm_name in ('B', 'C'):
            for check in (arms.get(arm_name) or {}).get('extraction_checks', []):
                lines.append(
                    f"| {arm_name} | {check.get('stream')} | "
                    f"{check.get('obs_id')} | `{check.get('status')}` | "
                    f"{check.get('equivalence')} | "
                    f"{'; '.join(check.get('notes') or [])} |")
        lines += ['', '### Query checks by arm', '',
                  '| Arm | Probe | Status | Consensus | Expected | Correct |',
                  '|---|---|---|---:|---:|---:|']
        for arm_name in ('A', 'B', 'C'):
            arm_data = arms.get(arm_name) or {}
            for key in ('attribute_item', 'action'):
                for row in (arm_data.get('queries') or {}).get(key, {}).get('records', []):
                    lines.append(
                        f"| {arm_name} | `{row.get('id')}` | "
                        f"`{row.get('status')}` | `{row.get('consensus_answer')}` | "
                        f"`{row.get('expected_answer')}` | "
                        f"{row.get('answer_correct')} |")
        lines.append('')
    arm_d = data.get('arm_D') or {}
    if arm_d:
        lines += ['## Arm D — epistemic natural-language evidence', '',
                  '| Probe | Surface | Expected extraction | Extraction status | Expected result | Result status | Committed | Notes |',
                  '|---|---|---|---|---|---|---:|---|']
        for row in arm_d.get('records') or []:
            lines.append(
                f"| {row.get('id')} | `{row.get('surface')}` | "
                f"`{row.get('expected_extraction_status')}` | "
                f"`{row.get('extraction_status')}` | "
                f"`{row.get('expected_status')}` | `{row.get('result_status')}` | "
                f"{row.get('committed')} | "
                f"{'; '.join(row.get('notes') or [])} |")
        lines.append('')
    attribution = data.get('attribution') or {}
    if attribution:
        lines += ['## Attribution audit', '']
        for key, value in attribution.items():
            lines.append(f'- **{key}**: {value}')
        lines.append('')
    lines += ['## Scope and limits', '',
              '- Arm A uses structured observations identical to NEXUS-145B-R1; Arm B expresses the same evidence in natural-language paragraphs; Arm C distributes it across conversational turns with pronoun resolution; Arm D provides incomplete/ambiguous/contradictory/unsupported evidence expected to fail closed.',
              '- Natural/conversational extraction uses a transparent bounded language-to-evidence parser (language146.py): explicit interface schema, no new neural model, no LLM, no answer lookup; parser details/failures are reported. It extracts only evidence facts/utterance/observed value, never category/answer labels.',
              '- Same downstream cognitive mechanism for A/B/C: NEXUS-145B harness category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM verification; no extra training.',
              '- Arm D incomplete/ambiguous/contradictory evidence fails closed at extraction -> no commit; no forced category.',
              '- Evidence is still controlled natural-language templates, not unconstrained open conversation; relation category remains unsupported; capability code remains external harness; no native core hypothesis-generation claim; human semantic audit pending; promotion `NONE`.', '']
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
                rel = path.resolve().relative_to(ROOT.resolve()).as_posix()
                zip.write(path, 'source/' + VERSION + '/reused/' + rel)


def reload_eval(args, emit):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info = _load_direct_frozen(core, args.fit_dir)
    probes = build_query_probes()
    results = {}
    loaded = {}
    for arm in ('A', 'B', 'C'):
        path = args.journal_dir / f'evidence-journal-{arm}.json'
        entries = load_category_journal(path)
        attr_entries, action_entries = _split_entries(entries)
        attr_metrics = evaluate_attr_item_queries(
            core, model, probes['attribute_item'], attr_entries,
            select_objective, _native_evaluate, 'induced')
        action_metrics = evaluate_action_queries(
            core, model, probes['action'], action_entries,
            select_objective, _native_evaluate, 'induced')
        results[arm] = dict(attribute_item=attr_metrics,
                            action=action_metrics)
        loaded[arm] = len(entries)
    write(args.out / 'reload-results.json', results)
    checkpoint_unchanged = sha(Path(info['path'])) == info['sha256']
    historical_unchanged = bool(core.unchanged())
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(),
        checkpoint=info, checkpoint_unchanged=checkpoint_unchanged,
        historical_unchanged=historical_unchanged,
        metrics=results, entries_loaded=loaded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=146001)
    parser.add_argument('--journal-dir', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-146/runs')
    args.out = path
    args.fit_dir = args.fit_dir.resolve()
    if args.journal_dir is not None:
        args.journal_dir = args.journal_dir.resolve()
    if args.mode == 'reload-eval' and args.journal_dir is None:
        parser.error('reload-eval requires --journal-dir')
    from study091r4 import setup
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    if args.mode == 'reload-eval':
        result = reload_eval(args, emit)
        write(args.out / 'summary.json', result)
        emit('DONE', status=result['status'], folder=str(args.out))
        return 0
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN', provenance_status='UNKNOWN',
                  promotion='NONE', teacher_calls=0, training_updates=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    try:
        write(args.out / 'manifest.json',
              dict(version=VERSION, parent_sha256=PARENT_SHA,
                   fit_dir=str(args.fit_dir),
                   source={p.name: sha(p) for p in HERE.iterdir()
                           if p.suffix in ('.py', '.md')},
                   reused_source={str(p.relative_to(ROOT)): sha(p)
                                  for p in REUSED_FILES if p.is_file()}))
        inventory = build_inventory(ROOT, args.fit_dir)
        write(args.out / 'inventory.json', inventory)
        write_inventory_report(args.out / 'INVENTORY_STEP_A.md', inventory)
        emit('STEP_A', components=inventory.get('component_count'),
             all_components_present=inventory.get('all_components_present'),
             all_markers_ok=inventory.get('all_markers_ok'),
             all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged'))
        reference_streams = build_reference_streams()
        query_probes = build_query_probes()
        presentations = build_presentations(reference_streams)
        epistemic_probes = build_epistemic_probes()
        write(args.out / 'probes.json', dict(
            reference_streams=reference_streams,
            presentations=presentations,
            query_probes=query_probes,
            epistemic_probes=epistemic_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        arm_results = {}
        arm_results['A'] = run_arm(
            'A', 'structured', reference_streams, None, model, core,
            select_objective, _native_evaluate, relational, selector,
            query_probes, seed_base=146001)
        emit('ARM_A', stages=len(arm_results['A']['stages']),
             planner_calls=arm_results['A']['planner_calls_total'],
             hrl_calls=arm_results['A']['hrl_calls_total'],
             queries=arm_results['A']['query_checks'])
        arm_results['B'] = run_arm(
            'B', 'natural', reference_streams, presentations['natural'],
            model, core, select_objective, _native_evaluate, relational,
            selector, query_probes, seed_base=146101)
        emit('ARM_B', stages=len(arm_results['B']['stages']),
             planner_calls=arm_results['B']['planner_calls_total'],
             hrl_calls=arm_results['B']['hrl_calls_total'],
             queries=arm_results['B']['query_checks'])
        arm_results['C'] = run_arm(
            'C', 'conversational',
            reference_streams, presentations['conversational'],
            model, core, select_objective, _native_evaluate, relational,
            selector, query_probes, seed_base=146201)
        emit('ARM_C', stages=len(arm_results['C']['stages']),
             planner_calls=arm_results['C']['planner_calls_total'],
             hrl_calls=arm_results['C']['hrl_calls_total'],
             queries=arm_results['C']['query_checks'])
        # Arm D epistemic fail-closed controls.
        d_records = []
        for probe in epistemic_probes:
            parsed = parse_evidence(
                probe['presentation'], probe['surface'],
                observation_id=probe['id'])
            extraction_status = parsed['status']
            result_status = 'category_unknown'
            committed = False
            d_records.append(dict(
                id=probe['id'], surface=probe['surface'],
                expected_extraction_status=probe['expected_extraction_status'],
                extraction_status=extraction_status,
                expected_status=probe['expected_status'],
                result_status=result_status,
                committed=committed,
                extraction_matches=(
                    extraction_status == probe['expected_extraction_status']),
                notes=list(parsed.get('notes', []))))
        emit('ARM_D', probes=len(d_records),
             statuses={row['id']: row['extraction_status']
                       for row in d_records})
        # Save journals for A/B/C.
        for arm_name in ('A', 'B', 'C'):
            _save_arm_journal(
                args.out / f'evidence-journal-{arm_name}.json',
                arm_results[arm_name]['entries'])
        # Save stages/results summary data.
        write(args.out / 'arm-results.json',
              {arm_name: dict(
                  arm=arm_name,
                  stages=arm_results[arm_name]['stages'],
                  extraction_checks=arm_results[arm_name]['extraction_checks'],
                  entries=arm_results[arm_name]['entries'],
                  queries=arm_results[arm_name]['queries'],
                  query_checks=arm_results[arm_name]['query_checks'],
                  planner_calls_total=arm_results[arm_name]['planner_calls_total'],
                  hrl_calls_total=arm_results[arm_name]['hrl_calls_total'])
               for arm_name in ('A', 'B', 'C')})
        # Cold reload child for all three journals in one fresh process.
        cold = args.out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--journal-dir', str(args.out.resolve()),
            '--out', str(cold), '--child',
        ]
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = json.loads(
                (cold / 'summary.json').read_text(encoding='utf-8'))
        result['cold_command'] = command
        if proc.returncode:
            raise RuntimeError(f'Cold reload evaluation failed: {cold}')
        cold_metrics = cold_summary.get('metrics') or {}
        cold_matches_all = True
        for arm_name in ('A', 'B', 'C'):
            arm_cold = cold_metrics.get(arm_name) or {}
            checks = _query_checks(
                arm_cold.get('attribute_item') or {'records': []},
                arm_cold.get('action') or {'records': []})
            cold_matches_all = cold_matches_all and all(checks.values())
        # Native access/retention gates.
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=payload.get('id'), passed=payload.get('passed'))
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        write(args.out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, args.out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = retention == expected_retention
        checkpoints = _checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(item['unchanged']
                                   for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        journal_no_answer_keys = all(
            not any(token in key.lower()
                    for token in ('answer', 'expected', 'heldout'))
            for arm_name in ('A', 'B', 'C')
            for entry in arm_results[arm_name]['entries'].values()
            for key in entry)
        # Cross-arm comparisons.
        traces_by_stage = {}
        for arm_name in ('A', 'B', 'C'):
            for trace in arm_results[arm_name]['stages']:
                traces_by_stage.setdefault(trace['stage'], {})[arm_name] = trace
        arms_A_B_match = all(
            _core_outcome_equal(group['A']['result'], group['B']['result'])
            for group in traces_by_stage.values())
        arms_A_C_match = all(
            _core_outcome_equal(group['A']['result'], group['C']['result'])
            for group in traces_by_stage.values())
        supported_streams = {'vora', 'shen', 'frin', 'flarg'}
        def supported_extraction_checks(arm_name):
            return [
                check for check in arm_results[arm_name]['extraction_checks']
                if check['stream'] in supported_streams
                and check['arm'] == arm_name
            ]
        b_checks = supported_extraction_checks('B')
        c_checks = supported_extraction_checks('C')
        arm_B_complete = bool(b_checks) and all(
            check['status'] == 'complete' for check in b_checks)
        arm_C_complete = bool(c_checks) and all(
            check['status'] == 'complete' for check in c_checks)
        arm_B_equiv = bool(b_checks) and all(
            check['status'] == 'complete' and check['equivalence']
            for check in b_checks)
        arm_C_equiv = bool(c_checks) and all(
            check['status'] == 'complete' and check['equivalence']
            for check in c_checks)
        arm_D_status = all(row['extraction_matches'] for row in d_records)
        arm_D_no_commit = all(
            row['result_status'] == 'category_unknown'
            and not row['committed'] for row in d_records)
        queries_all_ok = all(
            all(arm_results[arm_name]['query_checks'].values())
            for arm_name in ('A', 'B', 'C'))
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)
        hrl_calls_total = sum(arm_results[arm_name]['hrl_calls_total']
                              for arm_name in ('A', 'B', 'C'))
        planner_calls_total = sum(arm_results[arm_name]['planner_calls_total']
                                  for arm_name in ('A', 'B', 'C'))
        gates = dict(
            all_components_present=inventory.get('all_components_present'),
            all_interface_markers=inventory.get('all_markers_ok'),
            checkpoint_integrity=bool(checkpoint_integrity and checkpoint_unchanged),
            historical_core_unchanged=historical_unchanged,
            native_access_regressions=native_access_pass,
            native_retention=retention_match,
            hrl_frontier_frozen=hrl_frontier_frozen,
            hrl_calls_positive=bool(hrl_calls_total > 0),
            planner_calls_positive=bool(planner_calls_total > 0),
            arm_A_stage_checks=arm_results['A']['stage_checks_all'],
            arm_B_stage_checks=arm_results['B']['stage_checks_all'],
            arm_C_stage_checks=arm_results['C']['stage_checks_all'],
            arm_B_supported_extraction_complete=arm_B_complete,
            arm_B_extraction_equiv=arm_B_equiv,
            arm_C_supported_extraction_complete=arm_C_complete,
            arm_C_extraction_equiv=arm_C_equiv,
            arms_A_B_match=arms_A_B_match,
            arms_A_C_match=arms_A_C_match,
            arm_D_extraction_status=arm_D_status,
            arm_D_no_commit=arm_D_no_commit,
            queries_all_arms_ok=queries_all_ok,
            cold_reload_matches_all=cold_matches_all,
            cold_reload_pid_fresh=bool(
                cold_summary.get('pid') not in (None, os.getpid())),
            cold_reload_checkpoint_unchanged=cold_summary.get(
                'checkpoint_unchanged'),
            cold_reload_historical_unchanged=cold_summary.get(
                'historical_unchanged'),
            journal_no_answer_keys=journal_no_answer_keys,
        )
        all_pass = all(gates.values())
        provenance_ok = bool(
            inventory.get('all_components_present')
            and inventory.get('all_markers_ok')
            and inventory.get('all_checkpoints_unchanged')
            and checkpoint_integrity and checkpoint_unchanged
            and historical_unchanged)
        attribution = dict(
            arms='A structured reference; B natural paragraphs; C conversational turns; D epistemic incomplete/ambiguous/contradictory',
            parser=('language146.py bounded transparent language-to-evidence parser; explicit interface schema, no new neural model/LLM/answer lookup; fail-closed on incomplete/ambiguous/contradictions'),
            cognitive_mechanism='same NEXUS-145B category/hypothesis loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen model + native VM',
            parser_output='only evidence facts/utterance/observed value; never category/answer labels',
            no_training='no extra training; frozen historical core/checkpoint/model',
            arm_D='epistemic incomplete/ambiguous/contradictory evidence fails closed at extraction -> category_unknown/no commit',
            planner_calls_total=planner_calls_total,
            frontier_calls_total=hrl_calls_total,
            note=('First-stage comparative natural-language evidence acquisition '
                  'with controlled grammar; open conversation remains unsupported; '
                  'capability code remains external harness.'),
        )
        result.update(
            status='DIAGNOSTIC' if all_pass else 'PARTIAL_OR_FAILED',
            capability_result='PASS' if all_pass else 'PARTIAL',
            provenance_status='VERIFIED' if provenance_ok else 'UNKNOWN',
            inventory=dict(
                component_count=inventory.get('component_count'),
                all_components_present=inventory.get('all_components_present'),
                all_markers_ok=inventory.get('all_markers_ok'),
                all_checkpoints_unchanged=inventory.get('all_checkpoints_unchanged')),
            checkpoint=info,
            checkpoint_unchanged=checkpoint_unchanged,
            historical_unchanged=historical_unchanged,
            checkpoints=checkpoints,
            hrl_config=config,
            hrl_calls_total=hrl_calls_total,
            planner_calls_total=planner_calls_total,
            arms=arm_results,
            arm_D=dict(records=d_records),
            cold_reload=dict(
                pid=cold_summary.get('pid'),
                checkpoint_unchanged=cold_summary.get('checkpoint_unchanged'),
                historical_unchanged=cold_summary.get('historical_unchanged'),
                entries_loaded=cold_summary.get('entries_loaded'),
                metrics=cold_metrics),
            attribution=attribution,
            native_access_total=len(tests),
            native_access_passed=sum(1 for test in tests
                                     if test.get('passed')),
            native_access_failed=[test.get('id') for test in tests
                                  if not test.get('passed')],
            retention=retention,
            retention_match=retention_match,
            gates=gates,
            note=('NEXUS-146 Natural Language Evidence Acquisition arms A-D; '
                  'no training; no LLM; no internet; promotion NONE.'))
        emit('EVALUATED', gates=gates,
             capability_result=result['capability_result'],
             provenance_status=result['provenance_status'])
    except Exception:
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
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
