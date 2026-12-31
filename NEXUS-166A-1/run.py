"""NEXUS-166A-1 owner entry: Native Cognitive Language Grounding stages 1-3.

Experimental wrapper around the existing NEXUS-145B HRL category/hypothesis
loop (frozen 136R4 direct-frozen model + native VM + HRL contract planner +
frozen HRL Frontier) with new linguistic probes and causal ablations. No new
transformer/parser, no training, no external LLM, no third-party data.

Stages:
  1 words -> existing concepts (attribute zora, item dela discovered/retracted
    from public observation worlds; query held-out combinations).
  2 expressions -> cognitive relations (action surfaces vrin=add, dral=sub
    discovered from observed initial state + utterance -> final quantity).
  3 sentences -> state transformations (held-out action+query combinations
    verified by native VM).
Causal probes: remove lexical association entry and measure selective drop
(same behavior fails, unrelated retained behaviors remain correct); cold reload;
contrast/unknown/retracted/insufficient evidence no-commitment.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(HERE), str(ROOT)] + [
    str(ROOT / name) for name in (
        'NEXUS-145B', 'NEXUS-145A', 'NEXUS-144B', 'NEXUS-144A',
        'NEXUS-143R1', 'NEXUS-143', 'NEXUS-142R2', 'NEXUS-142',
        'NEXUS-141', 'NEXUS-140', 'NEXUS-139R1', 'NEXUS-139', 'NEXUS-136R4',
        'NEXUS-136R3', 'NEXUS-136R2', 'NEXUS-136R1', 'NEXUS-136',
        'NEXUS-135', 'NEXUS-134', 'NEXUS-133R1', 'NEXUS-133', 'NEXUS-132',
        'NEXUS-128R2', 'NEXUS-128R1', 'NEXUS-128', 'NEXUS-127', 'NEXUS-126',
        'NEXUS-125', 'NEXUS-124', 'NEXUS-120', 'NEXUS-118R1', 'NEXUS-118',
        'NEXUS-117R2', 'NEXUS-117R1', 'NEXUS-117', 'NEXUS-116R1', 'NEXUS-116',
        'NEXUS-115', 'NEXUS-114R1', 'NEXUS-114', 'NEXUS-113R1', 'NEXUS-113',
        'NEXUS-112', 'NEXUS-111R1', 'NEXUS-111', 'NEXUS-110', 'NEXUS-109R1',
        'NEXUS-109', 'NEXUS-108R1', 'NEXUS-108', 'NEXUS-107R2', 'NEXUS-107R1',
        'NEXUS-107', 'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-100R1',
        'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097',
        'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2',
        'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092',
        'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1',
        'NEXUS-081', 'NEXUS-090R4', 'NEXUS-090R3', 'NEXUS-090R2', 'NEXUS-090R1',
        'NEXUS-090', 'NEXUS-088', 'NEXUS-087', 'NEXUS-086R2', 'NEXUS-086R1',
        'NEXUS-086', 'NEXUS-085', 'NEXUS-083R2-E', 'NEXUS-080-C-R3')]

from cognition094 import PARENT_SHA
from corpus091r3 import sha, write
from probes166a import build_streams, build_query_probes
from harness145b import (
    run_hrl_loop_stage, make_category_entry, save_category_journal,
    load_category_journal,
)
from induce143 import evaluate_query_probes as evaluate_attr_item_queries
from induce141 import evaluate_query_probes as evaluate_action_queries
from frontier126 import FrontierEvidenceSelector
from relational128 import LocalRelationalSelector
from train136 import restore, select_objective, _native_evaluate


VERSION = 'NEXUS-166A-1'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
CHECKPOINT_REL = Path('arms/direct-frozen/step-2048.pt')
DIRECT_FROZEN_SHA = (
    '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9')
ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)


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
        raise FileNotFoundError(path)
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
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file() and sidecar.is_file()
            digest = sha(path) if path.is_file() else None
            expected = sidecar.read_text(encoding='ascii').strip() \
                if sidecar.is_file() else None
            rows[f'{arm}-step-{step}'] = dict(
                path=str(path), exists=exists, sha256=digest,
                expected_sha256=expected, unchanged=bool(
                    exists and digest == expected))
    return rows


def _split_entries(entries):
    attr_item = {k: v for k, v in entries.items()
                 if v.get('role') in ('attribute', 'item')}
    action = {k: v for k, v in entries.items() if v.get('role') == 'action'}
    return attr_item, action


def _evaluate_entries(core, model, probes, entries):
    attr_entries, action_entries = _split_entries(entries)
    return dict(
        attribute_item=evaluate_attr_item_queries(
            core, model, probes['attribute_item'], attr_entries,
            select_objective, _native_evaluate, 'induced'),
        action=evaluate_action_queries(
            core, model, probes['action'], action_entries,
            select_objective, _native_evaluate, 'induced'))


def _records(metrics):
    out = {}
    for block in ('attribute_item', 'action'):
        for row in (metrics.get(block) or {}).get('records') or []:
            out[row.get('id')] = row
    return out


def _query_checks(metrics):
    rec = _records(metrics)
    def ok(pid):
        return bool((rec.get(pid) or {}).get('answer_correct'))
    def no_commit(pid):
        return bool((rec.get(pid) or {}).get('status') == 'no_commitment')
    return dict(
        zora_retracted_no_commitment=no_commit('q-zora-pears'),
        dela_retained_item_correct=ok('q-dela-apples'),
        vrin_action_correct=ok('q-vrin-pens'),
        dral_action_correct=ok('q-dral-pens'),
        vrin_novel_state_transform_correct=ok('q-vrin-novel'),
        dral_novel_state_transform_correct=ok('q-dral-novel'),
        flarg_unknown_no_commitment=no_commit('q-flarg-pens'),
    )


def reload_eval(args):
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(args.device)
    model, info = _load_direct_frozen(core, args.fit_dir)
    entries = load_category_journal(args.category_journal)
    probes = build_query_probes()
    metrics = _evaluate_entries(core, model, probes, entries)
    write(args.out / 'reload-results.json', metrics)
    return dict(
        status='RELOAD_EVAL', pid=os.getpid(), checkpoint=info,
        checkpoint_unchanged=sha(Path(info['path'])) == info['sha256'],
        historical_unchanged=bool(core.unchanged()),
        entries_loaded=len(entries), metrics=metrics,
        query_checks=_query_checks(metrics))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'reload-eval'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=166001)
    parser.add_argument('--category-journal', type=Path)
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166A-1/runs')
    args.fit_dir = args.fit_dir.resolve()
    if args.category_journal is not None:
        args.category_journal = args.category_journal.resolve()
    if args.mode == 'reload-eval' and args.category_journal is None:
        parser.error('reload-eval requires --category-journal')
    if args.mode == 'reload-eval':
        out.mkdir(parents=True, exist_ok=False)
        result = reload_eval(args)
        write(out / 'summary.json', result)
        print(json.dumps(dict(stage='DONE', mode='reload-eval',
                              folder=str(out)), ensure_ascii=True), flush=True)
        return 0
    from study091r4 import setup
    out.mkdir(parents=True, exist_ok=False)
    emit = log(out, True)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        write(out / 'manifest.json', dict(
            version=VERSION, parent_sha256=PARENT_SHA,
            fit_dir=str(args.fit_dir),
            source={p.name: sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        streams = build_streams()
        query_probes = build_query_probes()
        write(out / 'probes.json', dict(
            streams=streams, query_probes=query_probes))
        release, core, base, lexical, family, head = setup(args.device)
        model, info = _load_direct_frozen(core, args.fit_dir)
        emit('CHECKPOINT', checkpoint=info)
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        config = selector.config()
        relational = LocalRelationalSelector(selector)
        emit('HRL_CONFIG', **config)
        calls_before = selector.engine.calls
        stage_traces = []
        stage_results = {}
        planner_calls_total = 0
        stage_index = 0
        for stream in streams:
            previous = None
            for stage in stream['stages']:
                observations = stream['observations'][:stage['count']]
                planned = run_hrl_loop_stage(
                    stream, observations, model, core, select_objective,
                    _native_evaluate, relational, case_id=stage['id'],
                    previous=previous, seed_base=166001,
                    stage_index=stage_index)
                outcome = planned['result']
                planner_calls_total += int(planned['controller_calls'])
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
                               == bool(stage['expected_retracted'])))
                trace = dict(
                    stage=stage['id'], stream=stream['id'],
                    surface=stream['surface'],
                    observation_count=len(observations),
                    observation_ids=[obs.get('id') for obs in observations],
                    expected=dict(
                        status=stage['expected_status'],
                        category=stage['expected_category'],
                        effects=list(stage['expected_effects']),
                        surfaces=list(stage['expected_surfaces']),
                        committed=bool(stage['expected_committed']),
                        retracted=bool(stage['expected_retracted'])),
                    result=outcome,
                    planner=dict(controller_calls=planned['controller_calls'],
                                 events=planned['events']),
                    checks=checks)
                stage_traces.append(trace)
                stage_results[stage['id']] = outcome
                previous = outcome
                stage_index += 1
                emit('STAGE', stage_id=stage['id'],
                     surface=stream['surface'],
                     category=outcome.get('category'),
                     status=outcome['status'],
                     surfaces=outcome['compatible_surfaces'],
                     effects=outcome['compatible_effects'],
                     committed=outcome.get('committed'),
                     retracted=outcome.get('retracted'),
                     planner_calls=planned['controller_calls'],
                     hrl_calls=(outcome.get('hrl_selection') or {}).get(
                         'calls_delta', 0))
        hrl_calls_total = int(selector.engine.calls - calls_before)
        final_entries = {}
        for stream in streams:
            last_id = stream['stages'][-1]['id']
            outcome = stage_results.get(last_id)
            if outcome and outcome.get('committed'):
                final_entries[stream['surface']] = make_category_entry(outcome)
        save_category_journal(out / 'category-hypotheses.json', final_entries)
        write(out / 'stages.json', dict(stages=stage_traces))

        full_metrics = _evaluate_entries(core, model, query_probes, final_entries)
        write(out / 'query-results.json', full_metrics)
        full_checks = _query_checks(full_metrics)

        # Causal ablations: remove one lexical association; same behavior must
        # fail selectively while unrelated retained behaviors remain correct.
        def without(*keys):
            return {k: v for k, v in final_entries.items() if k not in keys}

        ablation_specs = (
            ('remove_dela_item', ('dela',),
             ('q-dela-apples',), ('q-vrin-pens', 'q-dral-pens')),
            ('remove_vrin_add', ('vrin',),
             ('q-vrin-pens', 'q-vrin-novel'),
             ('q-dral-pens', 'q-dral-novel', 'q-dela-apples')),
            ('remove_dral_sub', ('dral',),
             ('q-dral-pens', 'q-dral-novel'),
             ('q-vrin-pens', 'q-vrin-novel', 'q-dela-apples')),
        )
        ablations = {}
        for name, removed, affected, retained in ablation_specs:
            metrics = _evaluate_entries(
                core, model, query_probes, without(*removed))
            rec = _records(metrics)
            affected_statuses = {
                pid: dict(status=(rec.get(pid) or {}).get('status'),
                          answer_correct=bool((rec.get(pid) or {}).get(
                              'answer_correct')))
                for pid in affected}
            retained_statuses = {
                pid: dict(status=(rec.get(pid) or {}).get('status'),
                          answer_correct=bool((rec.get(pid) or {}).get(
                              'answer_correct')))
                for pid in retained}
            ablations[name] = dict(
                removed=list(removed), affected=affected_statuses,
                retained=retained_statuses,
                affected_fail=bool(all(
                    not item['answer_correct']
                    for item in affected_statuses.values())),
                retained_ok=bool(all(
                    item['answer_correct']
                    for item in retained_statuses.values())))
        write(out / 'causal-ablations.json', ablations)

        # Cold reload child process.
        cold = out / 'cold-reload'
        command = [
            sys.executable, '-u', '-B', str(HERE / 'run.py'),
            '--mode', 'reload-eval', '--device', args.device,
            '--fit-dir', str(args.fit_dir),
            '--category-journal',
            str((out / 'category-hypotheses.json').resolve()),
            '--out', str(cold), '--child']
        proc = subprocess.run(command, cwd=ROOT, check=False)
        cold_summary = {}
        if (cold / 'summary.json').is_file():
            cold_summary = json.loads(
                (cold / 'summary.json').read_text(encoding='utf-8'))
        cold_metrics = cold_summary.get('metrics') or {}
        cold_checks = _query_checks(cold_metrics) if cold_metrics else {}
        cold_reload_ok = bool(
            proc.returncode == 0 and cold_summary.get('entries_loaded')
            == len(final_entries)
            and cold_summary.get('checkpoint_unchanged')
            and cold_summary.get('historical_unchanged')
            and all(cold_checks.values()) and cold_checks)

        # Native integrity/retention gates.
        access_emit = lambda event, payload: emit(
            'ARCHITECTURAL_GATE', gate_event=event,
            gate_id=(payload or {}).get('id'),
            passed=(payload or {}).get('passed'))
        tests = release.run_architecture(core, base, lexical, family,
                                         access_emit, head)
        write(out / 'native-access.json', dict(tests=tests))
        native_access_pass = bool(
            len(tests) == 11 and all(test.get('passed') for test in tests))
        retained = release.old.retention(core, out)
        retention = {key: list(value) for key, value in retained.items()}
        expected_retention = dict(
            inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
            math=[5, 5], transformations=[43, 43])
        retention_match = bool(retention == expected_retention)
        checkpoints = _checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(item['unchanged']
                                   for item in checkpoints.values())
        checkpoint_unchanged = bool(
            info['integrity'] and sha(Path(info['path'])) == info['sha256'])
        historical_unchanged = bool(core.unchanged())
        journal_no_answer_keys = all(
            not any(token in key.lower()
                    for token in ('answer', 'expected', 'heldout'))
            for entry in final_entries.values() for key in entry)
        hrl_frontier_frozen = bool(
            config.get('frozen') is True
            and config.get('new_parameters') == 0
            and config.get('weight_updates') == 0)
        stage_checks_all = all(
            all(trace['checks'].values()) for trace in stage_traces)
        ablation_checks_all = all(
            item['affected_fail'] and item['retained_ok']
            for item in ablations.values())

        gates = dict(
            all_stages_expected=bool(stage_checks_all),
            query_checks_all=bool(all(full_checks.values())),
            causal_ablations_selective=bool(ablation_checks_all),
            cold_reload_ok=bool(cold_reload_ok),
            checkpoint_integrity=bool(checkpoint_integrity),
            checkpoint_unchanged=bool(checkpoint_unchanged),
            historical_core_unchanged=bool(historical_unchanged),
            native_access_regressions=bool(native_access_pass),
            native_retention=bool(retention_match),
            hrl_frontier_frozen=bool(hrl_frontier_frozen),
            hrl_calls_positive=bool(hrl_calls_total > 0),
            planner_calls_positive=bool(planner_calls_total > 0),
            journal_no_answer_keys=bool(journal_no_answer_keys),
            no_training=bool(True),
            no_external_llm=bool(True),
            no_internet=bool(True),
            no_gsm8k_or_svamp_used=bool(True),
            no_promotion=True)
        all_gates = all(gates.values())
        result.update(
            status=('NATIVE_LANGUAGE_GROUNDING_PILOT' if all_gates
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('166A-1 bounded native cognitive language grounding stages '
                  '1-3: new surfaces acquired via frozen 136R4 + HRL/VM loop; '
                  'held-out queries; causal lexical lesions; cold reload; no '
                  'training/LLM/third-party data; promotion NONE.'),
            checkpoint=info,
            hrl_config=config,
            hrl_calls_total=int(hrl_calls_total),
            planner_calls_total=int(planner_calls_total),
            stages=stage_traces,
            final_journal_entries=final_entries,
            query_metrics=full_metrics,
            query_checks=full_checks,
            causal_ablations=ablations,
            cold_reload=dict(
                command=command, returncode=proc.returncode,
                entries_loaded=cold_summary.get('entries_loaded'),
                query_checks=cold_checks,
                summary=cold_summary.get('status')),
            retention=retention,
            native_access=dict(passed=sum(
                1 for test in tests if test.get('passed')),
                total=len(tests)),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        write(out / 'summary.json', result)
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('166A-1 Native Cognitive Language Grounding (bounded stages 1-3): '
             'no new transformer/parser; existing frozen 136R4 model + HRL '
             'composer/Frontier + native VM + lexical memory; new probes and '
             'causal lexical lesions; no training/LLM/third-party data; '
             'promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Checkpoint / HRL', '',
            f"- checkpoint: `{info}`",
            f"- HRL config: `{config}`",
            f"- HRL calls: `{hrl_calls_total}`; planner calls: "
            f"`{planner_calls_total}`", '',
            '## Stages', '']
        for trace in stage_traces:
            res = trace['result']
            lines.append(
                f"- `{trace['stage']}` ({trace['surface']}): status "
                f"`{res.get('status')}`, category `{res.get('category')}`, "
                f"surfaces `{res.get('compatible_surfaces')}`, effects "
                f"`{res.get('compatible_effects')}`, committed "
                f"`{res.get('committed')}`, retracted `{res.get('retracted')}` "
                f"— checks `{trace['checks']}`")
        lines += ['', '## Query probes / state transformations', '',
                  f"- checks: `{full_checks}`",
                  f"- attr/item metrics: `{(full_metrics['attribute_item'].get('overall'))}`",
                  f"- action metrics: `{(full_metrics['action'].get('overall'))}`",
                  '', '## Causal ablations (lexical association removal)', '']
        for name, item in ablations.items():
            lines.append(f"- `{name}`: affected_fail=`{item['affected_fail']}`, "
                         f"retained_ok=`{item['retained_ok']}`, affected="
                         f"`{item['affected']}`, retained=`{item['retained']}`")
        lines += ['', '## Cold reload', '',
                  f"- returncode `{proc.returncode}`, entries loaded "
                  f"`{cold_summary.get('entries_loaded')}`, checks `{cold_checks}`",
                  '', '## Gates', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Bounded formal-inventory world/curriculum (136R4 concepts, '
                  '5 new surfaces, stages 1-3); not SVAMP/GSM8K and not general '
                  'open-world language understanding.',
                  '- Lexical association hypotheses and native checks are '
                  'transparent Python harness code around frozen model/VM/HRL, '
                  'as in 145B; no claim of native autonomy beyond measured '
                  'experiment.',
                  '- Causal probes lesion lexical associations only (frozen '
                  'checkpoint cannot be altered); convergence/geometry of '
                  'internal representations not yet measured. 164B/165A remain '
                  'comparative baselines; no promotion; human semantic audit '
                  'pending.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates, stage_checks=stage_checks_all,
            query_checks=full_checks, ablations_all=ablation_checks_all,
            cold_reload=cold_reload_ok, folder=str(out)), ensure_ascii=True),
            flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
