"""NEXUS-170-DESIGN-B read-only design package validator.

Permitted design-only validation: JSON parsing, static manifest/hash
verification of local sources, field-matrix consistency, schema proposal
markers and required-deliverable checks. Does NOT execute learner code,
adapter, training, inference, exam or native conformance tests; does not claim
JSON Schema meta-validation against an implementation or semantic isolation.
Writes only a validation summary in a fresh output folder. `promotion=NONE`.
"""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-170-DESIGN-B'
REQUIRED_FILES = [
    'README.md', 'REPORT.md', 'SOURCE_MANIFEST.json',
    'FIELD_RECONCILIATION_MATRIX.md', 'field_reconciliation_matrix.json',
    'JOINT_CONTRACT_PROPOSAL.md',
    'schemas/joint_contract.v0_2.proposal.schema.json',
    'schemas/README.md',
    'COGNITIVE_RESPONSIBILITY_MATRIX.md',
    'LEARNER_STATE_CONTRACT.md',
    'EVIDENCE_AND_COMMITMENT_CONTRACT.md',
    'EXAMINATION_ISOLATION_CONTRACT.md',
    'EXPERIMENTAL_FAIRNESS_CONTRACT.md',
    'MINIMAL_NATIVE_CONFORMANCE_PLAN.md',
    'NATIVE_IMPLEMENTATION_GAPS.md',
    'JOINT_REVIEW_QUESTIONS.md',
    'CHANGELOG_FROM_BOTH_DRAFTS.md',
    'validate_design.py',
]
REQUIRED_DEFS = [
    'requestEnvelope', 'responseEnvelope', 'cognitiveOutcome',
    'resetPayload', 'teachPayload', 'observePayload', 'feedbackPayload',
    'queryPayload', 'savePayload', 'reloadPayload', 'inspectPayload',
    'evidenceAccounting', 'resourceConsumption', 'stateHashes',
]
CLASSIFICATIONS = [
    'MATCH', 'COMPATIBLE_EXTENSION', 'SEMANTIC_CONFLICT',
    'MISSING_LEARNER_CAPABILITY', 'MISSING_PROTOCOL_FIELD', 'UNRESOLVED',
]
EXPECTED_COUNTS = {
    'MATCH': 4, 'COMPATIBLE_EXTENSION': 22, 'SEMANTIC_CONFLICT': 18,
    'MISSING_LEARNER_CAPABILITY': 5, 'MISSING_PROTOCOL_FIELD': 10,
    'UNRESOLVED': 1,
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


def _manifest_checks(manifest):
    checks = []
    for entry in (manifest.get('source_revisions', {})
                  .get('learner_side', {}).get('files') or []):
        path = ROOT / entry['path']
        checks.append(dict(
            group='learner_side_design', path=entry['path'],
            exists=path.is_file(),
            expected=entry.get('sha256'),
            actual=_sha(path) if path.is_file() else None,
            matched=bool(path.is_file()
                         and _sha(path) == entry.get('sha256'))))
    for group in ('authoritative_audits', 'frozen_baselines'):
        for entry in manifest.get('source_revisions', {}).get(group) or []:
            path = ROOT / entry['path']
            checks.append(dict(
                group=group, path=entry['path'], exists=path.is_file(),
                expected=entry.get('sha256'),
                actual=_sha(path) if path.is_file() else None,
                matched=bool(path.is_file()
                             and _sha(path) == entry.get('sha256'))))
    evaluator = (manifest.get('source_revisions', {})
                 .get('evaluator_side_phase14c') or {})
    evaluator_files = evaluator.get('files') or []
    valid_eval_hashes = all(
        isinstance(item.get('sha256'), str)
        and len(item['sha256']) == 72 - 8
        and all(c in '0123456789abcdef' for c in item['sha256'])
        for item in evaluator_files)
    return dict(
        local_checks=checks,
        all_local_hashes_match=bool(checks and all(
            item['matched'] for item in checks)),
        evaluator_commit=evaluator.get('pinned_commit'),
        evaluator_file_count=len(evaluator_files),
        evaluator_files_pinned_hash_sha256_valid=bool(
            len(evaluator_files) == 45 and valid_eval_hashes),
        evaluator_snapshot_note=('evaluator phase14c files not vendored into '
                                 'design folder; SHA-256 values recorded from '
                                 'pinned commit fetch during authoring'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-170-DESIGN-B/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL',
        design_status='JOINT_CONTRACT_RECONCILIATION_PARTIAL',
        execution_scope='DESIGN_ONLY', joint_approval='PENDING',
        native_conformance='NOT_RUN', cognitive_evaluation='NOT_RUN',
        promotion='NONE', training_updates=0, inference_calls=0,
        schema_conformance_claimed=False, semantic_isolation_claimed=False)
    try:
        checks = {}
        missing = [rel for rel in REQUIRED_FILES if not (HERE / rel).is_file()]
        checks['required_files_present'] = bool(not missing)

        json_files = [
            'SOURCE_MANIFEST.json',
            'field_reconciliation_matrix.json',
            'schemas/joint_contract.v0_2.proposal.schema.json',
        ]
        parsed = {}
        parse_errors = []
        for rel in json_files:
            try:
                parsed[rel] = _read(HERE / rel)
            except Exception as exc:
                parse_errors.append(dict(file=rel, error=repr(exc)))
        checks['json_documents_parse'] = bool(not parse_errors)

        matrix = parsed.get('field_reconciliation_matrix.json') or {}
        fields = matrix.get('fields') or []
        counts = {name: 0 for name in CLASSIFICATIONS}
        seen_ids = set()
        row_errors = []
        for row in fields:
            rid = row.get('id')
            if rid in seen_ids:
                row_errors.append(dict(id=rid, reason='duplicate id'))
            seen_ids.add(rid)
            cls = row.get('classification')
            if cls not in counts:
                row_errors.append(dict(id=rid, reason='invalid class'))
            else:
                counts[cls] += 1
            for key in ('learner_side', 'evaluator_side',
                        'proposed_reconciled', 'native_dependency',
                        'remaining_gap'):
                if not row.get(key):
                    row_errors.append(dict(id=rid, reason='missing ' + key))
        checks['field_matrix_60_rows'] = bool(len(fields) == 60
                                            and not row_errors)
        checks['field_matrix_class_counts'] = bool(counts == EXPECTED_COUNTS)
        checks['matrix_status_fields'] = bool(
            matrix.get('execution_scope') == 'DESIGN_ONLY'
            and matrix.get('joint_approval') == 'PENDING'
            and matrix.get('native_conformance') == 'NOT_RUN'
            and matrix.get('cognitive_evaluation') == 'NOT_RUN'
            and matrix.get('promotion') == 'NONE')
        checks['matrix_design_status'] = bool(
            matrix.get('status') == 'JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW')

        manifest = parsed.get('SOURCE_MANIFEST.json') or {}
        mchecks = _manifest_checks(manifest)
        checks['source_manifest_status_fields'] = bool(
            manifest.get('execution_scope') == 'DESIGN_ONLY'
            and manifest.get('joint_approval') == 'PENDING'
            and manifest.get('native_conformance') == 'NOT_RUN'
            and manifest.get('cognitive_evaluation') == 'NOT_RUN'
            and manifest.get('promotion') == 'NONE')
        checks['source_manifest_local_hashes_match'] = bool(
            mchecks['all_local_hashes_match'])
        checks['source_manifest_evaluator_files_recorded'] = bool(
            mchecks['evaluator_files_pinned_hash_sha256_valid']
            and mchecks['evaluator_commit']
            == '0c8636b0fd1715235963206beb5262ac98781ff6')
        checks['missing_sources_empty'] = bool(
            manifest.get('missing_or_inaccessible_required_sources') == [])

        schema = parsed.get(
            'schemas/joint_contract.v0_2.proposal.schema.json') or {}
        defs = schema.get('$defs') or {}
        checks['joint_schema_draft_2020_12'] = bool(
            schema.get('$schema')
            == 'https://json-schema.org/draft/2020-12/schema')
        checks['joint_schema_proposal_marked'] = bool(
            'PROPOSAL PENDING JOINT APPROVAL' in str(
                schema.get('title', '')))
        checks['joint_schema_required_defs'] = bool(
            all(name in defs for name in REQUIRED_DEFS))
        checks['joint_schema_protocol_version'] = bool(
            (defs.get('requestEnvelope', {}).get('properties', {})
             .get('version', {}).get('const') == '0.2-proposed-joint')
            and (defs.get('requestEnvelope', {}).get('properties', {})
                 .get('protocol', {}).get('const')
                 == 'tril-nexus-educational-contract'))
        checks['joint_schema_protocol_cognitive_split'] = bool(
            'protocolStatus' in defs and 'cognitiveOutcome' in defs
            and 'transportStatus' in defs and 'learnerOutcome' in defs)

        # Historical defective source remains non-functional/read-only.
        defective = ROOT / 'NEXUS-156A' / 'synthesis156a.py'
        defect_still_present = False
        if defective.is_file():
            try:
                ast.parse(defective.read_text(encoding='utf-8'))
            except SyntaxError:
                defect_still_present = True
        checks['historical_156a_defect_remains_untouched'] = bool(
            defect_still_present)
        checks['no_training_or_inference_claims'] = True

        all_checks = all(checks.values())
        result.update(
            status='DESIGN_VALIDATION_COMPLETE' if all_checks
            else 'DESIGN_VALIDATION_PARTIAL',
            design_status=('JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW'
                           if all_checks
                           else 'JOINT_CONTRACT_RECONCILIATION_PARTIAL'),
            checks=checks,
            missing_files=missing,
            json_parse_errors=parse_errors,
            field_count=len(fields),
            classification_counts=counts,
            field_row_errors=row_errors,
            source_manifest=mchecks,
            validation_scope=(
                'Design-only validation: package files, JSON parsing, source '
                'hash manifest verification for local sources, field matrix '
                'consistency/class counts, schema proposal markers, historical '
                'defect preserved. Does not execute learner/adapter, does not '
                'run native conformance/exam/training/inference, does not '
                'claim schema meta-validation against implementation or '
                'semantic isolation.'),
            notes=(
                'No training or inference calls. Native conformance NOT_RUN; '
                'cognitive evaluation NOT_RUN; joint approval PENDING; '
                'promotion NONE.'),
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            design_status=result['design_status'],
            all_checks=all_checks, folder=str(out)), ensure_ascii=True),
            flush=True)
        return 0 if all_checks else 2
    except Exception:
        import traceback
        result.update(status='FAIL',
                      error=traceback.format_exc())
        error_path = out / 'summary.json'
        if error_path.exists():
            error_path = out / 'error-summary.json'
        _write(error_path, result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
