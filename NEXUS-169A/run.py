"""NEXUS-169A owner entry: R169-A harder native independent exam.

Synthetic harder exam over the frozen R12R1 native discovery runtime
(generator/public-state verifier/frozen HRL Frontier selector, unmodified):
held-out combinations, multi-event composition, ambiguity/context,
counterfactual update/restore, multiple unknown forms/new construction, and
type/distractor/insufficiency false-accept guards. Sealed evaluator gold,
mandatory controls/ablations, cold reload, frozen L/W/P/C/S/R10/R11
Tier-1/2/3/4 + R12R1 retention and integrity. No training/neural encoder/
external adapter/external LLM/network/raw third-party text; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-167R12'),
          str(ROOT / 'NEXUS-120'), str(ROOT),
          str(ROOT / 'NEXUS-126'), str(ROOT / 'NEXUS-127'),
          str(ROOT / 'NEXUS-128'), str(ROOT / 'NEXUS-128R1'),
          str(ROOT / 'NEXUS-090R4'), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-152B'),
          str(ROOT / 'NEXUS-153CR3R1'), str(ROOT / 'NEXUS-153CR2'),
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-157A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import hypothesis_runtime
import exams169a
import controls169a


def _load_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Reuse the frozen R12 entry's parent-verification/retention helpers read-only.
_r12base = _load_module(
    '_nexus169a_r12_base_entry', Path('NEXUS-167R12') / 'run.py')


VERSION = 'NEXUS-169A'
R12R1_RUN = ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
AUDIT169_RUN = ROOT / 'NEXUS-169-AUDIT' / 'runs' / 'audit-v1'
R12R1_ARTIFACTS = {
    'r12r1_summary': R12R1_RUN / 'summary.json',
    'r12r1_report': R12R1_RUN / 'REPORT.md',
    'r12r1_public': R12R1_RUN / 'r12-public.json',
    'r12r1_journal': R12R1_RUN / 'r12-hypothesis-journal.json',
    'r12r1_cold': (
        R12R1_RUN / 'cold-reload' / 'r12_discovery' / 'predictions.json'),
    'audit169_summary': AUDIT169_RUN / 'summary.json',
    'audit169_design': AUDIT169_RUN / 'DESIGN_R169_HARDER_EVAL.md',
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _canonical_sha(value):
    payload = json.dumps(value, sort_keys=True, separators=(',', ':'),
                         ensure_ascii=True)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _verify_extra_parents():
    for label, path in R12R1_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    r12 = _read(R12R1_ARTIFACTS['r12r1_summary'])
    audit = _read(R12R1_ARTIFACTS['audit169_summary'])
    if not (r12.get('status') == 'R12_BOUNDED_DISCOVERY_PASSED'
            and r12.get('protocol_gates_all_true') is True
            and r12.get('capability_result') == 'PARTIAL'
            and r12.get('provenance_status') == 'VERIFIED'
            and r12.get('promotion') == 'NONE'
            and all((r12.get('stage_mastery') or {}).values())):
        raise RuntimeError('R12R1 parent verification failed')
    if not (audit.get('status') == 'AUDIT_COMPLETE'
            and audit.get('protocol_gates_all_true') is True
            and audit.get('capability_result') == 'INVENTORY_ONLY'
            and audit.get('promotion') == 'NONE'):
        raise RuntimeError('169-AUDIT parent verification failed')
    recorded = ((r12.get('stage_parents') or {}).get('artifacts') or {})
    if not recorded:
        raise RuntimeError('R12R1 recorded parent artifacts missing')
    checked = 0
    for _label, item in recorded.items():
        path = Path(item.get('path'))
        checked += 1
        if not path.is_file() or _sha(path) != item.get('sha256'):
            raise RuntimeError(f'R12R1 parent hash mismatch: {_label}')
    hashes_before = {label: _sha(path)
                     for label, path in R12R1_ARTIFACTS.items()}
    return dict(
        r12r1=dict(
            path=str(R12R1_ARTIFACTS['r12r1_summary']),
            status=r12.get('status'),
            capability_result=r12.get('capability_result'),
            provenance_status=r12.get('provenance_status'),
            promotion=r12.get('promotion'),
            mastery=r12.get('stage_mastery'),
            recorded_parent_artifacts_checked=checked),
        audit169=dict(
            path=str(R12R1_ARTIFACTS['audit169_summary']),
            status=audit.get('status'),
            capability_result=audit.get('capability_result'),
            provenance_status=audit.get('provenance_status'),
            promotion=audit.get('promotion')),
        hashes_before=hashes_before)


def _r12_final_predictions(runtime, public):
    return dict(
        main_transfer={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['main_transfer']},
        paraphrase={
            item['id']: runtime.equivalent(
                item['tokens_a'], item['tokens_b'])
            for item in public['paraphrase']},
        unknown_before={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_before']},
        unknown_after={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_after']},
        unknown_still={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_still']},
        after_restore={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['after_restore']})


def _r12_retention():
    public = _read(R12R1_ARTIFACTS['r12r1_public'])
    cold = _read(R12R1_ARTIFACTS['r12r1_cold'])
    runtime = hypothesis_runtime.DiscoveryRuntime.load(
        R12R1_ARTIFACTS['r12r1_journal'])
    pred = _r12_final_predictions(runtime, public)
    ok = bool(pred == cold)
    return dict(predictions_equal=ok, passed=ok)


def _predict_all(runtime, public):
    out = {}
    for block, items in public.items():
        if block == 'protocol_inputs':
            continue
        out[block] = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in items
        }
    return out


def _predict_ids(runtime, block, prefix):
    return {
        item['id']: runtime.predict_sentence(item['tokens'])
        for item in block if str(item['id']).startswith(prefix)
    }


def _run_cold_child(out, public_path, journal_path):
    child_out = out / 'cold-reload' / 'r169a_native'
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--suite-public', str(Path(public_path).resolve()),
        '--journal', str(Path(journal_path).resolve()),
        '--out', str(child_out)]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = _read(child_out / 'predictions.json')
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


def infer_mode(args):
    runtime = hypothesis_runtime.DiscoveryRuntime.load(args.journal)
    public = _read(args.suite_public)
    predictions = _predict_all(runtime, public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm='r169a_native',
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=exams169a.SEED_DEFAULT)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cpu')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--fit-dir', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=169121)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--suite-public', type=Path)
    parser.add_argument('--journal', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-169A/runs')
    if args.mode == 'infer':
        if args.suite_public is None or args.journal is None:
            parser.error('infer mode requires --suite-public and --journal')
        args.suite_public = args.suite_public.resolve()
        args.journal = args.journal.resolve()
        out.mkdir(parents=True, exist_ok=False)
        return infer_mode(args)
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0, new_parameters=0)
    try:
        selfcheck = dict(
            hypothesis_runtime=hypothesis_runtime.selfcheck(),
            exams=exams169a.selfcheck(),
            controls=controls169a.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')

        base_parents = _r12base._load_parents()
        frozen = base_parents['frozen']
        extra = _verify_extra_parents()
        parents = dict(
            chain_statuses=base_parents['parent']['chain_statuses'],
            chain_recorded_parent_hashes_ok=bool(
                base_parents['parent']['recorded_parent_hashes_ok']),
            chain_recorded_parent_artifacts_checked=(
                base_parents['parent']['recorded_parent_artifacts_checked']),
            r12r1=extra['r12r1'],
            audit169=extra['audit169'],
            artifacts={**base_parents['parent']['artifacts'],
                       **{label: dict(path=str(path),
                                      sha256=extra['hashes_before'][label])
                          for label, path in R12R1_ARTIFACTS.items()}},
            verified=True)
        _write(out / 'stage-parents.json', parents)

        suite = exams169a.build_suite(seed=args.seed)
        teaching = suite['teaching']
        public = suite['public']
        gold = suite['gold']
        metadata = suite['metadata']
        _write(out / 'r169a-teaching.json', teaching)
        _write(out / 'r169a-public.json', public)
        _write(out / 'r169a-metadata.json', metadata)
        gold_sha256 = _canonical_sha(gold)

        from frontier126 import FrontierEvidenceSelector
        from relational128 import LocalRelationalSelector
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        relational = LocalRelationalSelector(selector)
        selector_name = 'frozen_hrl_frontier_candidate_local_reachability'
        hrl_config = selector.config()
        hrl_hashes_before = {
            str(key): str(value)
            for key, value in dict(
                getattr(selector.engine, 'hashes', {})).items()}
        if selector.config().get('frozen') is not True \
                or selector.config().get('new_parameters') != 0 \
                or selector.config().get('weight_updates') != 0:
            raise RuntimeError('HRL Frontier config not frozen')

        def hrl_select(candidate_infos, goal_ids, case_id):
            selected = relational.select(
                candidate_infos, case_id=case_id, permutation_seed=0)
            return dict(
                status=selected.get('status'),
                reachable_counts=list(
                    selected.get('reachable_counts') or []),
                runs=list(selected.get('runs') or []),
                bfs_witness_counts=list(
                    selected.get('bfs_witness_counts') or []),
                tie=bool(selected.get('tie')),
                goal_count=len(goal_ids),
                selector_policy=(
                    'frozen HRL Frontier candidate-local reachability; '
                    'full-goal candidates retained nonexclusively; ties '
                    'retained; no Python fallback'))

        calls_before_main = selector.engine.calls
        discovery_start = time.perf_counter()
        runtime = hypothesis_runtime.DiscoveryRuntime()
        primary_report = runtime.discover(
            teaching['primary_experiences'], selector=hrl_select,
            selector_name=selector_name, case_id='r169a_primary')
        paraphrase_report = runtime.discover(
            teaching['paraphrase_experiences'], selector=hrl_select,
            selector_name=selector_name, case_id='r169a_paraphrase')
        discovery_seconds = time.perf_counter() - discovery_start
        hrl_calls_main = int(selector.engine.calls - calls_before_main)
        base_schema_count = len(runtime.schemas)

        predict_start = time.perf_counter()
        predictions = {
            'H1_heldout_combinations': _predict_ids(
                runtime, public['H1_heldout_combinations'], 'h1_'),
            'H2_multi_event_composition': _predict_ids(
                runtime, public['H2_multi_event_composition'], 'h2_'),
            'H3_ambiguity_context': {},
            'H4_counterfactual_update': {},
            'H5_unknown_acquisition': {},
            'H6_false_accept_guards': {},
        }

        # H5 before acquisition (unknown plim/torg).
        predictions['H5_unknown_acquisition'].update(
            _predict_ids(runtime, public['H5_unknown_acquisition'],
                         'h5_before_'))
        unknown_results = []
        for obs in teaching['unknown_observations']:
            unknown_results.append(runtime.observe_acquire(
                obs['tokens'], obs['before'], obs['after']))
        predictions['H5_unknown_acquisition'].update(
            _predict_ids(runtime, public['H5_unknown_acquisition'],
                         'h5_reuse_'))

        # H3 ambiguity/context.
        ambiguous_result = runtime.observe_acquire(
            teaching['ambiguous_observation']['tokens'],
            teaching['ambiguous_observation']['before'],
            teaching['ambiguous_observation']['after'])
        predictions['H3_ambiguity_context'].update(
            _predict_ids(runtime, public['H3_ambiguity_context'],
                         'h3_quen_'))
        conflict_result = runtime.observe_acquire(
            teaching['conflict_observation']['tokens'],
            teaching['conflict_observation']['before'],
            teaching['conflict_observation']['after'])
        predictions['H3_ambiguity_context'].update(
            _predict_ids(runtime, public['H3_ambiguity_context'],
                         'h3_conflict_'))
        context_results = []
        for obs in teaching['context_observations']:
            context_results.append(runtime.observe_acquire(
                obs['tokens'], obs['before'], obs['after']))
        predictions['H3_ambiguity_context'].update(
            _predict_ids(runtime, public['H3_ambiguity_context'],
                         'h3_ctx_'))

        # H5 new length-7 construction.
        new_construction_observation = teaching[
            'new_construction_observation']
        new_construction_result = runtime.observe_acquire(
            new_construction_observation['tokens'],
            new_construction_observation['before'],
            new_construction_observation['after'])
        predictions['H5_unknown_acquisition'].update(
            _predict_ids(runtime, public['H5_unknown_acquisition'],
                         'h5_newc_'))

        # H4 counterfactual update / restore.
        brix_a = teaching['brix_observation_a']
        brix_b = teaching['brix_observation_b']
        brix_a_acquired = runtime.observe_acquire(
            brix_a['tokens'], brix_a['before'], brix_a['after'])
        brix_pre_probe = runtime.predict_sentence(brix_a['tokens'])
        brix_retract = runtime.retract(brix_a['tokens'])
        brix_after_retract_probe = runtime.predict_sentence(brix_a['tokens'])
        brix_b_result = runtime.observe_acquire(
            brix_b['tokens'], brix_b['before'], brix_b['after'])
        predictions['H4_counterfactual_update'].update(
            _predict_ids(runtime, public['H4_counterfactual_update'],
                         'h4_upd_'))
        brix_restore = runtime.observe_acquire(
            brix_a['tokens'], brix_a['before'], brix_a['after'])
        predictions['H4_counterfactual_update'].update(
            _predict_ids(runtime, public['H4_counterfactual_update'],
                         'h4_rst_'))
        predictions['H6_false_accept_guards'].update(
            _predict_ids(runtime, public['H6_false_accept_guards'], 'h6_'))
        predict_seconds = time.perf_counter() - predict_start

        results = exams169a.evaluate_169a(predictions, gold)
        _write(out / 'r169a-predictions.json', predictions)
        _write(out / 'r169a-results.json', results)
        runtime.save(out / 'r169a-hypothesis-journal.json')
        journal_bytes = (out / 'r169a-hypothesis-journal.json').stat().st_size

        protocol = dict(
            base_schema_count=base_schema_count,
            primary_selected_schemas=primary_report['selected_schemas'],
            paraphrase_selected_schemas=(
                paraphrase_report['selected_schemas']),
            unknown_observation_statuses=[
                item.get('status') for item in unknown_results],
            ambiguous_observation=ambiguous_result,
            conflict_observation=conflict_result,
            context_observation_statuses=[
                item.get('status') for item in context_results],
            new_construction_observation=new_construction_result,
            brix_a_acquired=brix_a_acquired,
            brix_pre_probe=brix_pre_probe,
            brix_retract=brix_retract,
            brix_after_retract_probe=brix_after_retract_probe,
            brix_b_update=brix_b_result,
            brix_restore=brix_restore,
            final_schema_count=len(runtime.schemas))
        _write(out / 'r169a-protocol.json', protocol)

        hot_final_predictions = _predict_all(runtime, public)
        child = _run_cold_child(
            out, out / 'r169a-public.json',
            out / 'r169a-hypothesis-journal.json')
        child_predictions = child['predictions']
        cold_predictions_equal = bool(
            child_predictions == hot_final_predictions)
        cold_reload_ok = bool(
            child['returncode'] == 0 and cold_predictions_equal)
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, command=child['command'],
            returncode=child['returncode'],
            predictions_equal=cold_predictions_equal,
            verified=cold_reload_ok))

        hand_coded = controls169a.run_hand_coded(suite)
        selection_only = controls169a.run_selection_only(suite)
        random_shuffled = controls169a.run_random_shuffled(suite)
        language_only = controls169a.run_language_only(suite)
        role_ablations = controls169a.run_role_ablations(suite)
        no_observation = controls169a.run_no_observation_ablation(suite)
        _write(out / 'control-hand-coded.json', hand_coded)
        _write(out / 'control-selection-only.json', selection_only)
        _write(out / 'control-random-shuffled.json', random_shuffled)
        _write(out / 'control-language-only.json', language_only)
        _write(out / 'control-role-ablations.json', role_ablations)
        _write(out / 'control-no-observation.json', no_observation)
        hrl_calls_total = int(selector.engine.calls - calls_before_main)
        hrl_hashes_after = {
            str(key): str(value)
            for key, value in dict(
                getattr(selector.engine, 'hashes', {})).items()}
        hrl_hashes_unchanged = bool(hrl_hashes_before == hrl_hashes_after)

        scaling = dict(
            version=VERSION,
            discovery_seconds=discovery_seconds,
            predict_seconds=predict_seconds,
            total_items=metadata['total_query_items'],
            predict_latency_ms_per_item=(
                1000.0 * predict_seconds
                / max(1, metadata['total_query_items'])),
            generator_enumeration_total=(
                primary_report['generator_enumeration_count']
                + paraphrase_report['generator_enumeration_count']),
            generator_proposals_primary=primary_report[
                'generator_proposals'],
            generator_proposals_paraphrase=paraphrase_report[
                'generator_proposals'],
            hrl_calls_main=hrl_calls_main,
            hrl_calls_total=hrl_calls_total,
            hrl_device=str(args.device),
            journal_bytes=int(journal_bytes),
            final_schema_count=len(runtime.schemas),
            teacher_calls=0,
            training_updates=0,
            new_parameters=0,
            vram=('0 / not applicable (CPU HRL frontier; no training)'
                  if args.device == 'cpu'
                  else 'frozen HRL Frontier inference only; no training/'
                       'weight updates'),
            owner_machine='i7-6700K / 16 GB RAM / GTX 1060 6 GB')
        _write(out / 'scaling-metrics.json', scaling)

        retention = _r12base._retention_checks(frozen)
        retention['stage_r12r1'] = _r12_retention()
        hashes_after_base = {
            label: _sha(path)
            for label, path in _r12base.FROZEN_ARTIFACTS.items()}
        base_hashes_unchanged = bool(
            hashes_after_base == base_parents['hashes_before'])
        hashes_after_extra = {
            label: _sha(path) for label, path in R12R1_ARTIFACTS.items()}
        extra_hashes_unchanged = bool(
            hashes_after_extra == extra['hashes_before'])
        artifacts_unchanged = bool(
            base_hashes_unchanged and extra_hashes_unchanged)
        retention['artifacts_unchanged'] = artifacts_unchanged
        retention['base_hashes_unchanged'] = base_hashes_unchanged
        retention['r12r1_audit169_hashes_unchanged'] = (
            extra_hashes_unchanged)
        retention['hashes_after'] = hashes_after_base
        retention['all_previous_competences_retained'] = bool(
            retention['stage_l']['passed']
            and retention['stage_w']['passed']
            and retention['stage_p']['passed']
            and retention['stage_c']['passed']
            and retention['stage_s']['passed']
            and retention['stage_r10']['baseline_totals_preserved']
            and retention['stage_r11']['passed']
            and retention['stage_tier2']['passed']
            and retention['stage_tier3']['passed']
            and retention['stage_tier4']['passed']
            and retention['stage_r12r1']['passed']
            and artifacts_unchanged)
        _write(out / 'retention-recheck.json', retention)

        ref164b = _r12base.ref164b
        fit_dir = (args.fit_dir.resolve() if args.fit_dir is not None
                   else Path(ref164b.DEFAULT_FIT).resolve())
        lineage = {}
        for label, path, expected_sha in ref164b.LINEAGE:
            path = Path(path)
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual,
                expected_sha256=expected_sha,
                unchanged=actual == expected_sha)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = ref164b._load_runner()
        from study091r4 import setup
        release, core, core_base, lexical_fn, family, head = setup('cpu')
        access_emit = lambda event, payload: None
        tests = release.run_architecture(
            core, core_base, lexical_fn, family, access_emit, head)
        native_access = bool(
            len(tests) == 11 and all(test.get('passed')
                                     for test in tests))
        retained = release.old.retention(core, out)
        retention_match = (
            {key: list(value) for key, value in retained.items()} ==
            dict(inventory=[48, 48], relation=[32, 32],
                 conversation=[28, 28], math=[5, 5],
                 transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(fit_dir)
        checkpoint_integrity = all(
            item['unchanged'] for item in checkpoints.values())
        core_unchanged = bool(core.unchanged())
        _write(out / 'historical-integrity.json', dict(
            lineage=lineage, native_access_tests=tests,
            native_access_passed=native_access,
            native_retention_match=bool(retention_match),
            checkpoint_integrity=bool(checkpoint_integrity),
            historical_core_unchanged=bool(core_unchanged)))

        category_mastery = results['category_mastery']
        all_mastered = bool(results['all_categories_mastered'])
        any_mastered = bool(results['any_category_mastered'])
        capability_result = (
            'PARTIAL' if (all_mastered or any_mastered) else 'FAIL')
        gates = dict(
            selfcheck=bool(all(item['all_ok']
                               for item in selfcheck.values())),
            parents_verified=bool(parents['verified']),
            chain_recorded_parent_hashes_ok=bool(
                parents['chain_recorded_parent_hashes_ok']),
            r12r1_parent_verified=bool(
                extra['r12r1']['status']
                == 'R12_BOUNDED_DISCOVERY_PASSED'),
            audit169_verified=bool(
                extra['audit169']['status'] == 'AUDIT_COMPLETE'),
            base_parent_hashes_ok=bool(base_hashes_unchanged),
            r12r1_audit169_hashes_ok=bool(extra_hashes_unchanged),
            stage_l_competence_retained=bool(
                retention['stage_l']['passed']),
            stage_w_competence_retained=bool(
                retention['stage_w']['passed']),
            stage_p_competence_retained=bool(
                retention['stage_p']['passed']),
            stage_c_competence_retained=bool(
                retention['stage_c']['passed']),
            stage_s_competence_retained=bool(
                retention['stage_s']['passed']),
            stage_r10_baseline_preserved=bool(
                retention['stage_r10']['baseline_totals_preserved']),
            stage_r11_tier1_competence_retained=bool(
                retention['stage_r11']['passed']),
            stage_tier2_competence_retained=bool(
                retention['stage_tier2']['passed']),
            stage_tier3_competence_retained=bool(
                retention['stage_tier3']['passed']),
            stage_tier4_competence_retained=bool(
                retention['stage_tier4']['passed']),
            stage_r12r1_competence_retained=bool(
                retention['stage_r12r1']['passed']),
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            hrl_frontier_frozen=bool(
                hrl_config.get('frozen') is True
                and hrl_config.get('new_parameters') == 0
                and hrl_config.get('weight_updates') == 0),
            hrl_checkpoints_unchanged=bool(hrl_hashes_unchanged),
            hrl_frontier_called_in_discovery=bool(hrl_calls_main > 0),
            base_schemas_two=bool(base_schema_count == 2),
            unknown_observations_acquired=bool(
                protocol['unknown_observation_statuses']
                == ['acquired', 'acquired']),
            ambiguous_observation_rejected=bool(
                ambiguous_result.get('status') == 'no_commitment'),
            conflict_fail_closed=bool(
                conflict_result.get('status') == 'conflict'),
            context_observations_not_fabricated=bool(all(
                status == 'no_commitment'
                for status in protocol['context_observation_statuses'])),
            new_construction_not_fabricated=bool(
                new_construction_result.get('status') == 'no_commitment'),
            hand_coded_baseline_reported=bool(
                hand_coded.get('passed') is True),
            selection_only_baseline_reported=bool(
                selection_only.get('passed') is True),
            random_shuffled_control_no_commit=bool(
                random_shuffled.get('passed') is True),
            language_only_control_abstains=bool(
                language_only.get('passed') is True),
            role_ablations_degrade=bool(
                role_ablations.get('passed') is True),
            no_observation_ablation_degrades=bool(
                no_observation.get('passed') is True),
            cold_reload_verified=bool(cold_reload_ok),
            cold_reload_predictions_equal=bool(cold_predictions_equal),
            gold_not_in_public=bool('gold' not in public),
            no_raw_third_party_text_stored=True,
            no_training=True,
            no_neural_encoder=True,
            no_external_adapter=True,
            no_external_llm=True,
            no_network=True,
            no_external_solver=True,
            bounded_native_exam_only=True,
            no_general_grammar_discovery_claim=True,
            no_semantic_authority_veto=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True)
        gates.update({key: bool(value)
                      for key, value in category_mastery.items()})
        gates['overall_accuracy_floor'] = bool(
            results['overall_mastery'])
        # Category/overall mastery are capability results, not protocol
        # failures; keep protocol gates separate in summary/report.
        protocol_gates = {key: value for key, value in gates.items()
                          if key not in category_mastery
                          and key != 'overall_accuracy_floor'}
        all_gates = bool(all(protocol_gates.values()))
        result.update(
            status=('R169A_HARD_EXAM_COMPLETED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability_result,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('NEXUS-169A harder native independent exam over frozen '
                  'R12R1 runtime: held-out combinations, multi-event, '
                  'ambiguity/context, counterfactual update/restore, '
                  'unknown forms/new construction, false-accept guards; '
                  'protocol gates separate from capability mastery; '
                  'promotion NONE.'),
            selfcheck=selfcheck,
            exam_metadata=metadata,
            stage_parents=parents,
            hrl_config=hrl_config,
            hrl_calls_main=hrl_calls_main,
            hrl_calls_total=hrl_calls_total,
            hrl_checkpoint_hashes_unchanged=hrl_hashes_unchanged,
            discovery=dict(
                primary=primary_report,
                paraphrase=paraphrase_report,
                base_schema_count=base_schema_count,
                final_schema_count=len(runtime.schemas),
                journal_sha256=_sha(
                    out / 'r169a-hypothesis-journal.json')),
            protocol=protocol,
            exam_results=results,
            gold_sha256=gold_sha256,
            controls=dict(
                hand_coded=hand_coded,
                selection_only=selection_only,
                random_shuffled=random_shuffled,
                language_only=language_only,
                role_ablations=role_ablations,
                no_observation=no_observation),
            cold_reload=dict(
                verified=bool(cold_reload_ok),
                predictions_equal=bool(cold_predictions_equal),
                returncode=child['returncode']),
            scaling_metrics=scaling,
            retention=retention,
            lineage=lineage,
            historical_integrity=dict(
                native_access_passed=bool(native_access),
                native_retention_match=bool(retention_match),
                checkpoint_integrity=bool(checkpoint_integrity),
                historical_core_unchanged=bool(core_unchanged)),
            category_mastery=category_mastery,
            overall_mastery=bool(results['overall_mastery']),
            any_category_mastered=any_mastered,
            all_categories_mastered=all_mastered,
            protocol_gates=protocol_gates,
            capability_mastery_gates={
                **category_mastery,
                'overall_accuracy_floor': bool(results['overall_mastery'])},
            gates=gates,
            transformer_comparison=dict(
                performed_head_to_head=False,
                arm='R169-A synthetic harder native exam only',
                real_language_matched_arm='reserved for R169-B, not run here',
                note=('No historical Transformer runtime use in R169-A; '
                      'real-language matched comparison remains separate')),
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        blocks = results['blocks']
        role_ablation_summary = {
            role: value['results']
            for role, value in role_ablations['roles'].items()}
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Harder native independent R169-A '
            'synthetic exam over frozen R12R1 runtime; no training/network/'
            'external LLM/raw third-party text; protocols separate from '
            'capability mastery; promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{capability_result}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen parents (read-only)', '',
            f"- chain statuses `{parents['chain_statuses']}`; recorded chain "
            f"parent hashes ok `{parents['chain_recorded_parent_hashes_ok']}`",
            f"- R12R1 status `{extra['r12r1']['status']}`, recorded parent "
            f"artifacts `{extra['r12r1']['recorded_parent_artifacts_checked']}`; "
            f"audit169 `{extra['audit169']['status']}`",
            f"- retention: L `{retention['stage_l']['passed']}`; W "
            f"`{retention['stage_w']['passed']}`; P "
            f"`{retention['stage_p']['passed']}`; C "
            f"`{retention['stage_c']['passed']}`; S "
            f"`{retention['stage_s']['passed']}`; R10 baseline "
            f"`{retention['stage_r10']['baseline_totals_preserved']}`; R11 "
            f"Tier1 `{retention['stage_r11']['passed']}`; Tier2 "
            f"`{retention['stage_tier2']['passed']}`; Tier3 "
            f"`{retention['stage_tier3']['passed']}`; Tier4 "
            f"`{retention['stage_tier4']['passed']}`; R12R1 "
            f"`{retention['stage_r12r1']['passed']}`; artifacts unchanged "
            f"`{artifacts_unchanged}`", '',
            '## Harder exam categories (sealed gold)', '',
            f"- overall `{results['correct_items']}/{results['total_items']}` "
            f"= `{results['overall_accuracy']:.4f}`; false accepts "
            f"`{results['false_accepts_total']}`; overall floor "
            f"`{results['overall_floor']}` mastered "
            f"`{results['overall_mastery']}`", '']
        for name, block in blocks.items():
            lines.append(
                f"- `{name}`: correct `{block['correct']}/{block['total']}` "
                f"= `{block['accuracy']:.4f}`; abstentions "
                f"`{block['abstentions']}`; false accepts "
                f"`{block['false_accepts']}`; floor "
                f"`{exams169a.FLOORS.get(name)}` mastered "
                f"`{category_mastery[name]}`")
        lines += [
            '', '## Discovery / protocol execution', '',
            f"- HRL Frontier CPU frozen `{hrl_config.get('frozen')}`; main "
            f"calls `{hrl_calls_main}`; total calls `{hrl_calls_total}`; "
            f"checkpoint hashes unchanged `{hrl_hashes_unchanged}`",
            f"- base schemas `{base_schema_count}`; final schemas "
            f"`{len(runtime.schemas)}`; unknown observations "
            f"`{protocol['unknown_observation_statuses']}`",
            f"- ambiguous observation `{ambiguous_result.get('status')}`; "
            f"conflict observation `{conflict_result.get('status')}`; "
            f"context observations `{protocol['context_observation_statuses']}`; "
            f"new construction `{new_construction_result.get('status')}`",
            f"- H4 protocol: brix A `{brix_a_acquired.get('status')}`; pre "
            f"`{brix_pre_probe}`; retract `{brix_retract.get('status')}`; "
            f"after-retract `{brix_after_retract_probe}`; B update "
            f"`{brix_b_result.get('status')}`; restore "
            f"`{brix_restore.get('status')}`", '',
            '## Mandatory controls / baselines / ablations', '',
            f"- hand-coded schema baseline (H1): `{hand_coded['results']}`",
            f"- selection-only fixed-list baseline (H1): "
            f"`{selection_only['results']}`; fixed candidates "
            f"`{selection_only['fixed_candidate_count']}`",
            f"- random/shuffled states: committed schemas "
            f"`{random_shuffled['committed_schema_count']}`; committed "
            f"predictions `{random_shuffled['committed_predictions']}` / "
            f"`{random_shuffled['total_predictions']}`",
            f"- language-only: invented events "
            f"`{language_only['invented_events']}`; abstained with "
            f"evidence_need `{language_only['abstained_with_evidence_need']}` / "
            f"`{language_only['total_predictions']}`",
            f"- role ablations (H1): `{role_ablation_summary}`",
            f"- no-observation ablation (H5): `{no_observation['results']}`; "
            f"committed `{no_observation['committed_predictions']}`", '',
            '## Cold reload (journal child, no gold)', '',
            f"- returncode `{child['returncode']}`; predictions equal "
            f"`{cold_predictions_equal}`; verified `{cold_reload_ok}`", '',
            '## Capability mastery vs protocol', '',
            f"- category mastery `{category_mastery}`; overall mastery "
            f"`{results['overall_mastery']}`; capability result "
            f"`{capability_result}`",
            '- Protocol gates are separated from capability mastery: a '
            'complete, honest exam can expose failed categories without '
            'turning them into protocol failures.', '',
            '## Protocol checks', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in protocol_gates.items()]
        lines += ['', '## Limits', '',
                  '- R169-A is the synthetic harder native arm only. It '
                  'evaluates the frozen R12R1 native discovery runtime '
                  'without modifying it; failures on multi-event, context, '
                  'counterfactual-remapping, new-construction and type/'
                  'distractor categories are real capability findings, not '
                  'protocol failures.',
                  '- No real-language matched Transformer 164B/166B arm was '
                  'run here; that remains reserved for R169-B. No training/'
                  'neural encoder/external adapter/external LLM/network/'
                  'external solver/raw third-party text; no general grammar '
                  'discovery claim; no semantic authority veto; promotion '
                  'NONE; human semantic audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(
                        path, 'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(
                        path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            protocol_gates_all_true=all_gates,
            capability_result=capability_result,
            overall_accuracy=results['overall_accuracy'],
            category_mastery=category_mastery,
            cold_reload=cold_reload_ok,
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        error_path = out / 'summary.json'
        if error_path.exists():
            error_path = out / 'error-summary.json'
        _write(error_path, result)
        print(json.dumps(dict(
            stage='ERROR', detail=traceback.format_exc()),
            ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
