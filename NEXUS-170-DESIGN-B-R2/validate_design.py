"""NEXUS-170-DESIGN-B-R2 design validation entry point.

Runs the permitted design validation suite through tests/run_schema_conformance.py
and package checks into a fresh run directory. Design/synthetic validation only:
NOT native adapter execution, NOT native inference/training/examination, NOT
cognitive validation. Tier 4 native integration and Tier 5 independent
cognitive evaluation remain NOT_RUN. `joint_approval=PENDING`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.

Usage (single line, system Python with jsonschema available):
  & 'D:\\Installed Programs\\Python314t\\python.exe' -u -B .\\NEXUS-170-DESIGN-B-R2\\validate_design.py --out .\\NEXUS-170-DESIGN-B-R2\\runs\\design-validation-v1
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
VERSION = 'NEXUS-170-DESIGN-B-R2'
REQUIRED_FILES = [
    'README.md', 'REPORT.md', 'JOINT_CONTRACT_SPECIFICATION.md',
    'JOINT_DECISION_REGISTER.md', 'CONTRACT_RECONCILIATION_MATRIX.json',
    'CANONICAL_SERIALIZATION_SPEC.md', 'CANONICALIZATION_VECTORS.json',
    'LIFECYCLE_INTEGRITY_CONTRACT.md', 'IDENTITY_AND_REPLAY_CONTRACT.md',
    'EVIDENCE_ACCOUNTING_CONTRACT.md', 'LEARNER_EPISTEMIC_AUTONOMY.md',
    'EXAMINATION_ISOLATION_CONTRACT.md', 'NATIVE_OPERATION_MAPPING.md',
    'NATIVE_OPERATION_MAPPING.json', 'M1_IMPLEMENTATION_SCOPE.md',
    'M1_ACCEPTANCE_PLAN.md', 'R1R1_TO_R2_CHANGELOG.md',
    'RENE_JOINT_REVIEW_BRIEF.md', 'SOURCE_MANIFEST.json',
    'schemas/README.md', 'schemas/common.defs.json',
    'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json',
    'tests/run_schema_conformance.py', 'tests/tril_canonical.py',
    'tests/migrate_r1r1_fixtures.py', 'validate_design.py',
    'fixtures/lifecycle_cases.json',
    'legacy/r1r1/schemas/common.defs.json',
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
    legacy_valid = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'valid').glob('*.json'))
    legacy_neg = sorted((PKG / 'legacy' / 'r1r1' / 'fixtures' / 'negative').glob('*.json'))
    checks['r2_own_fixtures_present'] = bool(valid_files and neg_files)
    checks['legacy_26_positive_37_negative_present'] = bool(
        len(legacy_valid) == 26 and len(legacy_neg) == 37)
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
    lifecycle_ok = False
    try:
        vectors = json.loads((PKG / 'CANONICALIZATION_VECTORS.json').read_text(encoding='utf-8'))
        vectors_ok = len(vectors.get('vectors') or []) == 12
    except Exception:
        pass
    try:
        cases = json.loads((PKG / 'fixtures' / 'lifecycle_cases.json').read_text(encoding='utf-8'))
        lifecycle_ok = len(cases.get('cases') or []) == 11
    except Exception:
        pass
    checks['canonicalization_vectors_present'] = vectors_ok
    checks['lifecycle_cases_present'] = lifecycle_ok
    return {
        'checks': checks,
        'missing_deliverables': missing,
        'fixture_counts': {
            'r2_valid': len(valid_files), 'r2_negative': len(neg_files),
            'legacy_valid': len(legacy_valid), 'legacy_negative': len(legacy_neg),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R2/runs')
    if out.exists():
        parser.error(f'run output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'DESIGN_VALIDATION_PARTIAL',
        'design_status': 'M1_JOINT_CONTRACT_VALIDATION_PENDING',
        'design_completeness': 'PARTIAL',
        'schema_validation': 'NOT_RUN',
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
            'immutable R1R1 legacy regression, explicit migrated counterparts, '
            'TRIL-CJ-1 vectors, synthetic test-only lifecycle reference cases, '
            'design/manifest consistency. NOT native adapter, lifecycle or '
            'cognitive validation; Tier 4/5 NOT_RUN.'),
    }
    try:
        runner_summary = None
        runner_exit = None
        runner_dir = out / 'schema-conformance'
        if importlib.util.find_spec('jsonschema') is None:
            result.update({
                'status': 'FAIL_MISSING_DEPENDENCY',
                'design_status': 'M1_JOINT_CONTRACT_VALIDATION_PENDING',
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
                result['schema_validation'] = runner_summary.get('schema_validation', 'FAIL')
                result['lifecycle_design_validation'] = runner_summary.get(
                    'lifecycle_design_validation', 'FAIL')
                result['tier_statuses'] = {
                    key: (value or {}).get('status')
                    for key, value in (runner_summary.get('tiers') or {}).items()
                }
        design = _design_checks()
        result['design_checks'] = design['checks']
        result['missing_deliverables'] = design['missing_deliverables']
        result['fixture_file_counts'] = design['fixture_counts']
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
                'design_status': 'M1_JOINT_CONTRACT_FINALIZATION_CANDIDATE_READY_FOR_REVIEW',
                'design_completeness': 'COMPLETE',
                'schema_validation': 'PASS',
                'lifecycle_design_validation': 'PASS',
            })
        elif runner_summary is not None:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_JOINT_CONTRACT_REMEDIATION_PARTIAL',
                'design_completeness': 'PARTIAL',
            })
        else:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'M1_JOINT_CONTRACT_VALIDATION_PENDING',
                'design_completeness': 'PARTIAL',
            })
        result['seconds'] = round(time.monotonic() - started, 3)
        _write_json(out / 'summary.json', result)
        print(json.dumps({
            'stage': 'DONE', 'status': result['status'],
            'design_status': result['design_status'],
            'design_completeness': result['design_completeness'],
            'schema_validation': result['schema_validation'],
            'lifecycle_design_validation': result['lifecycle_design_validation'],
            'tier_statuses': result.get('tier_statuses'),
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if all_ok else 2
    except Exception:
        result.update({
            'status': 'FAIL', 'design_status': 'M1_JOINT_CONTRACT_REMEDIATION_PARTIAL',
            'design_completeness': 'BLOCKED', 'error': traceback.format_exc(),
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
