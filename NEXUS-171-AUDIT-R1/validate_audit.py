"""NEXUS-171-AUDIT-R1 read-only audit package validator (validator remediation).

Fixes NEXUS-171-AUDIT validator result-shape handling: `_check_json` now returns
a boolean-only `checks` mapping, and non-boolean metadata (`missing`,
`parse_errors`) is kept outside the all-checks aggregation. Checks deliverable
completeness, JSON parsing, source-reference existence/line ranges,
SOURCE_MANIFEST SHA-256 integrity, required status fields and internal document
consistency. It does NOT execute native learner/adapter code, native inference,
training, historical experiments or cognitive evaluation, and it is NOT
cognitive validation. Writes only a fresh summary file under the requested new
run directory. `capability_promotion=NONE`.

Usage (single line):
  .venv-neural/Scripts/python.exe -u -B NEXUS-171-AUDIT-R1/validate_audit.py --out NEXUS-171-AUDIT-R1/runs/audit-validation-v1
"""

import argparse
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parent
RUNS = PKG / 'runs'
VERSION = 'NEXUS-171-AUDIT-R1'
BASELINE_COMMIT = '5334647cba1ce42146328754347ecf628b49901b'
REQUIRED_FILES = [
    'README.md', 'REPORT.md', 'HRL_COMPETENCY_INVENTORY.md',
    'NATIVE_CALLABLE_MAP.json', 'CAUSAL_DECISION_PATHS.md',
    'R12_128_REDUNDANCY_ANALYSIS.md', 'INDEPENDENT_EVALUATION_CANDIDATES.md',
    'PROPOSED_EXPERIMENT_DESIGN.md', 'SOURCE_MANIFEST.json',
    'RENE_RESEARCH_BRIEF.md', 'validate_audit.py',
]
CLASSIFICATIONS = [
    'NATIVE_DECISION_RESPONSIBILITY',
    'NATIVE_DECISION_WITH_UPSTREAM_CONSTRAINTS',
    'POTENTIALLY_REDUNDANT_VERIFICATION',
    'SYMBOLIC_ORCHESTRATION_ONLY',
    'PARTIAL_OR_UNSUPPORTED',
    'UNVERIFIED',
]
REQUIRED_CALLABLE_FIELDS = [
    'id', 'mechanism', 'experiment_version', 'source_path', 'line_start',
    'line_end', 'class_or_module', 'callable', 'signature', 'required_inputs',
    'input_provenance', 'checkpoints_dependencies', 'output',
    'downstream_use', 'hrl_receives_already_resolved_answer',
    'upstream_eliminates_competing_hypotheses',
    'hrl_can_change_final_decision',
    'hrl_can_influence_next_observation_or_action',
    'affects_persistent_knowledge', 'existing_evidence',
    'known_limitations_unsupported', 'classification',
    'decisive_information_first_available', 'decision_path_summary',
]
REQUIRED_INVENTORY_SECTIONS = [
    'HRL/HLR reasoning and binding',
    'Frozen Frontier reachability and decision mechanisms',
    'Academy conjunction-world reasoning',
    'Evidence acquisition and investigation planning',
    'Incomplete-evidence reasoning and epistemic uncertainty',
    'Contradiction detection and reconsideration',
    'Recovery after incorrect decisions',
    'Autonomous hypothesis selection',
    'Compositional reasoning and competency reuse',
    'Transfer and persistent knowledge retention',
]


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json_exclusive(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _check_required_files():
    missing = [name for name in REQUIRED_FILES if not (PKG / name).is_file()]
    return {'checks': {'required_deliverables_present': not missing},
            'missing': missing}


def _check_json():
    parsed = {}
    errors = []
    for name in ('SOURCE_MANIFEST.json', 'NATIVE_CALLABLE_MAP.json'):
        try:
            parsed[name] = json.loads((PKG / name).read_text(encoding='utf-8'))
        except Exception as exc:
            errors.append({'file': name, 'error': repr(exc)})
    return {'checks': {'json_documents_parse': not errors},
            'parse_errors': errors}, parsed


def _check_manifest(manifest):
    checks = {}
    errors = []
    status = manifest.get('audit_status') or {}
    expected_status = {
        'audit_completeness': 'COMPLETE',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'm1_implementation': 'NOT_STARTED',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
    }
    checks['manifest_required_status_fields'] = all(
        status.get(key) == value for key, value in expected_status.items())
    if not checks['manifest_required_status_fields']:
        errors.append('manifest audit_status mismatch')

    restrictions = manifest.get('execution_restrictions_observed') or {}
    prohibited = [
        'native_inference', 'training_or_fine_tuning',
        'historical_cognitive_experiment_execution',
        'checkpoint_modification', 'new_cognitive_modules',
        'new_learner_adapters', 'm1_implementation',
        'external_llm_integration', 'sealed_examination_access',
        'task_specific_semantic_repairs',
        'fabricated_or_simulated_native_results',
    ]
    allowed = [
        'read_only_source_inspection', 'ast_and_static_call_path_analysis',
        'artifact_manifest_inspection', 'source_and_artifact_hashing',
    ]
    checks['manifest_restrictions_observed'] = bool(
        all(restrictions.get(key) is False for key in prohibited)
        and all(restrictions.get(key) is True for key in allowed))
    if not checks['manifest_restrictions_observed']:
        errors.append('execution restrictions flags do not match allowed scope')

    baseline = manifest.get('baseline_revision') or {}
    checks['baseline_commit_resolved'] = bool(
        baseline.get('requested') == '5334647'
        and baseline.get('resolved_commit_sha') == BASELINE_COMMIT
        and baseline.get('head_commit_sha') == BASELINE_COMMIT
        and baseline.get('head_matches_baseline') is True)
    if not checks['baseline_commit_resolved']:
        errors.append('baseline commit resolution/head match invalid')
    checks['missing_sources_empty'] = (
        manifest.get('missing_or_inaccessible_required_sources') == [])
    if not checks['missing_sources_empty']:
        errors.append('missing sources list nonempty')

    source_checks = []
    revisions = manifest.get('source_revisions') or {}
    for group in ('audited_sources', 'historical_reported_artifacts'):
        entries = revisions.get(group) or []
        if not entries:
            errors.append(f'empty manifest group {group}')
        for entry in entries:
            rel = entry.get('path')
            path = REPO / rel if isinstance(rel, str) else None
            actual = _sha256(path) if path and path.is_file() else None
            matched = bool(actual and actual == entry.get('sha256'))
            source_checks.append({
                'group': group, 'path': rel,
                'exists': bool(path and path.is_file()),
                'expected_sha256': entry.get('sha256'),
                'actual_sha256': actual, 'matched': matched,
            })
            if not matched:
                errors.append(f'hash mismatch or missing: {rel}')
    checks['manifest_local_hashes_match'] = bool(
        source_checks and all(entry['matched'] for entry in source_checks))
    return {
        'checks': checks,
        'errors': errors,
        'source_hash_checks': source_checks,
    }


def _check_callable_map(callable_map):
    checks = {}
    errors = []
    entries = callable_map.get('entries') or []
    checks['callable_map_nonempty'] = bool(entries)
    ids = []
    counts = {}
    invalid_rows = []
    for entry in entries:
        eid = entry.get('id')
        ids.append(eid)
        missing_fields = [key for key in REQUIRED_CALLABLE_FIELDS if key not in entry]
        if missing_fields:
            invalid_rows.append({'id': eid, 'error': 'missing fields', 'fields': missing_fields})
        classification = entry.get('classification')
        if classification not in CLASSIFICATIONS:
            invalid_rows.append({'id': eid, 'error': 'invalid classification', 'value': classification})
        else:
            counts[classification] = counts.get(classification, 0) + 1
        source_path = entry.get('source_path')
        path = REPO / source_path if isinstance(source_path, str) else None
        if not path or not path.is_file():
            invalid_rows.append({'id': eid, 'error': 'missing source_path', 'value': source_path})
            continue
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
        start = entry.get('line_start')
        end = entry.get('line_end')
        if not (isinstance(start, int) and isinstance(end, int)
                and 1 <= start <= end <= len(lines)):
            invalid_rows.append({'id': eid, 'error': 'invalid line range',
                                 'value': [start, end], 'file_lines': len(lines)})
    checks['callable_entries_valid'] = not invalid_rows
    checks['callable_ids_unique'] = bool(ids) and len(ids) == len(set(ids))
    return {
        'checks': checks,
        'errors': errors,
        'invalid_rows': invalid_rows,
        'callable_count': len(entries),
        'classification_counts': counts,
    }


def _norm_text(value):
    return ' '.join(value.replace('**', ' ').replace('`', ' ')
                    .replace('*', ' ').lower().split())


def _contains_all(text, tokens):
    normalized = _norm_text(text)
    return all(_norm_text(token) in normalized for token in tokens)


def _check_documents():
    docs = {}
    for name in REQUIRED_FILES:
        if name.endswith('.md'):
            path = PKG / name
            if path.is_file():
                docs[name] = path.read_text(encoding='utf-8')
    checks = {}
    errors = []
    report = docs.get('REPORT.md', '')
    readme = docs.get('README.md', '')
    brief = docs.get('RENE_RESEARCH_BRIEF.md', '')
    inventory = docs.get('HRL_COMPETENCY_INVENTORY.md', '')
    redundancy = docs.get('R12_128_REDUNDANCY_ANALYSIS.md', '')
    causal = docs.get('CAUSAL_DECISION_PATHS.md', '')
    candidates = docs.get('INDEPENDENT_EVALUATION_CANDIDATES.md', '')
    experiment = docs.get('PROPOSED_EXPERIMENT_DESIGN.md', '')

    status_pairs = [
        ('Audit completeness', 'COMPLETE'),
        ('Native inference', 'NOT_RUN'),
        ('Training', 'NOT_RUN'),
        ('Independent cognitive evaluation', 'NOT_RUN'),
        ('M1 implementation', 'NOT_STARTED'),
        ('Historical mechanisms modified', 'NONE'),
        ('Capability promotion', 'NONE'),
    ]
    checks['report_status_fields'] = all(
        _norm_text(label) in _norm_text(report)
        and _norm_text(value) in _norm_text(report)
        for label, value in status_pairs)
    checks['readme_status_fields'] = all(
        _norm_text(label) in _norm_text(readme)
        and _norm_text(value) in _norm_text(readme)
        for label, value in status_pairs)
    if not checks['report_status_fields'] or not checks['readme_status_fields']:
        errors.append('required status fields missing in REPORT/README')

    checks['inventory_covers_ten_areas'] = _contains_all(
        inventory, REQUIRED_INVENTORY_SECTIONS)
    if not checks['inventory_covers_ten_areas']:
        errors.append('inventory missing required competency section')
    checks['brief_separates_evidence_categories'] = _contains_all(brief, (
        'Verified source-level findings', 'Historical reported results',
        'Preliminary external findings', 'Untested hypotheses',
        'Unsupported capabilities', 'Recommended next investigation'))
    if not checks['brief_separates_evidence_categories']:
        errors.append('research brief missing required distinction section')
    checks['redundancy_analysis_contains_required_reasoning'] = _contains_all(
        redundancy, (
            'reachable_goals', 'anchors ∩ goals', 'clique', 'Assumptions',
            'break the equivalence', 'NEXUS-021R1', 'Academy'))
    checks['redundancy_analysis_distinguishes_source_and_hypothesis'] = (
        'source-supported' in redundancy.lower()
        and 'hypotheses' in redundancy.lower())
    checks['causal_paths_document_key_paths'] = _contains_all(causal, (
        'Decisive information', 'Path 1', 'Path 4', 'Path 5', 'Path 6',
        'Academy conjunction', 'Active evidence acquisition',
        'Contradiction, reconsideration, and recovery'))
    checks['candidates_document_recommended_candidates'] = _contains_all(
        candidates, (
            'Candidate 1', 'Candidate 2', 'Academy conjunction-world',
            'nexus021r1', 'Falsification criteria', 'What remains unproven',
            'Suitable independent task family', 'Classical and ablation controls',
            'Potential confounds'))
    checks['experiment_design_contains_controls_and_criteria'] = _contains_all(
        experiment, (
            'HRL-NATIVE', 'CLASSICAL-EXACT', 'RANDOM-CONTROL',
            'FRONTIER-DISABLED', '## 4. Metrics', 'HRL advantage',
            'Equivalence', 'HRL disadvantage', 'Insufficient evidence',
            'does **not** create independent examination items',
            'René retains independent control'))
    checks['audit_validation_is_not_cognitive_validation_stated'] = (
        'not cognitive validation' in _norm_text(report)
        and 'not cognitive validation' in _norm_text(readme)
        and 'not cognitive validation' in _norm_text(brief))
    checks['all_documents_parsed'] = len(docs) == len(
        [name for name in REQUIRED_FILES if name.endswith('.md')])
    return {
        'checks': checks,
        'errors': errors,
        'documents_present': sorted(docs.keys()),
    }


def _run_checks():
    started = time.monotonic()
    result = {
        'audit_version': VERSION,
        'validation_status': 'AUDIT_VALIDATION_PARTIAL',
        'audit_validation_scope': (
            'Package completeness, JSON parsing, source reference/line-range '
            'checks, SOURCE_MANIFEST SHA-256 integrity, required status fields '
            'and internal document consistency only. This is NOT cognitive '
            'validation and executes no native learner/cognitive code.'),
        'audit_completeness': 'COMPLETE',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'm1_implementation': 'NOT_STARTED',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
        'baseline_commit': BASELINE_COMMIT,
    }
    checks = {}
    errors = []
    files = _check_required_files()
    checks.update(files['checks'])
    if files['missing']:
        errors.append('missing deliverables: ' + ', '.join(files['missing']))
    json_result, parsed = _check_json()
    checks.update(json_result['checks'])
    if json_result['parse_errors']:
        errors.extend(json_result['parse_errors'])
    manifest = parsed.get('SOURCE_MANIFEST.json')
    if manifest is not None:
        manifest_result = _check_manifest(manifest)
        checks.update(manifest_result['checks'])
        errors.extend(manifest_result['errors'])
        result['source_hash_checks'] = manifest_result['source_hash_checks']
    else:
        checks['manifest_required_status_fields'] = False
        checks['manifest_local_hashes_match'] = False
    callable_map = parsed.get('NATIVE_CALLABLE_MAP.json')
    if callable_map is not None:
        map_result = _check_callable_map(callable_map)
        checks.update(map_result['checks'])
        errors.extend(map_result['errors'])
        result['callable_count'] = map_result['callable_count']
        result['classification_counts'] = map_result['classification_counts']
        if map_result['invalid_rows']:
            errors.append({'callable_map_invalid_rows': map_result['invalid_rows']})
    else:
        checks['callable_map_nonempty'] = False
        checks['callable_entries_valid'] = False
    docs_result = _check_documents()
    checks.update(docs_result['checks'])
    errors.extend(docs_result['errors'])
    all_ok = all(bool(value) for value in checks.values())
    result.update({
        'validation_status': ('AUDIT_VALIDATION_COMPLETE' if all_ok
                              else 'AUDIT_VALIDATION_PARTIAL'),
        'checks': checks,
        'errors': errors,
        'seconds': round(time.monotonic() - started, 3),
    })
    return result, all_ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True,
                        help='new run directory inside NEXUS-171-AUDIT-R1/runs')
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS not in out.parents:
        parser.error('--out must be inside NEXUS-171-AUDIT-R1/runs')
    if out.exists():
        parser.error(f'run output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    try:
        result, ok = _run_checks()
        _write_json_exclusive(out / 'summary.json', result)
        print(json.dumps({
            'stage': 'DONE', 'validation_status': result['validation_status'],
            'all_checks': ok, 'audit_completeness': result['audit_completeness'],
            'native_inference': result['native_inference'],
            'training': result['training'],
            'independent_cognitive_evaluation': result['independent_cognitive_evaluation'],
            'm1_implementation': result['m1_implementation'],
            'historical_mechanisms_modified': result['historical_mechanisms_modified'],
            'capability_promotion': result['capability_promotion'],
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if ok else 2
    except Exception:
        result = {
            'audit_version': VERSION,
            'validation_status': 'AUDIT_VALIDATION_FAILED',
            'audit_completeness': 'BLOCKED',
            'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
            'independent_cognitive_evaluation': 'NOT_RUN',
            'm1_implementation': 'NOT_STARTED',
            'historical_mechanisms_modified': 'NONE',
            'capability_promotion': 'NONE',
            'error': traceback.format_exc(),
        }
        path = out / 'summary.json'
        if path.exists():
            path = out / 'error-summary.json'
        _write_json_exclusive(path, result)
        print(json.dumps({'stage': 'ERROR', 'detail': traceback.format_exc()},
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
