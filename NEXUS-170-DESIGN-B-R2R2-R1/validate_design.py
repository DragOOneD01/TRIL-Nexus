"""NEXUS-170-DESIGN-B-R2R2-R1 design validation entry point.

Runs permitted design/synthetic validation through tests/run_schema_conformance.py
and package checks into a fresh run directory. DESIGN ONLY: NOT native adapter
execution, NOT native inference/training/examination, NOT cognitive validation.
Tier 4 native integration and Tier 5 independent cognitive evaluation remain
NOT_RUN. joint_approval=PENDING; native_adapter_authorization=NOT_GRANTED;
native_adapter_implementation=NOT_STARTED; capability_promotion=NONE.

Usage (single line, system Python with jsonschema):
  & 'D:\\Installed Programs\\Python314t\\python.exe' -u -B .\\NEXUS-170-DESIGN-B-R2R2-R1\\validate_design.py --out .\\NEXUS-170-DESIGN-B-R2R2-R1\\runs\\design-validation-v1
"""

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parent
RUNS = PKG / 'runs'
RUNNER = PKG / 'tests' / 'run_schema_conformance.py'
VERSION = 'NEXUS-170-DESIGN-B-R2R2-R1'
R2R1_REVISION = '30bd65984748d0dbd0ba7994a14a82b016361689'
REQUIRED_FILES = [
    'README.md', 'REPORT.md', 'JOINT_CONTRACT_SPECIFICATION.md',
    'JOINT_DECISION_REGISTER.md', 'CONTRACT_RECONCILIATION_MATRIX.json',
    'JOINT_FREEZE_CLARIFICATIONS.md',
    'HISTORICAL_TREE_DIGEST_SPEC.md', 'HISTORICAL_TREE_DIGEST_VECTORS.json',
    'RESOURCE_BUDGET_CONTRACT.md', 'CANONICAL_NUMERIC_CLOSURE_REPORT.md',
    'COGNITIVE_IDENTITY_CONTINUITY_REPORT.md', 'R2R2_REGRESSION_REPORT.md',
    'R2R2_TO_R2R2R1_CHANGELOG.md',
    'R2R1_TO_R2R2_CHANGELOG.md',
    'CANONICAL_SERIALIZATION_SPEC.md', 'CANONICALIZATION_VECTORS.json',
    'CANONICALIZATION_VECTORS_R2R2.json',
    'LIFECYCLE_INTEGRITY_CONTRACT.md', 'IDENTITY_AND_REPLAY_CONTRACT.md',
    'EVIDENCE_ACCOUNTING_CONTRACT.md', 'LEARNER_EPISTEMIC_AUTONOMY.md',
    'EXAMINATION_ISOLATION_CONTRACT.md', 'NATIVE_OPERATION_MAPPING.md',
    'NATIVE_OPERATION_MAPPING.json', 'M1_IMPLEMENTATION_SCOPE.md',
    'M1_ACCEPTANCE_PLAN.md', 'R1R1_TO_R2_CHANGELOG.md',
    'R2_TO_R2R1_CHANGELOG.md', 'INTEGRITY_DEFECT_REPRODUCTION.md',
    'CURRENT_LEARNER_BASELINE.md', 'CURRENT_LEARNER_BASELINE.json',
    'NATIVE_INTEGRATION_BOUNDARIES.md', 'R2R1_REGRESSION_REPORT.md',
    'SNAPSHOT_MANIFEST_REQUIREMENTS.json', 'RENE_JOINT_REVIEW_BRIEF.md',
    'SOURCE_MANIFEST.json',
    'schemas/README.md', 'schemas/common.defs.json',
    'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json',
    'tests/run_schema_conformance.py', 'tests/tril_canonical.py',
    'tests/lifecycle_reference.py', 'tests/resource_reference.py',
    'tests/historical_tree_digest.py',
    'tests/migrate_r1r1_fixtures.py', 'validate_design.py',
    'fixtures/lifecycle_cases.json', 'fixtures/lifecycle_cases_r2r1.json',
    'fixtures/manifest_cases.json', 'fixtures/cognitive_identity_cases.json',
    'fixtures/resource_cases.json',
    'legacy/r1r1/schemas/common.defs.json',
    'legacy/r2/schemas/common.defs.json',
    'legacy/r2r1/CANONICALIZATION_VECTORS.json',
    'legacy/r2r1/tests/tril_canonical.py',
    'legacy/r2r1/schemas/common.defs.json',
] + [f'schemas/ops/{op}.payload.schema.json' for op in
     ['reset', 'teach', 'observe', 'feedback', 'query', 'save', 'reload', 'inspect']]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _design_checks():
    checks = {}
    missing = [rel for rel in REQUIRED_FILES if not (PKG / rel).is_file()]
    checks['required_deliverables_present'] = not missing
    valid_files = sorted((PKG / 'fixtures' / 'valid').glob('*.json'))
    neg_files = sorted((PKG / 'fixtures' / 'negative').glob('*.json'))
    r2r1_valid = sorted((PKG / 'fixtures' / 'r2r1' / 'valid').glob('*.json'))
    r2r1_neg = sorted((PKG / 'fixtures' / 'r2r1' / 'negative').glob('*.json'))
    r2r2_valid = sorted((PKG / 'fixtures' / 'r2r2' / 'valid').glob('*.json'))
    r2r2_neg = sorted((PKG / 'fixtures' / 'r2r2' / 'negative').glob('*.json'))
    legacy_valid = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'valid').glob('*.json'))
    legacy_neg = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'negative').glob('*.json'))
    r2_legacy_valid = sorted((PKG / 'legacy' / 'r2' / 'fixtures' / 'valid').glob('*.json'))
    r2_legacy_neg = sorted((PKG / 'legacy' / 'r2' / 'fixtures' / 'negative').glob('*.json'))
    checks['r2_original_4_positive_8_negative_present'] = bool(
        len(valid_files) == 4 and len(neg_files) == 8)
    checks['r2r1_extra_3_positive_3_negative_present'] = bool(
        len(r2r1_valid) == 3 and len(r2r1_neg) == 3)
    checks['r2r2_extra_1_positive_1_negative_present'] = bool(
        len(r2r2_valid) == 1 and len(r2r2_neg) == 1)
    checks['legacy_r1r1_26_positive_37_negative_present'] = bool(
        len(legacy_valid) == 26 and len(legacy_neg) == 37)
    checks['r2_preserved_4_positive_8_negative_present'] = bool(
        len(r2_legacy_valid) == 4 and len(r2_legacy_neg) == 8)
    manifest = None
    try:
        manifest = json.loads((PKG / 'SOURCE_MANIFEST.json').read_text(encoding='utf-8'))
    except Exception:
        pass
    checks['source_manifest_parses'] = manifest is not None
    if manifest is not None:
        required = {
            'execution_scope': 'DESIGN_ONLY', 'joint_approval': 'PENDING',
            'native_adapter_authorization': 'NOT_GRANTED',
            'native_adapter_implementation': 'NOT_STARTED',
            'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
            'independent_cognitive_evaluation': 'NOT_RUN',
            'historical_mechanisms_modified': 'NONE',
            'capability_promotion': 'NONE',
            'contract_version_proposed': '0.4-proposed-joint-m1',
            'schema_version_proposed': 'tril-educational-interface/0.4-proposed-joint-m1',
            'm1_profile_proposed': 'm1-candidate-r2',
            'primary_tril_baseline_commit': '5334647cba1ce42146328754347ecf628b49901b',
            'local_head_commit': R2R1_REVISION,
            'published_r2r1_revision': R2R1_REVISION,
        }
        checks['source_manifest_status_fields'] = all(
            manifest.get(k) == v for k, v in required.items())
        checks['source_manifest_r1r1_tree_spec'] = bool(
            ((manifest.get('source_revisions') or {}).get('r1r1_parent_package') or {}).get(
                'tree_digest_algorithm') == 'tril-tree-digest-checkout-v1')
        checks['source_manifest_r2r1_published_recorded'] = bool(
            ((manifest.get('source_revisions') or {}).get('r2r1_published_package') or {}).get(
                'published_revision') == R2R1_REVISION)
    else:
        checks['source_manifest_status_fields'] = False
        checks['source_manifest_r1r1_tree_spec'] = False
        checks['source_manifest_r2r1_published_recorded'] = False
    autonomy = PKG / 'LEARNER_EPISTEMIC_AUTONOMY.md'
    parent_autonomy = REPO / 'NEXUS-170-DESIGN-B-R1R1' / 'LEARNER_EPISTEMIC_AUTONOMY.md'
    checks['autonomy_preserved_byte_identical'] = bool(
        autonomy.is_file() and parent_autonomy.is_file()
        and _sha(autonomy) == _sha(parent_autonomy))
    vectors_ok = False
    original_vectors_ok = False
    try:
        vectors = json.loads((PKG / 'CANONICALIZATION_VECTORS.json').read_text(encoding='utf-8'))
        vids = [item.get('id') for item in (vectors.get('vectors') or [])]
        vectors_ok = len(vids) == 28
        original_vectors_ok = all(f'V{i:02d}' in vids for i in range(1, 13))
    except Exception:
        pass
    checks['historical_canonicalization_vectors_28_preserved'] = vectors_ok
    checks['original_canonicalization_vectors_12_preserved'] = original_vectors_ok
    r2r2_vectors_ok = False
    try:
        rv = json.loads((PKG / 'CANONICALIZATION_VECTORS_R2R2.json').read_text(encoding='utf-8'))
        rvids = [item.get('id') for item in (rv.get('vectors') or [])]
        r2r2_vectors_ok = len(rvids) == 14 and all(
            f'V{i:02d}' in rvids for i in range(29, 43))
    except Exception:
        pass
    checks['r2r2_numeric_closure_vectors_14_present'] = r2r2_vectors_ok
    lifecycle_ok = False
    lifecycle_r2r1_ok = False
    manifest_cases_ok = False
    cognitive_ok = False
    resource_ok = False
    historical_vectors_ok = False
    try:
        cases = json.loads((PKG / 'fixtures' / 'lifecycle_cases.json').read_text(encoding='utf-8'))
        case_list = cases.get('cases') or []
        lifecycle_ok = (len(case_list) == 11
                        and [c.get('id') for c in case_list] == [f'L{i:02d}' for i in range(1, 12)])
    except Exception:
        pass
    try:
        cases = json.loads((PKG / 'fixtures' / 'lifecycle_cases_r2r1.json').read_text(encoding='utf-8'))
        ids = [c.get('id') for c in (cases.get('cases') or [])]
        lifecycle_r2r1_ok = all(f'I{i:02d}' in ids for i in range(1, 17)) and all(
            f'S{i:02d}' in ids for i in range(1, 7))
    except Exception:
        pass
    try:
        cases = json.loads((PKG / 'fixtures' / 'manifest_cases.json').read_text(encoding='utf-8'))
        ids = [c.get('id') for c in (cases.get('cases') or [])]
        manifest_cases_ok = all(f'M{i:02d}' in ids for i in range(1, 20))
    except Exception:
        pass
    try:
        cases = json.loads((PKG / 'fixtures' / 'cognitive_identity_cases.json').read_text(encoding='utf-8'))
        ids = [c.get('id') for c in (cases.get('cases') or [])]
        cognitive_ok = all(f'D{i:02d}' in ids for i in range(1, 13))
    except Exception:
        pass
    try:
        cases = json.loads((PKG / 'fixtures' / 'resource_cases.json').read_text(encoding='utf-8'))
        ids = [c.get('id') for c in (cases.get('cases') or [])]
        resource_ok = all(f'R{i:02d}' in ids for i in range(1, 14))
    except Exception:
        pass
    try:
        hv = json.loads((PKG / 'HISTORICAL_TREE_DIGEST_VECTORS.json').read_text(encoding='utf-8'))
        ids = [c.get('id') for c in (hv.get('synthetic_vectors') or [])]
        rids = [c.get('id') for c in (hv.get('rejection_controls') or [])]
        historical_vectors_ok = (all(f'T{i:02d}' in ids for i in range(1, 7))
                                 and len(rids) == 5)
    except Exception:
        pass
    checks['lifecycle_cases_L01_L11_present'] = lifecycle_ok
    checks['identity_replay_I01_I16_and_S01_S06_present'] = lifecycle_r2r1_ok
    checks['manifest_completeness_M01_M19_present'] = manifest_cases_ok
    checks['cognitive_identity_D01_D12_present'] = cognitive_ok
    checks['resource_cases_R01_R13_present'] = resource_ok
    checks['historical_tree_digest_vectors_present'] = historical_vectors_ok
    baseline_ok = False
    try:
        baseline = json.loads((PKG / 'CURRENT_LEARNER_BASELINE.json').read_text(encoding='utf-8'))
        components = baseline.get('components') or {}
        baseline_ok = bool(
            baseline.get('design_version') == VERSION
            and (baseline.get('mandatory_baseline_question') or {}).get(
                'single_existing_native_learner_entry_point_exposes_required_operations') is False
            and all(c in components for c in (
                'L', 'W', 'P', 'C', 'S', 'R11_TIER4', 'R12_R12R1', 'HRL_FRONTIER'))
            and (PKG / 'NATIVE_INTEGRATION_BOUNDARIES.md').is_file())
    except Exception:
        baseline_ok = False
    checks['current_learner_baseline_documented'] = baseline_ok
    snapshot_req_ok = False
    try:
        req = json.loads((PKG / 'SNAPSHOT_MANIFEST_REQUIREMENTS.json').read_text(encoding='utf-8'))
        snapshot_req_ok = bool(
            req.get('required_frozen_artifacts')
            and req.get('persistent_cognitive_component_paths')
            and req.get('required_administrative_artifacts')
            and req.get('optional_artifacts')
            and req.get('evaluator_owned_excluded')
            and req.get('ownership_scope_fields')
            and req.get('state_hash_scope'))
    except Exception:
        snapshot_req_ok = False
    checks['snapshot_manifest_requirements_present'] = snapshot_req_ok
    return {
        'checks': checks,
        'missing_deliverables': missing,
        'fixture_counts': {
            'r2_original_valid': len(valid_files),
            'r2_original_negative': len(neg_files),
            'r2r1_extra_valid': len(r2r1_valid),
            'r2r1_extra_negative': len(r2r1_neg),
            'r2r2_extra_valid': len(r2r2_valid),
            'r2r2_extra_negative': len(r2r2_neg),
            'legacy_valid': len(legacy_valid),
            'legacy_negative': len(legacy_neg),
            'r2_preserved_valid': len(r2_legacy_valid),
            'r2_preserved_negative': len(r2_legacy_neg),
        },
        'counts': {
            'historical_canonical_vectors': 28,
            'r2r2_closure_vectors': 14,
            'lifecycle_original_cases': 11,
            'identity_cases': 16,
            'state_scope_cases': 6,
            'manifest_cases': 19,
            'cognitive_identity_cases': 12,
            'resource_cases': 14,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R2R2-R1/runs')
    if out.exists():
        parser.error(f'run output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'DESIGN_VALIDATION_PARTIAL',
        'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_VALIDATION_PENDING',
        'design_completeness': 'PARTIAL',
        'historical_tree_digest_clarification': 'BLOCKED',
        'historical_digest_reproduction': 'NOT_RUN',
        'git_source_provenance_verification': 'NOT_RUN',
        'checkout_byte_verification': 'NOT_RUN',
        'resource_budget_clarification': 'BLOCKED',
        'resource_accounting_reference_validation': 'NOT_RUN',
        'canonical_numeric_closure': 'NOT_RUN',
        'cognitive_identity_continuity': 'NOT_RUN',
        'integrity_defect_reproduction': 'BLOCKED',
        'canonicalization_validation': 'NOT_RUN',
        'identity_and_replay_reference_validation': 'NOT_RUN',
        'manifest_completeness_reference_validation': 'NOT_RUN',
        'current_learner_baseline_identification': 'NOT_RUN',
        'schema_validation': 'NOT_RUN',
        'historical_regression_validation': 'NOT_RUN',
        'lifecycle_design_validation': 'NOT_RUN',
        'r2r1_published_revision_verification': 'NOT_RUN',
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_adapter_authorization': 'NOT_GRANTED',
        'native_adapter_implementation': 'NOT_STARTED',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
        'validation_scope': (
            'Design/synthetic validation only: R2R2 schema integrity/conformance, '
            'immutable R1R1/R2/R2R1 legacy regression, explicit migrated '
            'counterparts, historical tree-digest/Git provenance/checkout '
            'verification, TRIL-CJ-1 historical V01-V28 + R2R2 closure V29-V42, '
            'preserved L01-L11/I01-I16/S01-S06/M01-M19 plus R2R2 D01-D12 '
            'cognitive identity and R01-R13 resource accounting, R2 defect '
            'reproduction probes, baseline/design/manifest consistency. NOT '
            'native adapter, lifecycle enforcement or cognitive validation; '
            'Tier 4/5 NOT_RUN.'),
    }
    try:
        runner_summary = None
        runner_exit = None
        runner_dir = out / 'schema-conformance'
        if importlib.util.find_spec('jsonschema') is None:
            result.update({
                'status': 'FAIL_MISSING_DEPENDENCY',
                'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_VALIDATION_PENDING',
                'design_completeness': 'BLOCKED',
                'error': ('jsonschema is not importable in this Python; run with '
                          'the verified system Python 3.14 environment.'),
            })
        elif not RUNNER.is_file():
            result.update({'status': 'FAIL_RUNNER_MISSING',
                           'error': f'runner missing: {RUNNER}'})
        else:
            command = [sys.executable, '-u', '-B', str(RUNNER), '--out', str(runner_dir)]
            completed = subprocess.run(command, cwd=str(REPO), capture_output=True,
                                       text=True, timeout=600)
            runner_exit = completed.returncode
            summary_path = runner_dir / 'summary.json'
            if summary_path.is_file():
                runner_summary = json.loads(summary_path.read_text(encoding='utf-8'))
            result.update({
                'runner_command': command,
                'runner_exit_code': runner_exit,
                'runner_stdout_tail': completed.stdout[-8000:],
                'runner_stderr_tail': completed.stderr[-8000:],
                'runner_summary_path': str(summary_path),
                'schema_conformance_summary': runner_summary,
            })
            if runner_summary:
                for field in (
                        'historical_tree_digest_clarification',
                        'historical_digest_reproduction',
                        'git_source_provenance_verification',
                        'checkout_byte_verification',
                        'r2r1_published_revision_verification',
                        'resource_budget_clarification',
                        'resource_accounting_reference_validation',
                        'canonical_numeric_closure',
                        'cognitive_identity_continuity',
                        'integrity_defect_reproduction',
                        'canonicalization_validation',
                        'identity_and_replay_reference_validation',
                        'manifest_completeness_reference_validation',
                        'current_learner_baseline_identification',
                        'schema_validation',
                        'historical_regression_validation',
                        'lifecycle_design_validation'):
                    result[field] = runner_summary.get(field, 'FAIL')
                result['tier_statuses'] = {
                    key: (value or {}).get('status')
                    for key, value in (runner_summary.get('tiers') or {}).items()
                }
        design = _design_checks()
        result['design_checks'] = design['checks']
        result['missing_deliverables'] = design['missing_deliverables']
        result['fixture_file_counts'] = design['fixture_counts']
        result['counts'] = design['counts']
        design_ok = all(design['checks'].values())
        runner_ok = bool(
            runner_summary
            and runner_summary.get('status') == 'SCHEMA_CONFORMANCE_COMPLETE'
            and runner_exit == 0)
        all_ok = design_ok and runner_ok
        result['design_checks_passed'] = design_ok
        result['schema_conformance_passed'] = runner_ok
        if all_ok:
            result.update({
                'status': 'DESIGN_VALIDATION_COMPLETE',
                'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL',
                'design_completeness': 'COMPLETE',
                'schema_validation': 'PASS',
                'lifecycle_design_validation': 'PASS',
            })
        elif runner_summary is not None:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_PARTIAL',
                'design_completeness': 'PARTIAL',
            })
        else:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_VALIDATION_PENDING',
                'design_completeness': 'PARTIAL',
            })
        result['seconds'] = round(time.monotonic() - started, 3)
        _write_json(out / 'summary.json', result)
        print(json.dumps({
            'stage': 'DONE', 'status': result['status'],
            'design_status': result['design_status'],
            'design_completeness': result['design_completeness'],
            'historical_tree_digest_clarification': result[
                'historical_tree_digest_clarification'],
            'historical_digest_reproduction': result[
                'historical_digest_reproduction'],
            'git_source_provenance_verification': result[
                'git_source_provenance_verification'],
            'checkout_byte_verification': result['checkout_byte_verification'],
            'resource_budget_clarification': result['resource_budget_clarification'],
            'resource_accounting_reference_validation': result[
                'resource_accounting_reference_validation'],
            'canonical_numeric_closure': result['canonical_numeric_closure'],
            'cognitive_identity_continuity': result['cognitive_identity_continuity'],
            'schema_validation': result['schema_validation'],
            'historical_regression_validation': result[
                'historical_regression_validation'],
            'lifecycle_design_validation': result['lifecycle_design_validation'],
            'tier_statuses': result.get('tier_statuses'),
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if all_ok else 2
    except Exception:
        result.update({
            'status': 'FAIL',
            'design_status': 'M1_JOINT_CONTRACT_FREEZE_CANDIDATE_PARTIAL',
            'design_completeness': 'BLOCKED',
            'historical_tree_digest_clarification': 'BLOCKED',
            'historical_digest_reproduction': 'FAIL',
            'git_source_provenance_verification': 'FAIL',
            'checkout_byte_verification': 'FAIL',
            'resource_budget_clarification': 'BLOCKED',
            'resource_accounting_reference_validation': 'FAIL',
            'canonical_numeric_closure': 'FAIL',
            'cognitive_identity_continuity': 'FAIL',
            'integrity_defect_reproduction': 'BLOCKED',
            'canonicalization_validation': 'FAIL',
            'identity_and_replay_reference_validation': 'FAIL',
            'manifest_completeness_reference_validation': 'FAIL',
            'current_learner_baseline_identification': 'BLOCKED',
            'schema_validation': 'FAIL',
            'historical_regression_validation': 'FAIL',
            'lifecycle_design_validation': 'FAIL',
            'error': traceback.format_exc(),
            'seconds': round(time.monotonic() - started, 3),
        })
        path = out / 'summary.json'
        if path.exists():
            path = out / 'error-summary.json'
        _write_json(path, result)
        print(json.dumps({'stage': 'ERROR', 'detail': traceback.format_exc()},
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
