"""NEXUS-170-DESIGN-B-R1R1 design validation entry point.

Validator-remediation child of NEXUS-170-DESIGN-B-R1. Runs the permitted
validation suite (Tier 1 schema integrity with explicit executable entry-point
identity accounting and validator regressions, Tier 2 message conformance via
synthetic fixtures, Tier 3 contract consistency with normalized fairness
matching, and parent defect reproduction) through tests/run_schema_conformance.py
in the same Python process environment. Tier 4 lifecycle integrity and Tier 5
native cognitive evaluation remain NOT_RUN. No native learner, production
adapter, training, inference, examination or frozen artifact is executed or
modified.

Usage (one line):
  python -u -B NEXUS-170-DESIGN-B-R1R1/validate_design.py --out NEXUS-170-DESIGN-B-R1R1/runs/design-validation-v1
"""

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parent
RUNS_DIR = PKG / 'runs'
RUNNER = PKG / 'tests' / 'run_schema_conformance.py'
VERSION = 'NEXUS-170-DESIGN-B-R1R1'
REQUIRED_DELIVERABLES = [
    'README.md', 'REPORT.md', 'SOURCE_MANIFEST.json',
    'JOINT_CONTRACT_PROPOSAL.md', 'LEARNER_EPISTEMIC_AUTONOMY.md',
    'FIELD_RECONCILIATION_MATRIX.md', 'field_reconciliation_matrix.json',
    'COGNITIVE_RESPONSIBILITY_MATRIX.md', 'LEARNER_STATE_CONTRACT.md',
    'EVIDENCE_AND_COMMITMENT_CONTRACT.md', 'EXAMINATION_ISOLATION_CONTRACT.md',
    'EXPERIMENTAL_FAIRNESS_CONTRACT.md', 'STATUS_COMPATIBILITY_MATRIX.md',
    'MINIMAL_NATIVE_CONFORMANCE_PLAN.md', 'NATIVE_IMPLEMENTATION_GAPS.md',
    'JOINT_REVIEW_QUESTIONS.md', 'CHANGELOG_FROM_DESIGN_B.md',
    'REMEDIATION_TRACEABILITY_MATRIX.md',
    'schemas/common.defs.json', 'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json', 'schemas/README.md',
    'tests/run_schema_conformance.py', 'validate_design.py',
] + [f'schemas/ops/{op}.payload.schema.json' for op in
     ['reset', 'teach', 'observe', 'feedback', 'query', 'save', 'reload', 'inspect']]


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _design_checks():
    checks = {}
    missing = [rel for rel in REQUIRED_DELIVERABLES if not (PKG / rel).is_file()]
    checks['required_deliverables_present'] = not missing
    checks['fixtures_valid_directory_Present'] = (PKG / 'fixtures' / 'valid').is_dir()
    checks['fixtures_negative_directory_present'] = (PKG / 'fixtures' / 'negative').is_dir()
    valid_files = sorted((PKG / 'fixtures' / 'valid').glob('*.json')) \
        if (PKG / 'fixtures' / 'valid').is_dir() else []
    negative_files = sorted((PKG / 'fixtures' / 'negative').glob('*.json')) \
        if (PKG / 'fixtures' / 'negative').is_dir() else []
    checks['positive_and_negative_fixtures_present'] = bool(valid_files and negative_files)

    manifest = None
    manifest_error = None
    try:
        manifest = json.loads((PKG / 'SOURCE_MANIFEST.json').read_text(encoding='utf-8'))
    except Exception as exc:
        manifest_error = repr(exc)
    checks['source_manifest_parses'] = manifest is not None
    if manifest is not None:
        required_status = {
            'execution_scope': 'DESIGN_ONLY',
            'joint_approval': 'PENDING',
            'native_conformance': 'NOT_RUN',
            'cognitive_evaluation': 'NOT_RUN',
            'training_calls': 0,
            'inference_calls': 0,
            'promotion': 'NONE',
        }
        checks['source_manifest_mandatory_status_fields'] = all(
            manifest.get(key) == value for key, value in required_status.items())
        native_files = ((manifest.get('source_revisions') or {})
                        .get('native_references') or {}).get('files') or []
        historical_entry = None
        for entry in native_files:
            if entry.get('path') == 'NEXUS-156A/synthesis156a.py':
                historical_entry = entry
        historical = REPO / 'NEXUS-156A' / 'synthesis156a.py'
        checks['historical_156a_file_exists'] = historical.is_file()
        checks['historical_156a_hash_unchanged'] = bool(
            historical.is_file() and historical_entry
            and _sha256(historical) == historical_entry.get('sha256'))
        still_broken = False
        if historical.is_file():
            try:
                ast.parse(historical.read_text(encoding='utf-8'))
            except SyntaxError:
                still_broken = True
        checks['historical_156a_syntax_defect_preserved'] = still_broken
    else:
        checks['source_manifest_mandatory_status_fields'] = False
        checks['historical_156a_file_exists'] = False
        checks['historical_156a_hash_unchanged'] = False
        checks['historical_156a_syntax_defect_preserved'] = False

    import_regex = re.compile(
        r'^\s*(?:from\s+[^\n]*synthesis156a|import\s+[^\n]*synthesis156a)',
        re.MULTILINE)
    forbidden_regex = re.compile(r'^\s*(?:from|import)\s+[^\n]*NEXUS[-_]156A', re.MULTILINE)
    dependency_hits = []
    for path in PKG.rglob('*.py'):
        text = path.read_text(encoding='utf-8', errors='replace')
        if import_regex.search(text) or forbidden_regex.search(text):
            dependency_hits.append(path.relative_to(PKG).as_posix())
    checks['no_functional_dependency_on_historical_156a'] = not dependency_hits
    return {
        'checks': checks,
        'missing_deliverables': missing,
        'fixture_counts': {
            'valid_fixture_files': len(valid_files),
            'negative_fixture_files': len(negative_files),
        },
        'manifest_error': manifest_error,
        'dependency_hits': dependency_hits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True,
                        help='new run directory inside NEXUS-170-DESIGN-B-R1/runs')
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS_DIR not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R1/runs')
    if out.exists():
        parser.error(f'run output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {
        'version': VERSION,
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_conformance': 'NOT_RUN',
        'cognitive_evaluation': 'NOT_RUN',
        'training_calls': 0,
        'inference_calls': 0,
        'promotion': 'NONE',
        'status': 'DESIGN_VALIDATION_PARTIAL',
        'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING',
        'validation_scope': (
            'Permitted validation only: JSON parsing, Draft 2020-12 meta-validation, '
            'static reference resolution, executable schema entry-point checks, '
            'synthetic fixtures (Tier 2), documentation/matrix/source/frozen-artifact '
            'consistency (Tier 3), and read-only parent-defect reproduction. '
            'Tier 4 lifecycle requires a native adapter and is NOT_RUN; Tier 5 native '
            'cognitive evaluation requires an approved native experiment and is NOT_RUN.'),
    }
    try:
        runner_summary = None
        runner_exit = None
        runner_stdout = ''
        runner_stderr = ''
        runner_dir = out / 'schema-conformance'
        if importlib.util.find_spec('jsonschema') is None:
            result.update({
                'status': 'FAIL_MISSING_DEPENDENCY',
                'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING',
                'error': ('jsonschema is not importable in this Python interpreter; '
                          'run with the system Python that has jsonschema installed.'),
            })
        elif not RUNNER.is_file():
            result.update({
                'status': 'FAIL_RUNNER_MISSING',
                'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING',
                'error': f'runner missing: {RUNNER}',
            })
        else:
            command = [sys.executable, '-u', '-B', str(RUNNER), '--out', str(runner_dir)]
            completed = subprocess.run(
                command, cwd=str(REPO), capture_output=True, text=True, timeout=600)
            runner_exit = completed.returncode
            runner_stdout = completed.stdout[-8000:]
            runner_stderr = completed.stderr[-8000:]
            summary_path = runner_dir / 'summary.json'
            if summary_path.is_file():
                try:
                    runner_summary = json.loads(summary_path.read_text(encoding='utf-8'))
                except Exception as exc:
                    result['runner_summary_parse_error'] = repr(exc)
            result['runner_command'] = command
            result['runner_exit_code'] = runner_exit
            result['runner_stdout_tail'] = runner_stdout
            result['runner_stderr_tail'] = runner_stderr
            result['runner_summary_path'] = str(summary_path)
            result['schema_conformance_summary'] = runner_summary
            if runner_summary:
                result['schema_conformance_status'] = runner_summary.get('status')
                result['tier_statuses'] = {
                    key: (value or {}).get('status')
                    for key, value in (runner_summary.get('tiers') or {}).items()
                }
                result['parent_defect_reproduction'] = runner_summary.get(
                    'parent_defect_reproduction')
        design = _design_checks()
        result['design_checks'] = design['checks']
        result['missing_deliverables'] = design['missing_deliverables']
        result['fixture_file_counts'] = design['fixture_counts']
        result['dependency_hits'] = design['dependency_hits']
        if design.get('manifest_error'):
            result['manifest_error'] = design['manifest_error']
        design_ok = all(design['checks'].values())
        runner_ok = bool(
            runner_summary
            and runner_summary.get('status') == 'SCHEMA_CONFORMANCE_COMPLETE'
            and runner_exit == 0)
        all_ok = design_ok and runner_ok
        if all_ok:
            result.update({
                'status': 'DESIGN_VALIDATION_COMPLETE',
                'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW',
            })
        elif runner_summary is not None:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'REVISED_JOINT_CONTRACT_REMEDIATION_PARTIAL',
            })
        else:
            result.update({
                'status': 'DESIGN_VALIDATION_PARTIAL',
                'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING',
            })
        result['design_checks_passed'] = design_ok
        result['schema_conformance_passed'] = runner_ok
        result['seconds'] = round(time.monotonic() - started, 3)
        _write_json(out / 'summary.json', result)
        print(json.dumps({
            'stage': 'DONE',
            'status': result['status'],
            'design_status': result['design_status'],
            'design_checks_passed': design_ok,
            'schema_conformance_passed': runner_ok,
            'tier_statuses': result.get('tier_statuses'),
            'seconds': result['seconds'],
            'folder': str(out),
        }, ensure_ascii=True), flush=True)
        return 0 if all_ok else 2
    except Exception:
        result.update({
            'status': 'FAIL',
            'design_status': 'REVISED_JOINT_CONTRACT_REMEDIATION_PARTIAL',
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
