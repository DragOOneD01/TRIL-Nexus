"""NEXUS-170-DESIGN-B-R2R1 design validation entry point.

Runs the permitted design validation suite through tests/run_schema_conformance.py
and package checks into a fresh run directory. Design/synthetic validation only:
NOT native adapter execution, NOT native inference/training/examination, NOT
cognitive validation. Tier 4 native integration and Tier 5 independent
cognitive evaluation remain NOT_RUN. `joint_approval=PENDING`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.

Usage (single line, system Python with jsonschema available):
  & 'D:\\Installed Programs\\Python314t\\python.exe' -u -B .\\NEXUS-170-DESIGN-B-R2R1\\validate_design.py --out .\\NEXUS-170-DESIGN-B-R2R1\\runs\\design-validation-v1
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
VERSION = 'NEXUS-170-DESIGN-B-R2R1'
REQUIRED_FILES = [
    'README.md', 'REPORT.md', 'JOINT_CONTRACT_SPECIFICATION.md',
    'JOINT_DECISION_REGISTER.md', 'CONTRACT_RECONCILIATION_MATRIX.json',
    'CANONICAL_SERIALIZATION_SPEC.md', 'CANONICALIZATION_VECTORS.json',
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
    'tests/lifecycle_reference.py',
    'tests/migrate_r1r1_fixtures.py', 'validate_design.py',
    'fixtures/lifecycle_cases.json', 'fixtures/lifecycle_cases_r2r1.json',
    'fixtures/manifest_cases.json',
    'legacy/r1r1/schemas/common.defs.json',
    'legacy/r2/schemas/common.defs.json',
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
    legacy_valid = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'valid').glob('*.json'))
    legacy_neg = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'negative').glob('*.json'))
    r2_legacy_valid = sorted((PKG / 'legacy' / 'r2' / 'fixtures' / 'valid').glob('*.json'))
    r2_legacy_neg = sorted((PKG / 'legacy' / 'r2' / 'fixtures' / 'negative').glob('*.json'))
    checks['r2_original_4_positive_8_negative_present'] = bool(
        len(valid_files) == 4 and len(neg_files) == 8)
    checks['r2r1_extra_schema_fixtures_present'] = bool(
        len(r2r1_valid) == 3 and len(r2r1_neg) == 3)
    checks['legacy_26_positive_37_negative_present'] = bool(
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
            'native_adapter_implementation': 'NOT_STARTED',
            'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
            'independent_cognitive_evaluation': 'NOT_RUN',
            'historical_mechanisms_modified': 'NONE',
            'capability_promotion': 'NONE',
            'contract_version_proposed': '0.4-proposed-joint-m1',
            'schema_version_proposed': 'tril-educational-interface/0.4-proposed-joint-m1',
            'm1_profile_proposed': 'm1-candidate-r2',
            'primary_tril_baseline_commit': '5334647cba1ce42146328754347ecf628b49901b',
            'local_head_commit': '9b74b619d528dd175b4a8c35fbeb61341778d650',
        }
        checks['source_manifest_status_fields'] = all(
            manifest.get(k) == v for k, v in required.items())
    else:
        checks['source_manifest_status_fields'] = False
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
    checks['canonicalization_vectors_28_present'] = vectors_ok
    checks['original_canonicalization_vectors_12_preserved'] = original_vectors_ok
    lifecycle_ok = False
    lifecycle_r2r1_ok = False
    manifest_cases_ok = False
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
    checks['lifecycle_cases_L01_L11_present'] = lifecycle_ok
    checks['identity_replay_cases_I01_I16_and_S01_S06_present'] = lifecycle_r2r1_ok
    checks['manifest_completeness_cases_M01_M19_present'] = manifest_cases_ok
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
            and req.get('evaluator_owned_excluded'))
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
            'legacy_valid': len(legacy_valid),
            'legacy_negative': len(legacy_neg),
            'r2_preserved_valid': len(r2_legacy_valid),
            'r2_preserved_negative': len(r2_legacy_neg),
        },
        'canonical_vectors': 28,
        'original_canonical_vectors': 12,
        'lifecycle_original_cases': 11,
        'identity_cases': 16,
        'state_scope_cases': 6,
        'manifest_cases': 19,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R2R1/runs')
    if out.exists():
        parser.error(f'run output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'DESIGN_VALIDATION_PARTIAL',
        'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_VALIDATION_PENDING',
        'design_completeness': 'PARTIAL',
        'integrity_defect_reproduction': 'BLOCKED',
        'canonicalization_validation': 'NOT_RUN',
        'identity_and_replay_reference_validation': 'NOT_RUN',
        'manifest_completeness_reference_validation': 'NOT_RUN',
        'current_learner_baseline_identification': 'NOT_RUN',
        'schema_validation': 'NOT_RUN',
        'historical_regression_validation': 'NOT_RUN',
        'lifecycle_design_validation': 'NOT_RUN',
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_adapter_implementation': 'NOT_STARTED',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
        'validation_scope': (
            'Design/synthetic validation only: schema integrity/conformance, '
            'immutable R1R1 and R2 legacy regression, explicit migrated '
            'counterparts, TRIL-CJ-1 vectors V01-V28, preserved L01-L11 plus '
            'strict R2R1 identity/replay/state-scope and manifest-completeness '
            'reference cases, R2 defect reproduction probes, learner baseline '
            'and design/manifest consistency. NOT native adapter, lifecycle '
            'enforcement or cognitive validation; Tier 4/5 NOT_RUN.'),
    }
    try:
        runner_summary = None
        runner_exit = None
        runner_dir = out / 'schema-conformance'
        if importlib.util.find_spec('jsonschema') is None:
            result.update({
                'status': 'FAIL_MISSING_DEPENDENCY',
                'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_VALIDATION_PENDING',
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
        result['counts'] = {
            'canonical_vectors': design['canonical_vectors'],
            'original_canonical_vectors': design['original_canonical_vectors'],
            'lifecycle_original_cases': design['lifecycle_original_cases'],
            'identity_cases': design['identity_cases'],
            'state_scope_cases': design['state_scope_cases'],
            'manifest_cases': design['manifest_cases'],
        }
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
                'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW',
                'design_completeness': 'COMPLETE',
                'schema_validation': 'PASS',
                'lifecycle_design_validation': 'PASS',
            })
        elif runner_summary is not None:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_PARTIAL',
                'design_completeness': 'PARTIAL',
            })
        else:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_VALIDATION_PENDING',
                'design_completeness': 'PARTIAL',
            })
        result['seconds'] = round(time.monotonic() - started, 3)
        _write_json(out / 'summary.json', result)
        print(json.dumps({
            'stage': 'DONE', 'status': result['status'],
            'design_status': result['design_status'],
            'design_completeness': result['design_completeness'],
            'integrity_defect_reproduction': result['integrity_defect_reproduction'],
            'canonicalization_validation': result['canonicalization_validation'],
            'identity_and_replay_reference_validation': result[
                'identity_and_replay_reference_validation'],
            'manifest_completeness_reference_validation': result[
                'manifest_completeness_reference_validation'],
            'current_learner_baseline_identification': result[
                'current_learner_baseline_identification'],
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
            'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_PARTIAL',
            'design_completeness': 'BLOCKED',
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
