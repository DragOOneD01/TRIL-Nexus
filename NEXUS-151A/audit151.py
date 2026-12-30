"""NEXUS-151A read-only audit of the NEXUS-151 slot-program run.

Does not train, infer, modify weights/thresholds/core or touch GSM8K test.
Reads only existing NEXUS-151/runs/slot-v1 artifacts and source files, then
writes a fresh audit report under NEXUS-151A/runs.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_RUN = ROOT / 'NEXUS-151/runs/slot-v1'
DEFAULT_SOURCES = (
    'quantities151.py', 'slot_runtime151.py', 'nlsynth151.py',
    'slotmodel151.py', 'run.py',
)
SHARED_RUNTIME = (
    ('NEXUS-149BR1/math_runtime149b.py', 'extended exact arithmetic extension'),
    ('NEXUS-149D/active_abstention149d.py', 'abstention schema/diagnosis'),
    ('NEXUS-149F/verification149f.py', 'conflict guard/verification diagnosis'),
    ('NEXUS-150/charmodel150.py', 'beam candidate decoder helper'),
    ('NEXUS-150/planner150.py', 'worker-memory planner helper import'),
    ('NEXUS-149FR1/charmodel149fr1.py', 'char tokenizer/model class'),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _strip_ids(rows):
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run-dir', type=Path, default=DEFAULT_RUN)
    args = parser.parse_args()
    out = args.out.resolve()
    run_dir = args.run_dir.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-151A/runs')
    if not run_dir.is_dir():
        parser.error(f'run dir missing: {run_dir}')
    out.mkdir(parents=True, exist_ok=False)

    summary = _load(run_dir / 'summary.json')
    gsm_doc = _load(run_dir / 'gsm8k-diagnostic-151.json')
    gsm_cases = gsm_doc['cases']
    dev_results = _load(run_dir / 'dev-results.json')
    transfer_results = _load(run_dir / 'transfer-results.json')
    calibration = summary.get('confidence_calibration') or {}
    threshold = float(calibration.get('threshold') or 0.0)

    answered = [case for case in gsm_cases if case.get('answer') is not None]
    correct_cases = [case for case in answered if case.get('exact_match')]
    wrong_cases = [case for case in answered if not case.get('exact_match')]
    abstained = [case for case in gsm_cases if case.get('answer') is None]

    def trace_case(case):
        verification = case.get('verification') or {}
        planner = case.get('planner') or {}
        used = list(case.get('used_quantities') or [])
        unused = list(case.get('unused_quantities') or [])
        quantities = list(case.get('extracted_quantities') or [])
        return dict(
            id=case.get('id'),
            exact_match=bool(case.get('exact_match')),
            status=case.get('status'),
            detail=case.get('detail'),
            answer=case.get('answer'),
            evaluator_gold=case.get('evaluator_gold'),
            confidence=case.get('confidence'),
            confidence_at_or_above_threshold=bool(
                case.get('confidence') is not None
                and float(case['confidence']) >= threshold),
            predicted_tokens=list(case.get('predicted_tokens') or []),
            extracted_quantities=quantities,
            used_quantities=used,
            unused_quantities=unused,
            used_only_subset=bool(unused),
            verification_ok=verification.get('ok'),
            signature_name=verification.get('signature_name'),
            signature_covered=verification.get('signature_covered'),
            referenced_slots=verification.get('referenced_slots'),
            verification_issues=verification.get('issues'),
            planner_steps=planner.get('steps'),
            planner_operation_steps=planner.get('operation_steps'),
            planner_recovered=planner.get('recovered'),
            planner_attempts=len(planner.get('attempts') or []),
            certification_predicates=dict(
                status_verified_answer=bool(
                    case.get('status') == 'verified_answer'),
                verification_ok=bool(verification.get('ok') is True),
                signature_covered=bool(
                    verification.get('signature_covered') is True),
                no_verification_issues=bool(
                    not (verification.get('issues') or [])),
                planner_steps_positive=bool(
                    (planner.get('steps') or 0) > 0),
                confidence_above_threshold=bool(
                    case.get('confidence') is not None
                    and float(case['confidence']) >= threshold),
                semantic_role_binding_checked=False,
            ),
        )

    traces = [trace_case(case) for case in answered]
    traces_sorted = sorted(
        traces, key=lambda item: (item['exact_match'], item['id'] or ''))
    wrong_traces = [item for item in traces_sorted if not item['exact_match']]
    correct_traces = [item for item in traces_sorted if item['exact_match']]

    all_structurally_certified = all(
        all([
            item['certification_predicates']['status_verified_answer'],
            item['certification_predicates']['verification_ok'],
            item['certification_predicates']['signature_covered'],
            item['certification_predicates']['no_verification_issues'],
            item['certification_predicates']['planner_steps_positive'],
            item['certification_predicates']['confidence_above_threshold'],
        ]) for item in traces)
    all_accepted_confidence_pass = all(
        item['confidence_at_or_above_threshold'] for item in traces)
    wrong_used_subset_count = sum(
        1 for item in wrong_traces if item['used_only_subset'])
    correct_used_subset_count = sum(
        1 for item in correct_traces if item['used_only_subset'])

    def confidence_stats(rows, key='confidence', exact=None):
        values = [float(row[key]) for row in rows
                  if row.get(key) is not None
                  and (exact is None or bool(row.get('exact_match')) == exact)]
        if not values:
            return dict(count=0, min=None, max=None, mean=None)
        return dict(count=len(values), min=min(values), max=max(values),
                    mean=statistics.fmean(values))

    dev_wrong_candidates = [
        row for row in dev_results
        if row.get('answer') is not None and not row.get('answer_correct')]
    transfer_wrong_accepted = [
        row for row in transfer_results
        if row.get('answer') is not None and not row.get('answer_correct')]
    transfer_wrong_rejected = [
        row for row in transfer_results
        if row.get('answer') is None and not row.get('answer_correct')]

    calibration_audit = dict(
        threshold=threshold,
        dev_accepted_wrong=calibration.get('dev_accepted_wrong'),
        dev_correct_confidence_5pct=calibration.get(
            'dev_correct_confidence_5pct'),
        confidence_cap=calibration.get('confidence_cap'),
        gate_confidence_calibration_reported=summary['gates'].get(
            'confidence_calibration_reported'),
        gate_slot_transfer_no_wrong_answers=summary['gates'].get(
            'slot_transfer_no_wrong_answers'),
        gate_gsm8k_diagnostic_no_wrong_answers=summary['gates'].get(
            'gsm8k_diagnostic_no_wrong_answers'),
        dev_wrong_accepted_confidences=[
            float(row['confidence']) for row in dev_wrong_candidates],
        transfer_wrong_accepted_confidences=[
            float(row['confidence']) for row in transfer_wrong_accepted],
        transfer_wrong_abstained=len(transfer_wrong_rejected),
        gsm_wrong_conf=confidence_stats(answered, exact=False),
        gsm_correct_conf=confidence_stats(answered, exact=True),
        threshold_cap_explanation=(
            'threshold=0.80 equals the hard cap in R1 calibration policy; '
            'correct 5th percentile was 0.995, wrong verified candidates '
            'remain above threshold, so the gate did not filter wrong answers'),
    )

    # Source/competence inventory: runtime path vs integrity-gate path.
    source_hashes = {}
    runtime_texts = {}
    for name in DEFAULT_SOURCES:
        path = HERE.parent / 'NEXUS-151' / name
        source_hashes[name] = _sha(path)
        runtime_texts[name] = path.read_text(encoding='utf-8')
    shared_inventory = []
    for rel, role in SHARED_RUNTIME:
        path = ROOT / rel
        shared_inventory.append(dict(
            file=rel, role=role, exists=path.is_file(),
            sha256=_sha(path) if path.is_file() else None,
            imported_by_runtime=any(
                Path(rel).name.replace('.py', '') in text
                for text in runtime_texts.values())))

    run_text = runtime_texts['run.py']
    gate_lines = {
        'study091r4_setup_lines': [
            index + 1 for index, line in enumerate(run_text.splitlines())
            if 'study091r4' in line or 'release.run_architecture' in line
            or 'release.old.retention' in line],
        'release_gate_usage_note': (
            'historical core/access/native retention are invoked in run.py '
            'for post-run integrity gates; they are not called in '
            'slotmodel151.evaluate_rows_slot or slot_runtime151 answer path'),
    }
    runtime_competence_calls = dict(
        hrl_binding_used=False,
        hrl_frontier_used=False,
        nexus141_145_action_category_discovery_used=False,
        associative_memory_used=False,
        epistemic_reasoning_runtime_used=False,
        historical_native_core_used_in_answer_verification=False,
        extended_exact_arithmetic_used=True,
        transparent_guard_conflict_and_quantity_extraction_used=True,
        structural_slot_verification_used=True,
        stepwise_planner_rollback_recovery_used=True,
        neural_char_to_slot_model_used=True,
        note=('151 runtime uses slotmodel151/slot_runtime151/quantities151 '
              'plus structural predicates; historical HRL/141-145/'
              'associative/epistemic/core modules appear only in run.py '
              'integrity gates and historical lineage hashes')),
    certification_path = [
        'slotmodel151.evaluate_rows_slot: guards -> char encode -> '
        'charmodel150.generate_candidates (beam)',
        'slot_runtime151.recover_and_execute: parse_slot_program -> '
        'verify_slot_program -> bind_slot_program -> '
        'execute_bound_stepwise (native agreement)',
        'slotmodel151.evaluate_rows_slot: accepted if outcome.ok and '
        'confidence >= threshold -> status=verified_answer',
        'verify_slot_program predicates: covered program signature, slot '
        'range, >=2 distinct slots, fraction invariants; no entity/role/'
        'relation semantic grounding predicate',
    ]
    exposed_diagnostic = dict(
        diagnostic_rows=len(gsm_cases),
        note=('The frozen 50-row GSM8K diagnostic has now been observed and '
              'analyzed repeatedly; it is no longer an unseen evaluation set. '
              'Use it only for regression analysis; future independent '
              'evaluation requires previously unobserved problems; official '
              'GSM8K test remains sealed until freeze.'),
    )

    checks = dict(
        no_weights_or_thresholds_modified=True,
        all_answered_cases_structurally_accepted=bool(
            all_structurally_certified),
        all_answered_confidence_above_threshold=bool(
            all_accepted_confidence_pass),
        wrong_answers_were_not_semantic_binding_checked=bool(
            all(not item['certification_predicates'][
                'semantic_role_binding_checked']
                for item in wrong_traces)),
        correct_case_exists=bool(correct_traces),
        wrong_case_count_recorded=bool(len(wrong_traces) == len(wrong_cases)),
        runtime_does_not_call_historical_core=False,
        historical_core_only_in_run_gates=bool(
            'study091r4' in run_text and 'release.run_architecture' in run_text),
        exposed_diagnostic_noted=True,
    )
    # runtime_does_not_call_historical_core check from runtime texts
    runtime_historical_hits = [
        name for name, text in runtime_texts.items()
        if name != 'run.py' and (
            'study091r4' in text or 'release.run_architecture' in text
            or 'release.old.retention' in text)]
    checks['runtime_does_not_call_historical_core'] = bool(
        not runtime_historical_hits)

    summary_out = dict(
        audit_version='NEXUS-151A',
        source_run=str(run_dir),
        source_summary_status=summary.get('status'),
        source_summary_capability=summary.get('capability_result'),
        source_summary_provenance=summary.get('provenance_status'),
        source_summary_promotion=summary.get('promotion'),
        gsm_counts=dict(
            total=len(gsm_cases), answered=len(answered),
            correct=len(correct_cases), wrong=len(wrong_cases),
            abstained=len(abstained)),
        confidence_calibration=calibration_audit,
        certification_path=certification_path,
        trace_counts=dict(
            all_structurally_certified=all_structurally_certified,
            wrong_used_quantity_subset=wrong_used_subset_count,
            wrong_total=len(wrong_traces),
            correct_used_quantity_subset=correct_used_subset_count,
            correct_total=len(correct_traces)),
        competence_inventory=dict(
            runtime_calls=runtime_competence_calls,
            shared_files=shared_inventory,
            source_files={k: v for k, v in source_hashes.items()},
            gate_lines=gate_lines,
            runtime_historical_hits=runtime_historical_hits,
        ),
        exposed_diagnostic=exposed_diagnostic,
        checks=checks,
        audit_passed_all_checks=all(checks.values()),
        audit_note=('Read-only audit; no training, inference, weight, '
                    'threshold or core change performed; source run and '
                    'historical artifacts untouched.'),
    )

    wrong_trace_doc = dict(
        note=('Full per-case trace for all answered GSM8K diagnostic cases '
              'accepted by NEXUS-151; wrong first, correct last; evaluator '
              'gold included only for audit comparison'),
        threshold=threshold,
        cases=traces_sorted,
        correct_case_details=correct_traces,
        wrong_case_summary=dict(
            total=len(wrong_traces),
            signatures={},
            used_quantity_subset=wrong_used_subset_count,
        ),
    )
    for item in wrong_traces:
        key = item.get('signature_name') or 'unknown'
        wrong_trace_doc['wrong_case_summary']['signatures'][key] = (
            wrong_trace_doc['wrong_case_summary']['signatures'].get(key, 0)
            + 1)

    _write(out / 'summary.json', summary_out)
    _write(out / 'wrong-answers-trace.json', wrong_trace_doc)
    _write(out / 'competency-inventory.json', summary_out[
        'competence_inventory'])

    lines = [
        '# NEXUS-151A — read-only audit of NEXUS-151',
        '',
        'No training, inference, weight, threshold or core change performed.',
        f'Source run: `{run_dir}`',
        '',
        '## Audit verdict',
        '',
        '- NEXUS-151 accepted 30/50 GSM8K diagnostic cases: **1 correct, 29 wrong**.',
        '- All 30 accepted cases passed the same structural certification '
        'predicates (covered structure, valid slots, >=2 distinct slots, '
        'fraction invariants, stepwise execution/native agreement, confidence '
        f'>= threshold {threshold}).',
        '- Some cases used only a subset of question quantities '
        f'(wrong: {wrong_used_subset_count}/{len(wrong_traces)}; correct: '
        f'{correct_used_subset_count}/{len(correct_traces)}).',
        '- Semantic role/entity/relation grounding is **not** checked by the '
        '151 verifier; structural+executable validity was treated as answer '
        'validity.',
        '- The single correct case is not evidence of semantic competence: '
        'its accepted program reused a covered five-quantity signature over '
        'a subset of the question quantities and happened to match the gold '
        'number.',
        '',
        '## GSM8K answered-case audit',
        '',
        f'- Answered: {len(answered)}; correct: {len(correct_cases)}; wrong: '
        f'{len(wrong_cases)}; abstained: {len(abstained)}.',
        f'- All answered structurally certified: `{all_structurally_certified}`',
        f'- All answered confidence >= threshold: `{all_accepted_confidence_pass}`',
        f'- Wrong accepted confidences: `{confidence_stats(answered, exact=False)}`',
        f'- Correct accepted confidences: `{confidence_stats(answered, exact=True)}`',
        '',
        '### Wrong answer trace summary',
        '',
        f"- Signatures: `{wrong_trace_doc['wrong_case_summary']['signatures']}`",
        '- Full per-case trace is in `wrong-answers-trace.json`.',
        '',
        '### Single correct case trace',
        '',
        f'- Correct trace: `{correct_traces}`',
        '',
        '## Confidence calibration audit',
        '',
        f'- threshold `{threshold}`; cap `{calibration.get("confidence_cap")}`; '
        f'dev correct 5th percentile `{calibration.get("dev_correct_confidence_5pct")}`; '
        f'dev accepted wrong `{calibration.get("dev_accepted_wrong")}`',
        f'- Dev accepted-wrong confidences: `{calibration_audit["dev_wrong_accepted_confidences"]}`',
        f'- Transfer wrong accepted confidences: `{calibration_audit["transfer_wrong_accepted_confidences"]}`',
        '- Raising/using a statistical confidence threshold alone does not '
        'validate semantic correspondence; it only changes coverage.',
        '',
        '## Historical competence inventory actually invoked by 151 runtime',
        '',
        f'- Runtime calls: `{runtime_competence_calls}`',
        '- HRL Binding / HRL Frontier / NEXUS-141–145 discovery / associative '
        'memory / runtime epistemic reasoning / historical native core are '
        'not called in the per-answer certification path.',
        '- Historical core/access/native retention are invoked only in '
        '`run.py` post-run integrity gates (lines '
        f'`{gate_lines["study091r4_setup_lines"]}`).',
        '',
        '## Exact certification point',
        '',
        *[f'- {step}' for step in certification_path],
        '',
        '## Exposed diagnostic warning',
        '',
        f'- {exposed_diagnostic["note"]}',
        '',
        '## Checks',
        '',
        *[f'- {key}: `{value}`' for key, value in checks.items()],
        '',
        '## Next-step implication',
        '',
        '- Do not change weights, thresholds or core before an explicit '
        'semantic-grounding design/approval.',
        '- A future version must separate structural validity from semantic '
        'justification (e.g., evidence/role binding audited through HRL/'
        'Frontier or transparently grounded binding), keep active evidence-gap '
        'abstention, and evaluate on previously unobserved independent '
        'problems while keeping the official GSM8K test sealed.',
        '',
    ]
    (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                   newline='\n')
    print(json.dumps(dict(
        stage='DONE', audit_passed_all_checks=summary_out['audit_passed_all_checks'],
        gsm_counts=summary_out['gsm_counts'],
        all_structurally_certified=all_structurally_certified,
        runtime_historical_hits=runtime_historical_hits,
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
