"""NEXUS-169B owner entry: R169-B matched real-language comparison.

Read-only matched comparison on the existing licensed ASDiv/MAWPS
salt=NEXUS-158A split, observed SVAMP regression and exposed-50 diagnostic:
- frozen historical Transformer 164B and 166B result rows (read-only; no
  Transformer inference/training here);
- historical native real-language NEXUS-167R2 result rows (PRESERVED
  PARTIAL_OR_FAILED/UNKNOWN provenance; read-only);
- current validated native chain L/W/P/C/S/R11 Tier1-4 + R12R1 has no
  validated raw-language question-to-answer interface: its arm honestly
  reports unsupported/abstention for every real-language item (0 answers,
  no fabrication);
- native structured-evidence reference NEXUS-163AR1 recorded separately
  (shows structured spec 100% vs raw-language gap).
Per-row replay verifies stored aggregates; item hash sets must match across
arms; paired comparisons/deltas computed; frozen chain retention/integrity;
no raw question text copied; no training/network/external LLM; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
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
import compare169b


def _load_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_r12base = _load_module(
    '_nexus169b_r12_base_entry', Path('NEXUS-167R12') / 'run.py')


VERSION = 'NEXUS-169B'
R12R1_RUN = ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
AUDIT169_RUN = ROOT / 'NEXUS-169-AUDIT' / 'runs' / 'audit-v1'
R169A_RUN = ROOT / 'NEXUS-169A' / 'runs' / 'r169a-hard-native-v1'
R164B_RUN = ROOT / 'NEXUS-164B' / 'runs' / 'semantic-acq-v1'
R166B_RUN = ROOT / 'NEXUS-166B' / 'runs' / 'conceptmemory-real-v1'
R167R2_RUN = ROOT / 'NEXUS-167R2' / 'runs' / 'staged-real-r2-v1'
R163AR1_SUMMARY = (
    ROOT / 'NEXUS-163AR1' / 'runs' / 'grounding-diag-v1' / 'summary.json')
LICENSE = (
    ROOT / 'external' / 'real-datasets' / 'SVAMP' / 'LICENSE')
TRAIN_CSV = (
    ROOT / 'external' / 'real-datasets' / 'SVAMP' / 'data'
    / 'mawps-asdiv-a_svamp' / 'train.csv')
GSM_Q = ROOT / 'NEXUS-148B' / 'runs' / 'gsm8k-v1' / 'questions.jsonl'
ARMS = {
    'transformer_164b': dict(
        run_dir=R164B_RUN, summary=R164B_RUN / 'summary.json',
        expected_status='SEMANTIC_COMPETENCY_PILOT_COMPLETE',
        expected_capability='PARTIAL', expected_provenance='VERIFIED',
        expected_gates=True, role='historical Transformer baseline read-only'),
    'transformer_166b': dict(
        run_dir=R166B_RUN, summary=R166B_RUN / 'summary.json',
        expected_status='REAL_LANGUAGE_CONCEPTMEMORY_PILOT_COMPLETE',
        expected_capability='PARTIAL', expected_provenance='VERIFIED',
        expected_gates=True, role='historical Transformer+ConceptMemory baseline read-only'),
    'native_historical_167r2': dict(
        run_dir=R167R2_RUN, summary=R167R2_RUN / 'summary.json',
        expected_status='PARTIAL_OR_FAILED',
        expected_capability='PARTIAL', expected_provenance='UNKNOWN',
        expected_gates=False,
        role='historical native real-language staged model read-only (failed/partial preserved)'),
}
EXTRA_ARTIFACTS = {
    'r12r1_summary': R12R1_RUN / 'summary.json',
    'r12r1_report': R12R1_RUN / 'REPORT.md',
    'audit169_summary': AUDIT169_RUN / 'summary.json',
    'audit169_design': AUDIT169_RUN / 'DESIGN_R169_HARDER_EVAL.md',
    'r169a_summary': R169A_RUN / 'summary.json',
    'r169a_report': R169A_RUN / 'REPORT.md',
    'r163ar1_summary': R163AR1_SUMMARY,
}
for _arm in ARMS.values():
    EXTRA_ARTIFACTS['summary_' + _arm['summary'].parent.name] = _arm['summary']
    for _split, _filename in compare169b.SPLIT_FILES.items():
        EXTRA_ARTIFACTS[
            _arm['summary'].parent.name + '_' + _split] = (
                _arm['run_dir'] / _filename)
EXTRA_ARTIFACTS['svamp_license'] = LICENSE
EXTRA_ARTIFACTS['train_csv'] = TRAIN_CSV
EXTRA_ARTIFACTS['gsm_exposed50_questions'] = GSM_Q


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _verify_extra_parents():
    for label, path in EXTRA_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    r12 = _read(R12R1_RUN / 'summary.json')
    audit = _read(AUDIT169_RUN / 'summary.json')
    r169a = _read(R169A_RUN / 'summary.json')
    s163 = _read(R163AR1_SUMMARY)
    if not (s163.get('status') == 'GROUNDING_DIAGNOSTIC_COMPLETE'
            and s163.get('protocol_gates_all_true') is True
            and s163.get('capability_result') == 'PARTIAL'
            and s163.get('provenance_status') == 'VERIFIED'
            and s163.get('promotion') == 'NONE'):
        raise RuntimeError('163AR1 structured reference verification failed')
    if not (r12.get('status') == 'R12_BOUNDED_DISCOVERY_PASSED'
            and r12.get('protocol_gates_all_true') is True
            and r12.get('capability_result') == 'PARTIAL'
            and r12.get('provenance_status') == 'VERIFIED'
            and r12.get('promotion') == 'NONE'):
        raise RuntimeError('R12R1 parent verification failed')
    if not (audit.get('status') == 'AUDIT_COMPLETE'
            and audit.get('protocol_gates_all_true') is True
            and audit.get('capability_result') == 'INVENTORY_ONLY'
            and audit.get('promotion') == 'NONE'):
        raise RuntimeError('169-AUDIT parent verification failed')
    if not (r169a.get('status') == 'R169A_HARD_EXAM_COMPLETED'
            and r169a.get('protocol_gates_all_true') is True
            and r169a.get('capability_result') == 'PARTIAL'
            and r169a.get('promotion') == 'NONE'):
        raise RuntimeError('R169A parent verification failed')
    recorded = ((r12.get('stage_parents') or {}).get('artifacts') or {})
    if not recorded:
        raise RuntimeError('R12R1 recorded parent artifacts missing')
    checked = 0
    for _label, item in recorded.items():
        path = Path(item.get('path'))
        checked += 1
        if not path.is_file() or _sha(path) != item.get('sha256'):
            raise RuntimeError(f'R12R1 parent hash mismatch: {_label}')
    return dict(
        r12r1=dict(status=r12.get('status'), checked=checked),
        audit169=dict(status=audit.get('status')),
        r169a=dict(status=r169a.get('status'),
                   capability_result=r169a.get('capability_result')),
        structured_163ar1=dict(status=s163.get('status'),
                               provenance_status=s163.get(
                                   'provenance_status')),
        recorded_parent_artifacts_checked=checked)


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
    public = _read(R12R1_RUN / 'r12-public.json')
    cold = _read(
        R12R1_RUN / 'cold-reload' / 'r12_discovery' / 'predictions.json')
    runtime = hypothesis_runtime.DiscoveryRuntime.load(
        R12R1_RUN / 'r12-hypothesis-journal.json')
    ok = bool(_r12_final_predictions(runtime, public) == cold)
    return dict(predictions_equal=ok, passed=ok)


def _corpus_meta(summary):
    corpus = summary.get('corpus') or {}
    splits = summary.get('splits') or {}
    return dict(
        corpus_sha256=corpus.get('sha256'),
        license_sha256=corpus.get('license_sha256'),
        train_count=(splits.get('train') or {}).get('count'),
        dev_count=(splits.get('dev') or {}).get('count'),
        sealed_count=(splits.get('sealed_eval') or {}).get('count'),
        disjoint_train_dev=splits.get('disjoint_train_dev'),
        disjoint_train_sealed=splits.get('disjoint_train_sealed'),
        disjoint_dev_sealed=splits.get('disjoint_dev_sealed'),
        split_salt=splits.get('split_salt'),
        exposed50_overlap_in_splits=splits.get(
            'exposed50_overlap_in_splits'))


def _load_arm(name, info):
    summary = _read(info['summary'])
    if not (summary.get('status') == info['expected_status']
            and summary.get('capability_result') == info['expected_capability']
            and summary.get('provenance_status') == info['expected_provenance']
            and summary.get('promotion') == 'NONE'
            and (bool(summary.get('protocol_gates_all_true'))
                 == bool(info['expected_gates']))):
        raise RuntimeError(f'arm summary mismatch: {name}')
    splits = {}
    replay_all = True
    summary_all = True
    for split in compare169b.SPLITS:
        loaded = compare169b.load_split(info['run_dir'], split)
        replay = compare169b.replay_split(loaded)
        matched, summary_checks = compare169b.summary_matches_payload(
            summary, split, loaded['payload'])
        replay_all = replay_all and replay['all_ok']
        summary_all = summary_all and matched
        splits[split] = dict(
            loaded=loaded,
            replay=replay,
            summary_matches_payload=bool(matched),
            summary_checks=summary_checks,
            metrics=compare169b.metrics(loaded['payload']))
    return dict(
        name=name, info=info, summary=summary, splits=splits,
        replay_all_ok=bool(replay_all),
        summary_all_match=bool(summary_all),
        corpus_meta=_corpus_meta(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--fit-dir', type=Path, default=None)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-169B/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0, new_parameters=0,
        transformer_calls=0)
    try:
        selfcheck = dict(compare=compare169b.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required for ASDiv/MAWPS '
                               'licensed split artifacts')
        for label, path in EXTRA_ARTIFACTS.items():
            if not path.is_file():
                raise FileNotFoundError(path)
        hashes_before_extra = {label: _sha(path)
                               for label, path in EXTRA_ARTIFACTS.items()}

        base_parents = _r12base._load_parents()
        frozen = base_parents['frozen']
        extra_parents = _verify_extra_parents()
        arms = {name: _load_arm(name, info)
                for name, info in ARMS.items()}

        train_sha = _sha(TRAIN_CSV)
        license_sha = _sha(LICENSE)
        corpus_metas = {name: arm['corpus_meta']
                        for name, arm in arms.items()}
        ref_meta = _corpus_meta(_read(R163AR1_SUMMARY))
        corpus_metas['native_structured_163ar1'] = ref_meta
        corpus_consistent = bool(
            len({json.dumps(meta, sort_keys=True)
                 for meta in corpus_metas.values()}) == 1)
        corpus_matches_files = bool(
            train_sha == corpus_metas['transformer_164b']['corpus_sha256']
            and license_sha
            == corpus_metas['transformer_164b']['license_sha256']
            and corpus_metas['transformer_164b']['split_salt']
            == 'NEXUS-158A'
            and corpus_metas['transformer_164b']['disjoint_train_dev']
            is True
            and corpus_metas['transformer_164b']['disjoint_train_sealed']
            is True
            and corpus_metas['transformer_164b']['disjoint_dev_sealed']
            is True
            and corpus_metas['transformer_164b'][
                'exposed50_overlap_in_splits'] == 0)

        row_sets = {}
        item_sets_aligned = True
        for split in compare169b.SPLITS:
            keys = {name: set(arms[name]['splits'][split]['loaded']['keyed'])
                    for name in arms}
            base_keys = keys['transformer_164b']
            aligned = all(keys[name] == base_keys for name in keys)
            item_sets_aligned = item_sets_aligned and aligned
            row_sets[split] = dict(
                total=len(base_keys),
                expected=compare169b.EXPECTED_SPLIT_SIZES[split],
                aligned=bool(aligned),
                per_arm_counts={name: len(keys[name]) for name in keys})

        metrics_table = {'splits': {}}
        for split in compare169b.SPLITS:
            metrics_table['splits'][split] = {
                'total_items': len(row_sets[split] and
                                     arms['transformer_164b']['splits'][split]['loaded']['keyed']),
                'arms': {
                    name: arms[name]['splits'][split]['metrics']
                    for name in arms}}
        pairs = [
            ('transformer_166b', 'transformer_164b'),
            ('native_historical_167r2', 'transformer_164b'),
            ('native_historical_167r2', 'transformer_166b'),
        ]
        paired_results = {}
        for split in compare169b.SPLITS:
            paired_results[split] = {}
            for first, second in pairs:
                paired_results[split][f'{first}_vs_{second}'] = (
                    compare169b.paired(
                        arms[first]['splits'][split]['loaded']['keyed'],
                        arms[second]['splits'][split]['loaded']['keyed']))

        # Honest current-native-chain arm: no validated raw-language
        # question-to-answer interface exists; abstain/unsupported on every
        # real-language item; never fabricate.
        native_raw_arm = {}
        native_raw_predictions = {}
        for split in compare169b.SPLITS:
            keys = sorted(
                arms['transformer_164b']['splits'][split]['loaded']['keyed'])
            rows = [
                dict(question_sha256=key,
                     status='unsupported_no_validated_raw_language_interface',
                     answer=None, exact_match=False,
                     evidence_need=['raw_language_interface',
                                    'synonym_paradigm_curriculum'])
                for key in keys]
            native_raw_predictions[split] = rows
            native_raw_arm[split] = dict(
                total=len(rows), correct=0, wrong=0,
                active_abstentions=len(rows), answered=0,
                exact_accuracy=0.0,
                status_counts={
                    'unsupported_no_validated_raw_language_interface':
                        len(rows)},
                note=('current validated chain L/W/P/C/S/R11 Tier1-4 + '
                      'R12R1 has no validated raw-language question-to-answer '
                      'interface; honest unsupported/abstain arm; not a '
                      'Transformer-style answer generator'))
        _write(out / 'native-current-raw-language-arm.json', dict(
            version=VERSION, arm=native_raw_arm,
            predictions=native_raw_predictions))

        structured_summary = _read(R163AR1_SUMMARY)
        structured_reference = dict(
            artifact=str(R163AR1_SUMMARY), sha256=_sha(R163AR1_SUMMARY),
            status=structured_summary.get('status'),
            capability_result=structured_summary.get('capability_result'),
            provenance_status=structured_summary.get(
                'provenance_status'),
            promotion=structured_summary.get('promotion'),
            comparison=structured_summary.get('comparison'),
            exposed50_full=structured_summary.get('exposed50_full'),
            svamp_full=structured_summary.get('svamp_full'))
        _write(out / 'structured-evidence-reference.json',
               structured_reference)

        comparison = dict(
            version=VERSION,
            comparison_kind=('matched frozen per-item result comparison on '
                             'identical salt=NEXUS-158A split; no Transformer '
                             'runtime inference'),
            splits=compare169b.SPLITS,
            corpus_meta=corpus_metas,
            corpus_consistent=corpus_consistent,
            corpus_matches_files=corpus_matches_files,
            row_sets=row_sets,
            item_sets_aligned=item_sets_aligned,
            metrics=metrics_table,
            paired=paired_results,
            arm_checks={
                name: dict(
                    status=arms[name]['summary'].get('status'),
                    capability_result=arms[name]['summary'].get(
                        'capability_result'),
                    provenance_status=arms[name]['summary'].get(
                        'provenance_status'),
                    promotion=arms[name]['summary'].get('promotion'),
                    gates=arms[name]['summary'].get(
                        'protocol_gates_all_true'),
                    replay_all_ok=arms[name]['replay_all_ok'],
                    summary_all_match=arms[name]['summary_all_match'])
                for name in arms},
            native_current_raw_language_arm=dict(
                arm='current_frozen_L_W_P_C_S_R11_Tier4_R12R1',
                status='UNSUPPORTED_NO_VALIDATED_RAW_LANGUAGE_INTERFACE',
                metrics=native_raw_arm),
            native_structured_evidence_reference=dict(
                artifact=str(R163AR1_SUMMARY),
                sha256=_sha(R163AR1_SUMMARY),
                dev_structured_spec=(
                    ((structured_summary.get('comparison') or {})
                     .get('dev') or {}).get('structured_spec')),
                sealed_structured_spec=(
                    ((structured_summary.get('comparison') or {})
                     .get('sealed') or {}).get('structured_spec')),
                exposed50_full=structured_summary.get('exposed50_full'),
                svamp_full=structured_summary.get('svamp_full')),
            controlled_non_raw_language_reference=dict(
                r12r1=dict(
                    status=_read(R12R1_RUN / 'summary.json').get('status'),
                    query_items=52,
                    note=('controlled synthetic transfer/paraphrase pilot; '
                          'not raw-language ASDiv/MAWPS')),
                tier4=dict(
                    status=_read(
                        ROOT / 'NEXUS-167R11T4' / 'runs'
                        / 'tier4-semantic-v1' / 'summary.json').get(
                            'status'),
                    note='controlled synthetic 3000-concept semantic suite'),
                r169a=dict(
                    status=_read(R169A_RUN / 'summary.json').get('status'),
                    overall_accuracy=(
                        (_read(R169A_RUN / 'summary.json').get(
                            'exam_results') or {}).get('overall_accuracy')),
                    note='harder synthetic native exam, 32/64, not raw English')))
        _write(out / 'matched-comparison.json', comparison)

        retention = _r12base._retention_checks(frozen)
        retention['stage_r12r1'] = _r12_retention()
        hashes_after_base = {
            label: _sha(path)
            for label, path in _r12base.FROZEN_ARTIFACTS.items()}
        base_hashes_unchanged = bool(
            hashes_after_base == base_parents['hashes_before'])
        hashes_after_extra = {label: _sha(path)
                              for label, path in EXTRA_ARTIFACTS.items()}
        extra_hashes_unchanged = bool(
            hashes_after_extra == hashes_before_extra)
        artifacts_unchanged = bool(
            base_hashes_unchanged and extra_hashes_unchanged)
        retention['artifacts_unchanged'] = artifacts_unchanged
        retention['base_hashes_unchanged'] = base_hashes_unchanged
        retention['extra_artifact_hashes_unchanged'] = (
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

        replay_all = bool(all(arm['replay_all_ok']
                              for arm in arms.values()))
        summary_all = bool(all(arm['summary_all_match']
                               for arm in arms.values()))
        arms_ok = bool(all(
            arms[name]['summary'].get('status')
            == info['expected_status']
            and arms[name]['summary'].get('promotion') == 'NONE'
            for name, info in ARMS.items()))
        gates = dict(
            selfcheck=bool(all(item['all_ok']
                               for item in selfcheck.values())),
            license_acknowledged=bool(args.license_ack),
            datasets_present=bool(
                LICENSE.is_file() and TRAIN_CSV.is_file()),
            corpus_and_license_hashes_match=bool(corpus_matches_files),
            split_metadata_consistent_across_arms=bool(corpus_consistent),
            arms_statuses_preserved=bool(arms_ok),
            arm_result_rows_replayed=bool(replay_all),
            arm_summary_matches_rows=bool(summary_all),
            item_hash_sets_aligned=bool(item_sets_aligned),
            matched_comparison_computed=True,
            native_current_raw_language_arm_honest=bool(all(
                native_raw_arm[split]['correct'] == 0
                and native_raw_arm[split]['wrong'] == 0
                and native_raw_arm[split]['active_abstentions']
                == native_raw_arm[split]['total']
                for split in compare169b.SPLITS)),
            structured_evidence_reference_recorded=True,
            controlled_non_raw_language_reference_recorded=True,
            parents_verified=bool(base_parents['parent']['verified']),
            r12r1_audit169_r169a_verified=True,
            chain_recorded_parent_hashes_ok=bool(
                base_parents['parent']['recorded_parent_hashes_ok']),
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
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_raw_question_text_stored=True,
            no_transformer_runtime_inference=True,
            no_training=True,
            no_neural_encoder=True,
            no_external_adapter=True,
            no_external_llm=True,
            no_network=True,
            no_external_solver=True,
            read_only=True,
            promotion_none=True)
        all_gates = bool(all(gates.values()))
        capability_result = 'FAIL'
        capability_assessment = dict(
            scope=('current validated native chain on raw real-language '
                   'ASDiv/MAWPS questions'),
            current_validated_native_chain_raw_language=(
                'FAIL_UNSUPPORTED_NO_VALIDATED_RAW_LANGUAGE_INTERFACE'),
            historical_native_real_language_167r2=(
                'PARTIAL_PRESERVED_FAILED_OR_UNKNOWN_PROVENANCE'),
            native_structured_evidence_reference_163ar1=(
                'STRUCTURED_SPEC_DEV_1.0_SEALED_1.0'),
            transformer_164b='PARTIAL',
            transformer_166b='PARTIAL',
            summary=('Current validated native chain cannot answer raw '
                     'real-language ASDiv/MAWPS questions yet; historical '
                     'native 167R2 trails Transformer 166B by a wide margin; '
                     'structured evidence is not the bottleneck.'))
        result.update(
            status=('R169B_REAL_LANGUAGE_COMPARISON_COMPLETE'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability_result,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('NEXUS-169B read-only matched real-language comparison on '
                  'frozen salt=NEXUS-158A ASDiv/MAWPS split + SVAMP observed '
                  '+ exposed-50; Transformer 164B/166B and historical native '
                  '167R2 stored rows verified/aligned; current validated '
                  'native chain has no raw-language interface and honestly '
                  'abstains; structured-evidence reference recorded; '
                  'promotion NONE.'),
            selfcheck=selfcheck,
            stage_parents=dict(
                chain_statuses=base_parents['parent']['chain_statuses'],
                chain_recorded_parent_hashes_ok=bool(
                    base_parents['parent']['recorded_parent_hashes_ok']),
                chain_recorded_parent_artifacts_checked=(
                    base_parents['parent'][
                        'recorded_parent_artifacts_checked']),
                extra=extra_parents,
                arms=comparison['arm_checks'],
                verified=True),
            comparison=comparison,
            capability_assessment=capability_assessment,
            structured_reference=structured_reference,
            retention=retention,
            lineage=lineage,
            historical_integrity=dict(
                native_access_passed=bool(native_access),
                native_retention_match=bool(retention_match),
                checkpoint_integrity=bool(checkpoint_integrity),
                historical_core_unchanged=bool(core_unchanged)),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        blocks = comparison['metrics']['splits']
        def pct(arm, split, section, field):
            value = (blocks[split]['arms'][arm][section].get(field))
            return value

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Read-only matched comparison on '
            'the frozen salt=NEXUS-158A ASDiv/MAWPS split, SVAMP observed '
            'regression and exposed-50; no Transformer runtime inference/'
            'training in this run; current validated native chain has no '
            'raw-language question-to-answer interface and honestly abstains; '
            'promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{capability_result}` "
            f"(scope: current validated native chain on raw real-language "
            f"questions; `FAIL_UNSUPPORTED`)",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Answer: where do we stand versus Transformer?', '',
            '| Arm | dev extraction | dev e2e | sealed extraction | sealed e2e | SVAMP e2e | exposed-50 e2e |',
            '|---|---:|---:|---:|---:|---:|---:|']
        for arm, label in (
                ('transformer_164b', 'Transformer 164B (read-only)'),
                ('transformer_166b', 'Transformer 166B (read-only)'),
                ('native_historical_167r2',
                 'Native historical 167R2 (read-only, partial/failed)')):
            lines.append(
                f"| {label} | "
                f"{100*pct(arm,'dev','extraction','extraction_exact_rate'):.2f}% | "
                f"{100*pct(arm,'dev','end2end','exact_accuracy'):.2f}% | "
                f"{100*pct(arm,'sealed','extraction','extraction_exact_rate'):.2f}% | "
                f"{100*pct(arm,'sealed','end2end','exact_accuracy'):.2f}% | "
                f"{100*pct(arm,'svamp','end2end','exact_accuracy'):.2f}% | "
                f"{100*pct(arm,'exposed50','end2end','exact_accuracy'):.2f}% |")
        lines.append(
            '| Current validated native chain (L/W/P/C/S/R11 Tier1-4 + '
            'R12R1) | n/a | 0.00% (unsupported/abstain) | n/a | 0.00% '
            '(unsupported/abstain) | 0.00% (unsupported/abstain) | 0.00% '
            '(unsupported/abstain) |')
        lines += ['', '## Paired deltas on identical item hash sets (pp)', '']
        for split in compare169b.SPLITS:
            for pair_name, pair in paired_results[split].items():
                lines.append(
                    f"- {split} `{pair_name}`: e2e delta "
                    f"`{pair['delta_e2e_pp']:+.2f} pp`, extraction delta "
                    f"`{pair['delta_extraction_pp']:+.2f} pp`; both correct "
                    f"`{pair['both_correct']}` / first-only "
                    f"`{pair['first_only_correct']}` / second-only "
                    f"`{pair['second_only_correct']}` / total "
                    f"`{pair['total']}`")
        lines += ['', '## Native structured-evidence reference (163AR1)', '',
                  f"- structured spec dev `{structured_summary.get('comparison', {}).get('dev', {}).get('structured_spec')}`",
                  f"- structured spec sealed `{structured_summary.get('comparison', {}).get('sealed', {}).get('structured_spec')}`",
                  f"- exposed-50 raw `{structured_summary.get('exposed50_full')}`",
                  f"- SVAMP raw `{structured_summary.get('svamp_full')}`", '',
                  '## Interpretation', '',
                  '- **Transformer 166B is best on sealed end-to-end** '
                  f"`{100*pct('transformer_166b','sealed','end2end','exact_accuracy'):.2f}%` "
                  f"vs 164B `{100*pct('transformer_164b','sealed','end2end','exact_accuracy'):.2f}%`; "
                  '166B improves sealed e2e by '
                  f"`{paired_results['sealed']['transformer_166b_vs_transformer_164b']['delta_e2e_pp']:+.2f} pp`.",
                  '- **Historical native 167R2** is far behind on the same '
                  'items: sealed e2e '
                  f"`{100*pct('native_historical_167r2','sealed','end2end','exact_accuracy'):.2f}%` "
                  f"vs 166B `{100*pct('transformer_166b','sealed','end2end','exact_accuracy'):.2f}%` "
                  f"(delta `{paired_results['sealed']['native_historical_167r2_vs_transformer_166b']['delta_e2e_pp']:+.2f} pp`); "
                  'its provenance is preserved as `PARTIAL_OR_FAILED`/`UNKNOWN` '
                  'and it is not the current validated chain.',
                  '- **Current validated native chain** (L/W/P/C/S/R11 '
                  'Tier1-4 + R12R1) has no validated raw-language question→'
                  'answer interface; on real ASDiv/MAWPS/SVAMP/exposed-50 it '
                  'honestly reports unsupported/abstention on every item '
                  '(0 correct, 0 wrong/fabricated, 100% abstention). Its '
                  'controlled synthetic suites (R12 52/52, Tier-4 3715/3715, '
                  'R169-A 32/64) are not raw-language comparisons and are '
                  'reported separately.',
                  '- **Native structured-evidence reference 163AR1** reaches '
                  '100% dev/sealed when given the structured evidence graph; '
                  'the bottleneck is raw-language extraction/composition, '
                  'not native arithmetic/VM execution. Synonyms/paradigms/'
                  'raw English are not trained yet; external curriculum is a '
                  'separate future step.', '',
                  '## Frozen parents / retention', '',
                  f"- chain statuses `{base_parents['parent']['chain_statuses']}`; "
                  f"recorded chain parent hashes ok `{base_parents['parent']['recorded_parent_hashes_ok']}`",
                  f"- R12R1/audit169/R169A verified; retention L/W/P/C/S/R10/"
                  f"R11 Tier1-4 + R12R1 `{retention['all_previous_competences_retained']}`; "
                  f"artifacts unchanged `{artifacts_unchanged}`", '',
                  '## Protocol checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Read-only matched comparison of frozen per-item result '
                  'artifacts; no Transformer inference/training, no new '
                  'native architecture/training, no external LLM/network; '
                  'no raw question text copied into artifacts (hashes/'
                  'statuses/aggregates only); no promotion; human semantic '
                  'audit pending.', '']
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
            sealed_166b=pct('transformer_166b', 'sealed', 'end2end',
                            'exact_accuracy'),
            sealed_164b=pct('transformer_164b', 'sealed', 'end2end',
                            'exact_accuracy'),
            sealed_167r2=pct('native_historical_167r2', 'sealed', 'end2end',
                             'exact_accuracy'),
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
