"""NEXUS-170-DESIGN-B-R1R1 executable schema conformance runner.

Validator remediation of NEXUS-170-DESIGN-B-R1: explicit executable entry-point
identity accounting (the shared definitions library is not an executable entry
point) and case-insensitive normalized fairness document matching with
regression self-checks.

Permitted validation only: schema meta-validation, static reference checks,
synthetic schema fixtures, documentation/matrix/source consistency checks and
read-only inspection of frozen artifacts. It does NOT execute the native
learner, a production adapter, training, inference or an examination.

Tier 4 (lifecycle integrity) and Tier 5 (native cognitive evaluation) are
reported as NOT_RUN because they require a native adapter / approved native
experiment. `promotion=NONE`; `joint_approval=PENDING`.

Usage:
  python -u -B tests/run_schema_conformance.py --out runs/schema-conformance-v1
"""

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import sys
import time
import traceback
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

JONSCHEMA_IMPORT_ERROR = None
try:
    from jsonschema import Draft202012Validator, SchemaError
    from referencing import Registry, Resource
except Exception as exc:  # pragma: no cover - reported, not hidden
    JONSCHEMA_IMPORT_ERROR = repr(exc)
    Draft202012Validator = None
    SchemaError = Exception
    Registry = None
    Resource = None

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parent
SCHEMA_DIR = PKG / 'schemas'
VALID_DIR = PKG / 'fixtures' / 'valid'
NEGATIVE_DIR = PKG / 'fixtures' / 'negative'
RUNS_DIR = PKG / 'runs'

VERSION = 'NEXUS-170-DESIGN-B-R1R1'
PROTOCOL = 'tril-nexus-educational-contract'
PROTOCOL_VERSION = '0.3-proposed-joint-r1'
SCHEMA_VERSION = 'tril-educational-interface/0.3-proposed-joint-r1'
OPS = ['reset', 'teach', 'observe', 'feedback', 'query', 'save', 'reload', 'inspect']
CLASSIFICATIONS = [
    'MATCH', 'COMPATIBLE_EXTENSION', 'SEMANTIC_CONFLICT',
    'MISSING_LEARNER_CAPABILITY', 'MISSING_PROTOCOL_FIELD',
    'LIFECYCLE_REQUIREMENT', 'EVALUATOR_RESPONSIBILITY', 'UNRESOLVED',
]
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
] + [f'schemas/ops/{op}.payload.schema.json' for op in OPS]

SCHEMA_FILES = [
    'common.defs.json', 'request_envelope.schema.json',
    'response_envelope.schema.json',
] + [f'ops/{op}.payload.schema.json' for op in OPS]

ENTRY_EXPECTATIONS = {
    'request_envelope.schema.json': ('common.defs.json#/$defs/requestEnvelope', 'requestEnvelope'),
    'response_envelope.schema.json': ('common.defs.json#/$defs/responseEnvelope', 'responseEnvelope'),
}
for _op in OPS:
    ENTRY_EXPECTATIONS[f'ops/{_op}.payload.schema.json'] = (
        f'../common.defs.json#/$defs/{_op}Payload', f'{_op}Payload')

# common.defs.json is a shared definitions library, not a message/payload entry
# point. Only these ten identities are executable entry points.
SHARED_DEFINITION_LIBRARY = ['common.defs.json']
EXECUTABLE_ENTRY_POINTS = [
    'request_envelope.schema.json',
    'response_envelope.schema.json',
] + [f'ops/{op}.payload.schema.json' for op in OPS]

# Each executable entry point must actively enforce its intended constraints;
# one known-invalid probe per entry point is checked in Tier 1.
ENTRY_POINT_INVALID_PROBES = {
    'request_envelope.schema.json': {},
    'response_envelope.schema.json': {},
    'ops/reset.payload.schema.json': {},
    'ops/teach.payload.schema.json': {},
    'ops/observe.payload.schema.json': {},
    'ops/feedback.payload.schema.json': {},
    'ops/query.payload.schema.json': {},
    'ops/save.payload.schema.json': {'snapshot_id': 'not-a-valid-snapshot-id'},
    'ops/reload.payload.schema.json': {},
    'ops/inspect.payload.schema.json': {},
}

FAIRNESS_REQUIRED_TERMS = (
    'arm a', 'arm b', 'arm c', 'arm d', 'order', 'supervision',
    'exposure', 'prerequisite', 'resource', 'no additional educational exposure',
    'baseline', 'mandatory abstention',
)

REQUIRED_PROBES = {
    'R01': ['request_R01_empty_object.json', 'response_R01_empty_object.json'],
    'R02': ['request_R02_prohibited_gold_fields.json'],
    'R03': ['request_R03_unknown_operation.json'],
    'R04': ['request_R04_raw_query_supplied_interpretation.json'],
    'R05': ['request_R05_before_after_missing_state.json'],
    'R06': ['request_R06_paired_annotation_missing.json'],
    'R07': ['request_R07_feedback_without_valid_target.json'],
    'R08': ['request_R08_reload_verify_hashes_false.json'],
    'R09': ['response_R09_accepted_with_protocol_violation.json'],
}
STATUS_FIXTURES = [
    'response_R09_accepted_with_protocol_violation.json',
    'response_query_abstain_missing_evidence_need.json',
    'response_query_unsupported_as_answer.json',
    'response_query_resource_exhausted_completed_answer.json',
    'response_query_transport_error_accepted_answer.json',
    'response_query_answer_missing_response_text.json',
    'response_query_answer_missing_commitment.json',
    'response_query_evaluator_score_field.json',
    'response_reload_identity_mismatch_accepted.json',
    'response_reset_reset_confirmed_false.json',
]
CONDITIONAL_FIXTURES = [
    'request_R05_before_after_missing_state.json',
    'request_R06_paired_annotation_missing.json',
    'request_reset_missing_expected_core_hash.json',
    'request_teach_annotation_without_paired.json',
    'request_observe_annotation.json',
    'request_query_structured_missing_claim.json',
    'request_reload_missing_manifest.json',
    'request_inspect_diagnostic_false.json',
    'response_reset_reset_confirmed_false.json',
    'response_teach_missing_state_hash.json',
    'response_observe_missing_rejected_count.json',
    'response_feedback_missing_rejected_feedback_ids.json',
    'response_save_bad_snapshot_id.json',
    'response_inspect_state_hash_changed.json',
    'response_query_answer_missing_response_text.json',
    'response_reload_identity_mismatch_accepted.json',
]
RAW_STRUCTURED_FIXTURES_NEGATIVE = [
    'request_R04_raw_query_supplied_interpretation.json',
    'request_query_mixed_raw_structured.json',
    'request_query_structured_missing_claim.json',
]
RAW_STRUCTURED_FIXTURES_POSITIVE = [
    'request_query_raw.json', 'request_query_structured.json',
    'response_query_raw_unsupported.json',
    'response_query_structured_answer.json',
    'payload_query_valid.json',
]
TUTOR_POLICY_FIXTURES = [
    'request_feedback_requested_policy.json',
    'request_feedback_retraction_kind.json',
    'request_feedback_evidence_only_missing_target.json',
    'request_R07_feedback_without_valid_target.json',
]
FORBIDDEN_KEYS = ['requested_policy', 'policy_outcome', 'verify_hashes']


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _package_version(name):
    try:
        import importlib.metadata
        return importlib.metadata.version(name)
    except Exception:
        return None


def _recursive_keys(obj, prefix=''):
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            here = f'{prefix}.{key}' if prefix else str(key)
            found.append((here, key))
            found.extend(_recursive_keys(value, here))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            found.extend(_recursive_keys(value, f'{prefix}[{index}]'))
    return found


def _find_forbidden_key(obj):
    hits = []
    for path, key in _recursive_keys(obj):
        if key in FORBIDDEN_KEYS:
            hits.append(path)
    return hits


def _load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _build_schema_bundle():
    docs = {}
    errors = []
    for rel in SCHEMA_FILES:
        path = SCHEMA_DIR / rel
        if not path.is_file():
            errors.append({'file': rel, 'error': 'missing'})
            continue
        try:
            docs[rel] = _load_json(path)
        except Exception as exc:
            errors.append({'file': rel, 'error': repr(exc)})
    return docs, errors


def _make_registry(docs):
    by_uri = {}
    resources = []
    errors = []
    for rel, doc in docs.items():
        sid = doc.get('$id')
        if not isinstance(sid, str) or not sid:
            errors.append({'file': rel, 'error': 'missing string $id'})
            continue
        if sid in by_uri:
            errors.append({'file': rel, 'error': f'duplicate $id {sid}'})
        by_uri[sid] = doc
        try:
            resources.append((sid, Resource.from_contents(doc)))
        except Exception as exc:
            errors.append({'file': rel, 'error': f'Resource.from_contents: {exc!r}'})
    registry = Registry().with_resources(resources)
    return registry, by_uri, errors


def _collect_refs(obj, prefix=''):
    found = []
    if isinstance(obj, dict):
        if '$ref' in obj and isinstance(obj['$ref'], str):
            found.append((prefix or '$', obj['$ref']))
        for key, value in obj.items():
            found.extend(_collect_refs(value, f'{prefix}/{key}' if prefix else key))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            found.extend(_collect_refs(value, f'{prefix}/{index}'))
    return found


def _resolve_pointer(doc, fragment):
    if fragment in ('', '#'):
        return doc
    if not fragment.startswith('#'):
        raise KeyError('fragment does not start with #')
    pointer = fragment[1:]
    if pointer == '':
        return doc
    if not pointer.startswith('/'):
        raise KeyError('unsupported fragment')
    current = doc
    for raw in pointer.split('/')[1:]:
        token = raw.replace('~1', '/').replace('~0', '~')
        if isinstance(current, list):
            current = current[int(token)]
        elif isinstance(current, dict):
            if token not in current:
                raise KeyError(token)
            current = current[token]
        else:
            raise KeyError(token)
    return current


def _reference_resolution_check(docs, by_uri):
    refs = []
    unresolved = []
    for rel, doc in docs.items():
        base = doc.get('$id') or ''
        for where, ref in _collect_refs(doc):
            target = urljoin(base, ref)
            parts = urlsplit(target)
            uri = urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
            fragment = parts.fragment
            entry = {'file': rel, 'where': where, 'ref': ref, 'resolved_uri': uri}
            refs.append(entry)
            try:
                if uri not in by_uri:
                    raise KeyError(f'unknown schema uri {uri}')
                _resolve_pointer(by_uri[uri], '#' + fragment if fragment else '')
            except Exception as exc:
                entry['error'] = repr(exc)
                unresolved.append(entry)
    return {'refs_checked': len(refs), 'unresolved': unresolved, 'passed': bool(refs and not unresolved)}


def _validate_instance(validator, instance):
    errors = sorted(
        validator.iter_errors(instance),
        key=lambda error: ([str(part) for part in error.absolute_path], error.message))
    details = []
    for error in errors[:5]:
        details.append({
            'path': [str(part) for part in error.absolute_path],
            'message': error.message[:700],
            'validator': getattr(error, 'validator', None),
        })
    return {'valid': not errors, 'error_count': len(errors), 'errors': details}


def _fixture_target(path):
    name = path.name
    if name.startswith('request_'):
        return 'request_envelope.schema.json'
    if name.startswith('response_'):
        return 'response_envelope.schema.json'
    if name.startswith('payload_'):
        op = name[len('payload_'):].split('_', 1)[0]
        if op in OPS:
            return f'ops/{op}.payload.schema.json'
    return None


def _evaluate_executable_entry_points(docs, by_uri, entry_validators):
    """Verify explicit executable entry-point identities and constraints.

    `common.defs.json` is the shared definitions library and is deliberately
    excluded from the executable entry-point set. Passing requires the exact
    expected identity set (not merely a matching count), each root $ref
    resolving to its target definition, each validator being constructed, and
    each entry point rejecting a known-invalid probe.
    """
    errors = []
    entries = []
    expected_set = set(EXECUTABLE_ENTRY_POINTS)
    shared = SHARED_DEFINITION_LIBRARY
    actual_validator_keys = set(entry_validators.keys())

    if set(ENTRY_EXPECTATIONS.keys()) != expected_set:
        errors.append({'error': 'ENTRY_EXPECTATIONS identities do not match executable entry-point identities'})
    if 'common.defs.json' in expected_set:
        errors.append({'file': 'common.defs.json', 'error': 'shared definition library is not an executable entry point'})

    common_doc = docs.get('common.defs.json')
    common_defs = common_doc.get('$defs') if isinstance(common_doc, dict) else None
    if not isinstance(common_defs, dict) or not common_defs:
        errors.append({'file': 'common.defs.json', 'error': 'shared definitions library missing or has no $defs'})
        common_defs = {}
    for rel in shared:
        if rel in entry_validators:
            errors.append({'file': rel, 'error': 'shared definition library must not be treated as an executable entry point'})
    if common_doc is None:
        errors.append({'file': 'common.defs.json', 'error': 'shared definitions library document missing'})

    for rel in sorted(expected_set):
        expected_suffix, defname = ENTRY_EXPECTATIONS.get(rel, ('', ''))
        if rel not in docs:
            errors.append({'file': rel, 'error': 'expected executable entry point document missing'})
            entries.append({'entry_point': rel, 'exists': False, 'validator_constructed': False,
                            'root_ref': None, 'target_definition': defname,
                            'ref_resolved': False, 'invalid_probe_rejected': False})
            continue
        doc = docs.get(rel)
        if not isinstance(doc, dict):
            errors.append({'file': rel, 'error': 'executable entry point document is not an object'})
            continue
        ref = doc.get('$ref')
        if not isinstance(ref, str) or not ref.endswith(expected_suffix):
            errors.append({'file': rel, 'error': f'root $ref {ref!r} does not end with {expected_suffix!r}'})
        if defname not in common_defs:
            errors.append({'file': rel, 'error': f'definition {defname} absent in common.defs.json'})
        resolved_ok = False
        if isinstance(ref, str) and defname in common_defs:
            try:
                base = doc.get('$id') or ''
                target_uri = urljoin(base, ref)
                parts = urlsplit(target_uri)
                uri = urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
                fragment = '#' + parts.fragment if parts.fragment else ''
                if uri not in by_uri:
                    raise KeyError(f'unknown schema uri {uri}')
                target = _resolve_pointer(by_uri[uri], fragment)
                resolved_ok = isinstance(target, dict) and target is common_defs.get(defname)
                if not resolved_ok:
                    raise KeyError('root $ref does not resolve to expected definition')
            except Exception as exc:
                errors.append({'file': rel, 'error': f'root $ref resolution failed: {exc!r}'})
        validator = entry_validators.get(rel)
        if validator is None:
            errors.append({'file': rel, 'error': 'validator not constructed'})
            invalid_rejected = False
        else:
            try:
                outcome = _validate_instance(validator, ENTRY_POINT_INVALID_PROBES[rel])
                invalid_rejected = not outcome['valid']
                if not invalid_rejected:
                    errors.append({'file': rel, 'error': 'known-invalid entry-point probe unexpectedly accepted'})
            except Exception as exc:
                invalid_rejected = False
                errors.append({'file': rel, 'error': f'entry-point probe validation failed: {exc!r}'})
        entries.append({
            'entry_point': rel,
            'exists': True,
            'root_ref': ref,
            'target_definition': defname,
            'ref_resolved': bool(resolved_ok),
            'validator_constructed': validator is not None,
            'invalid_probe_rejected': bool(invalid_rejected),
        })

    extra_validators = sorted(actual_validator_keys - expected_set)
    if extra_validators:
        errors.append({
            'error': 'unexpected executable validators for non-entry/shared schema files',
            'files': extra_validators,
        })
    missing_validators = sorted(expected_set - actual_validator_keys)
    if missing_validators:
        errors.append({
            'error': 'missing executable entry-point validators',
            'files': missing_validators,
        })
    return {
        'passed': bool(not errors
                       and expected_set == set(EXECUTABLE_ENTRY_POINTS)
                       and len(EXECUTABLE_ENTRY_POINTS) == 10
                       and actual_validator_keys == expected_set),
        'errors': errors,
        'entries': entries,
        'expected_executable_entry_point_identities': sorted(expected_set),
        'shared_definition_library': list(shared),
        'actual_validator_identities': sorted(actual_validator_keys),
    }


def _tier1(docs, parse_errors, registry, by_uri, entry_validators):
    checks = {}
    meta_errors = []
    for rel, doc in docs.items():
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:
            meta_errors.append({'file': rel, 'error': repr(exc)})
    checks['schema_json_parse'] = not parse_errors
    checks['draft_2020_12_meta_validation'] = bool(docs) and not meta_errors
    ref_result = _reference_resolution_check(docs, by_uri)
    checks['reference_resolution'] = ref_result['passed']

    entry_result = _evaluate_executable_entry_points(docs, by_uri, entry_validators)
    checks['executable_entry_points'] = entry_result['passed']

    # Validator regression: removing one expected executable entry point (and
    # its validator) must be detected as a failure.
    missing_entry_probe = 'ops/teach.payload.schema.json'
    sim_docs = dict(docs)
    sim_docs.pop(missing_entry_probe, None)
    sim_validators = {key: value for key, value in entry_validators.items()
                      if key != missing_entry_probe}
    sim_result = _evaluate_executable_entry_points(sim_docs, by_uri, sim_validators)
    missing_entry_errors = json.dumps(sim_result.get('errors') or [], ensure_ascii=True)
    checks['validator_regression_missing_executable_entry_detected'] = bool(
        not sim_result['passed'] and missing_entry_probe in missing_entry_errors)

    # Validator regression: the shared definitions library must not be counted
    # or accepted as an executable entry point.
    shared_probe_validators = dict(entry_validators)
    shared_probe_error = None
    if 'common.defs.json' in docs:
        try:
            shared_probe_validators['common.defs.json'] = Draft202012Validator(
                docs['common.defs.json'], registry=registry)
        except Exception as exc:
            shared_probe_error = repr(exc)
    shared_result = _evaluate_executable_entry_points(docs, by_uri, shared_probe_validators)
    shared_errors = json.dumps(shared_result.get('errors') or [], ensure_ascii=True).lower()
    checks['validator_regression_shared_library_distinguished'] = bool(
        shared_probe_error is None and not shared_result['passed']
        and ('shared definition library' in shared_errors
             or 'unexpected executable validators' in shared_errors))
    return {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'schema_parse_errors': parse_errors,
        'meta_validation_errors': meta_errors,
        'reference_resolution': ref_result,
        'entry_point_errors': entry_result['errors'],
        'entry_points': entry_result,
        'validator_regressions': {
            'missing_executable_entry_detected': checks['validator_regression_missing_executable_entry_detected'],
            'shared_library_distinguished': checks['validator_regression_shared_library_distinguished'],
            'simulated_missing_entry_errors': sim_result.get('errors'),
        },
    }


def _run_fixtures(entry_validators):
    fixture_results = []
    fixture_data = {}
    fixture_by_name = {}
    duplicate_names = []
    for folder, folder_name, expected in (
            (VALID_DIR, 'valid', True), (NEGATIVE_DIR, 'negative', False)):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob('*.json')):
            name = path.name
            record = {
                'fixture': f'fixtures/{folder_name}/{name}',
                'name': name,
                'folder': folder_name,
                'expected_valid': expected,
                'actual_valid': None,
                'passed': False,
                'entry_point': None,
                'error_count': None,
                'errors': [],
            }
            if name in fixture_by_name:
                duplicate_names.append(name)
            try:
                data = _load_json(path)
            except Exception as exc:
                record['errors'] = [{'message': f'JSON parse failed: {exc!r}'}]
                fixture_results.append(record)
                fixture_by_name[name] = record
                continue
            fixture_data[name] = data
            target = _fixture_target(path)
            if target is None or target not in entry_validators:
                record['errors'] = [{'message': f'no validation entry point for fixture {name}'}]
                fixture_results.append(record)
                fixture_by_name[name] = record
                continue
            record['entry_point'] = target
            try:
                outcome = _validate_instance(entry_validators[target], data)
            except Exception as exc:
                record['errors'] = [{'message': f'validation exception: {exc!r}'}]
                fixture_results.append(record)
                fixture_by_name[name] = record
                continue
            record['actual_valid'] = outcome['valid']
            record['error_count'] = outcome['error_count']
            record['errors'] = outcome['errors']
            record['passed'] = bool(outcome['valid'] == expected)
            fixture_results.append(record)
            fixture_by_name[name] = record
    valid_results = [r for r in fixture_results if r['folder'] == 'valid']
    negative_results = [r for r in fixture_results if r['folder'] == 'negative']
    valid_ops_request = set()
    valid_ops_response = set()
    valid_payload_ops = set()
    negative_ops = set()
    for record in fixture_results:
        data = fixture_data.get(record['name'])
        if record['folder'] == 'valid' and record['passed'] and isinstance(data, dict):
            op = data.get('op')
            if record['name'].startswith('request_') and op in OPS:
                valid_ops_request.add(op)
            if record['name'].startswith('response_') and op in OPS:
                valid_ops_response.add(op)
            if record['name'].startswith('payload_'):
                candidate = record['name'][len('payload_'):].split('_', 1)[0]
                if candidate in OPS:
                    valid_payload_ops.add(candidate)
        if record['folder'] == 'negative' and record['passed'] and isinstance(data, dict):
            op = data.get('op')
            if op in OPS:
                negative_ops.add(op)
    return {
        'fixture_results': fixture_results,
        'fixture_data': fixture_data,
        'fixture_by_name': fixture_by_name,
        'duplicate_names': duplicate_names,
        'valid_results': valid_results,
        'negative_results': negative_results,
        'valid_ops_request': sorted(valid_ops_request),
        'valid_ops_response': sorted(valid_ops_response),
        'valid_payload_ops': sorted(valid_payload_ops),
        'negative_ops': sorted(negative_ops),
    }


def _negative_group_results(fixture_by_name, names):
    results = []
    ok = True
    for name in names:
        record = fixture_by_name.get(name)
        item = {'fixture': name, 'found': bool(record)}
        if record:
            item.update({
                'expected_valid': record['expected_valid'],
                'actual_valid': record['actual_valid'],
                'passed': record['passed'],
            })
            if not (record['passed'] and record['expected_valid'] is False):
                ok = False
        else:
            ok = False
        results.append(item)
    return ok, results


def _positive_group_results(fixture_by_name, names):
    results = []
    ok = True
    for name in names:
        record = fixture_by_name.get(name)
        item = {'fixture': name, 'found': bool(record)}
        if record:
            item.update({
                'expected_valid': record['expected_valid'],
                'actual_valid': record['actual_valid'],
                'passed': record['passed'],
            })
            if not (record['passed'] and record['expected_valid'] is True):
                ok = False
        else:
            ok = False
        results.append(item)
    return ok, results


def _tier2(docs, fixture_bundle):
    fixture_results = fixture_bundle['fixture_results']
    fixture_by_name = fixture_bundle['fixture_by_name']
    checks = {}
    failures = [r for r in fixture_results if not r['passed']]
    checks['all_fixtures_expected_outcome'] = bool(fixture_results and not failures)
    checks['no_duplicate_fixture_names'] = not fixture_bundle['duplicate_names']
    all_negative_ops = all(op in fixture_bundle['negative_ops'] for op in OPS)
    checks['positive_fixtures_all_eight_operations'] = all(
        op in fixture_bundle['valid_ops_request'] and op in fixture_bundle['valid_ops_response']
        for op in OPS)
    checks['negative_fixtures_all_eight_operations'] = all_negative_ops
    checks['valid_payload_fixtures_all_eight_operations'] = all(
        op in fixture_bundle['valid_payload_ops'] for op in OPS)
    probe_results = {}
    probe_ok = True
    for probe_id, names in REQUIRED_PROBES.items():
        group_ok, group_results = _negative_group_results(fixture_by_name, names)
        probe_results[probe_id] = {'fixtures': group_results, 'passed': group_ok}
        probe_ok = probe_ok and group_ok
    checks['mandatory_regression_probes_R01_R09'] = probe_ok
    status_ok, status_results = _negative_group_results(fixture_by_name, STATUS_FIXTURES)
    checks['status_compatibility_fixtures'] = status_ok
    conditional_ok, conditional_results = _negative_group_results(fixture_by_name, CONDITIONAL_FIXTURES)
    checks['conditional_payload_fixtures'] = conditional_ok
    raw_neg_ok, raw_neg_results = _negative_group_results(fixture_by_name, RAW_STRUCTURED_FIXTURES_NEGATIVE)
    raw_pos_ok, raw_pos_results = _positive_group_results(fixture_by_name, RAW_STRUCTURED_FIXTURES_POSITIVE)
    checks['raw_language_vs_structured_probe_isolation'] = raw_neg_ok and raw_pos_ok
    policy_ok, policy_results = _negative_group_results(fixture_by_name, TUTOR_POLICY_FIXTURES)
    checks['tutor_directed_policy_rejection'] = policy_ok
    schema_forbidden = {}
    for rel, doc in docs.items():
        hits = _find_forbidden_key(doc)
        if hits:
            schema_forbidden[rel] = hits
    valid_forbidden = {}
    for name, data in fixture_bundle['fixture_data'].items():
        if not name.startswith('payload_') and not name.startswith('request_') and not name.startswith('response_'):
            continue
        record = fixture_by_name.get(name)
        if record and record['folder'] == 'valid':
            hits = _find_forbidden_key(data)
            if hits:
                valid_forbidden[name] = hits
    checks['tutor_policy_and_bypass_fields_removed_from_schema'] = not schema_forbidden
    checks['no_forbidden_control_fields_in_valid_fixtures'] = not valid_forbidden
    feedback_item = (((docs.get('common.defs.json') or {}).get('$defs') or {})
                     .get('feedbackItem') or {})
    feedback_props = set((feedback_item.get('properties') or {}).keys())
    feedback_kind = (feedback_item.get('properties') or {}).get('feedback_kind') or {}
    feedback_kind_values = set(feedback_kind.get('enum') or [])
    checks['feedback_contract_has_targets_and_no_directive_policy'] = bool(
        {'target_type', 'target_evidence_id', 'target_commitment_id',
         'previous_learner_response_id', 'feedback_type', 'feedback_kind'} <= feedback_props
        and 'requested_policy' not in feedback_props
        and 'retraction' not in feedback_kind_values
        and 'retract_then_reobserve' not in feedback_kind_values)
    return {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'fixtures_total': len(fixture_results),
        'positive_fixtures': len(fixture_bundle['valid_results']),
        'negative_fixtures': len(fixture_bundle['negative_results']),
        'fixtures_passed': sum(1 for r in fixture_results if r['passed']),
        'fixtures_failed': len(failures),
        'failed_fixtures': failures,
        'probe_results': probe_results,
        'status_fixture_results': status_results,
        'conditional_fixture_results': conditional_results,
        'raw_structured_negative_results': raw_neg_results,
        'raw_structured_positive_results': raw_pos_results,
        'tutor_policy_fixture_results': policy_results,
        'schema_forbidden_key_hits': schema_forbidden,
        'valid_fixture_forbidden_key_hits': valid_forbidden,
        'fixture_results': fixture_results,
        'coverage': {
            'valid_request_ops': fixture_bundle['valid_ops_request'],
            'valid_response_ops': fixture_bundle['valid_ops_response'],
            'valid_payload_ops': fixture_bundle['valid_payload_ops'],
            'negative_ops': fixture_bundle['negative_ops'],
        },
    }


def _manifest_local_checks(manifest):
    checks = []
    groups = [
        'parent_design_b', 'learner_side_design_a',
        'authoritative_audits', 'frozen_baselines', 'native_references',
    ]
    revisions = manifest.get('source_revisions') or {}
    for group in groups:
        section = revisions.get(group) or {}
        for entry in section.get('files') or []:
            rel = entry.get('path')
            path = REPO / rel if isinstance(rel, str) else None
            actual = _sha256(path) if path and path.is_file() else None
            checks.append({
                'group': group, 'path': rel,
                'exists': bool(path and path.is_file()),
                'expected_sha256': entry.get('sha256'),
                'actual_sha256': actual,
                'matched': bool(actual and actual == entry.get('sha256')),
            })
    return checks


def _verify_manifest():
    path = PKG / 'SOURCE_MANIFEST.json'
    result = {'checks': {}, 'errors': [], 'local_checks': []}
    try:
        manifest = _load_json(path)
    except Exception as exc:
        result['errors'].append(f'manifest parse: {exc!r}')
        return result, None
    required_status = {
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_conformance': 'NOT_RUN',
        'cognitive_evaluation': 'NOT_RUN',
        'training_calls': 0,
        'inference_calls': 0,
        'promotion': 'NONE',
    }
    result['checks']['manifest_mandatory_status_fields'] = all(
        manifest.get(key) == value for key, value in required_status.items())
    if not result['checks']['manifest_mandatory_status_fields']:
        result['errors'].append('manifest mandatory status fields mismatch')
    local = _manifest_local_checks(manifest)
    result['local_checks'] = local
    result['checks']['manifest_local_source_hashes_match'] = bool(local) and all(
        entry['matched'] for entry in local)
    result['checks']['manifest_missing_sources_empty'] = (
        manifest.get('missing_or_inaccessible_required_sources') == [])
    revisions = manifest.get('source_revisions') or {}
    evaluator = revisions.get('evaluator_side_phase14c') or {}
    commit = evaluator.get('pinned_commit')
    ref = evaluator.get('files_manifest_ref') or {}
    eval_ok = False
    eval_detail = {}
    if commit == '0c8636b0fd1715235963206beb5262ac98781ff6' and isinstance(ref, dict):
        ref_path = REPO / ref.get('path', '')
        ref_exists = bool(ref.get('path')) and ref_path.is_file()
        ref_hash_match = ref_exists and _sha256(ref_path) == ref.get('sha256')
        eval_detail = {
            'pinned_commit': commit,
            'files_manifest_ref': ref,
            'ref_exists': ref_exists,
            'ref_hash_match': ref_hash_match,
        }
        if ref_exists and ref_hash_match:
            try:
                parent_manifest = _load_json(ref_path)
                pointer = ref.get('json_pointer', '')
                target = parent_manifest
                for raw in [part for part in pointer.split('/') if part]:
                    token = raw.replace('~1', '/').replace('~0', '~')
                    target = target[int(token)] if isinstance(target, list) else target[token]
                parent_commit = (((parent_manifest.get('source_revisions') or {})
                                  .get('evaluator_side_phase14c') or {})
                                 .get('pinned_commit'))
                valid_hashes = isinstance(target, list) and len(target) == 45 and all(
                    isinstance(item, dict)
                    and isinstance(item.get('sha256'), str)
                    and len(item['sha256']) == 64
                    and all(char in '0123456789abcdef' for char in item['sha256'])
                    for item in target)
                eval_ok = bool(valid_hashes and parent_commit == commit)
                eval_detail.update({
                    'evaluator_file_count': len(target) if isinstance(target, list) else None,
                    'sha256_values_valid': valid_hashes,
                    'parent_manifest_commit_matches': parent_commit == commit,
                })
            except Exception as exc:
                eval_detail['error'] = repr(exc)
    if eval_detail:
        result['evaluator'] = eval_detail
    result['checks']['evaluator_source_provenance_verified'] = bool(eval_ok)
    if not eval_ok:
        result['errors'].append('evaluator source provenance verification failed')
    return result, manifest


def _verify_native_references(manifest, local_checks):
    checks = {}
    native_entries = [
        entry for entry in local_checks if entry['group'] == 'native_references']
    checks['native_reference_hashes_match'] = bool(native_entries) and all(
        entry['matched'] for entry in native_entries)
    historical = REPO / 'NEXUS-156A' / 'synthesis156a.py'
    historical_untouched = False
    historical_hash_matches = False
    if historical.is_file():
        expected = None
        revisions = (manifest or {}).get('source_revisions') or {}
        for entry in (revisions.get('native_references') or {}).get('files') or []:
            if entry.get('path') == 'NEXUS-156A/synthesis156a.py':
                expected = entry.get('sha256')
        historical_hash_matches = bool(expected and _sha256(historical) == expected)
        try:
            ast.parse(historical.read_text(encoding='utf-8'))
        except SyntaxError:
            historical_untouched = historical_hash_matches
    checks['historical_156a_defect_preserved_and_hash_matched'] = bool(
        historical_untouched and historical_hash_matches)
    import_hits = []
    import_regex = re.compile(
        r'^\s*(?:from\s+[^\n]*synthesis156a|import\s+[^\n]*synthesis156a)',
        re.MULTILINE)
    forbidden_regex = re.compile(r'^\s*(?:from|import)\s+[^\n]*NEXUS[-_]156A', re.MULTILINE)
    for path in PKG.rglob('*.py'):
        text = path.read_text(encoding='utf-8', errors='replace')
        for pattern_name, regex in (('synthesis156a_import', import_regex),
                                    ('nexus_156a_import', forbidden_regex)):
            if regex.search(text):
                import_hits.append({'file': path.relative_to(PKG).as_posix(), 'pattern': pattern_name})
    checks['no_functional_dependency_on_historical_156a'] = not import_hits
    native_ok = all(checks.values())
    return {
        'status': 'PASS' if native_ok else 'FAIL',
        'checks': checks,
        'import_or_dependency_hits': import_hits,
    }


def _verify_matrix(fixture_bundle):
    checks = {}
    details = {}
    path = PKG / 'field_reconciliation_matrix.json'
    md_path = PKG / 'FIELD_RECONCILIATION_MATRIX.md'
    try:
        matrix = _load_json(path)
    except Exception as exc:
        return {'status': 'FAIL', 'checks': {'matrix_json_parse': False}, 'errors': [repr(exc)]}
    md = md_path.read_text(encoding='utf-8') if md_path.is_file() else ''
    rows = matrix.get('rows') or matrix.get('fields') or []
    checks['matrix_required_status_fields'] = bool(
        matrix.get('execution_scope') == 'DESIGN_ONLY'
        and matrix.get('joint_approval') == 'PENDING'
        and matrix.get('native_conformance') == 'NOT_RUN'
        and matrix.get('cognitive_evaluation') == 'NOT_RUN'
        and matrix.get('training_calls') == 0
        and matrix.get('inference_calls') == 0
        and matrix.get('promotion') == 'NONE')
    ids = []
    row_errors = []
    fixture_names = set(fixture_bundle['fixture_by_name'].keys())
    for row in rows:
        rid = row.get('id')
        if not isinstance(rid, str) or not rid:
            row_errors.append({'row': row, 'error': 'missing id'})
            continue
        ids.append(rid)
        if row.get('classification') not in CLASSIFICATIONS:
            row_errors.append({'id': rid, 'error': 'invalid classification'})
        for key in ('scope', 'field', 'r1_contract', 'schema_or_lifecycle',
                    'fixture_refs', 'remaining_limitations'):
            if not row.get(key):
                row_errors.append({'id': rid, 'error': f'missing {key}'})
        for fixture in row.get('fixture_refs') or []:
            if fixture not in fixture_names:
                row_errors.append({'id': rid, 'error': f'unknown fixture {fixture}'})
        if rid not in md:
            row_errors.append({'id': rid, 'error': 'id absent from FIELD_RECONCILIATION_MATRIX.md'})
    checks['matrix_rows_valid'] = bool(rows) and not row_errors
    checks['matrix_ids_unique'] = len(ids) == len(set(ids))
    checks['matrix_matches_markdown_ids'] = bool(rows) and all(rid in md for rid in ids)
    details = {
        'row_count': len(rows),
        'classification_counts': {
            name: sum(1 for row in rows if row.get('classification') == name)
            for name in CLASSIFICATIONS
        },
        'row_errors': row_errors,
    }
    return {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'details': details,
    }


def _normalize_match_text(value):
    return ' '.join(str(value or '').casefold().split())


def _fairness_document_result(text):
    normalized = _normalize_match_text(text)
    missing = [term for term in FAIRNESS_REQUIRED_TERMS if term not in normalized]
    return {
        'passed': not missing,
        'missing_terms': missing,
        'matching': 'casefold + whitespace normalization',
        'required_terms_normalized': list(FAIRNESS_REQUIRED_TERMS),
    }


def _verify_docs_and_consistency(docs):
    checks = {}
    errors = []
    missing = []
    for rel in REQUIRED_DELIVERABLES:
        if not (PKG / rel).is_file():
            missing.append(rel)
    for rel in ('fixtures/valid', 'fixtures/negative'):
        if not (PKG / rel).is_dir():
            missing.append(rel)
    checks['required_deliverables_present'] = not missing
    docs_text = {}
    for name in REQUIRED_DELIVERABLES:
        if name.endswith('.md'):
            path = PKG / name
            if path.is_file():
                docs_text[name] = path.read_text(encoding='utf-8')
    def joined_text():
        return '\n'.join(docs_text.values())

    proposal = docs_text.get('JOINT_CONTRACT_PROPOSAL.md', '')
    autonomy = docs_text.get('LEARNER_EPISTEMIC_AUTONOMY.md', '')
    status_doc = docs_text.get('STATUS_COMPATIBILITY_MATRIX.md', '')
    fairness = docs_text.get('EXPERIMENTAL_FAIRNESS_CONTRACT.md', '')
    gaps = docs_text.get('NATIVE_IMPLEMENTATION_GAPS.md', '')
    traceability = docs_text.get('REMEDIATION_TRACEABILITY_MATRIX.md', '')
    schemas_readme = ((PKG / 'schemas' / 'README.md').read_text(encoding='utf-8')
                      if (PKG / 'schemas' / 'README.md').is_file() else '')
    checks['protocol_version_documented_and_schema_matches'] = bool(
        PROTOCOL_VERSION in proposal
        and SCHEMA_VERSION in proposal
        and (((docs.get('common.defs.json') or {}).get('$defs') or {})
             .get('requestEnvelope', {}).get('properties', {})
             .get('version', {}).get('const') == PROTOCOL_VERSION)
        and (((docs.get('common.defs.json') or {}).get('$defs') or {})
             .get('requestEnvelope', {}).get('properties', {})
             .get('schema_version', {}).get('const') == SCHEMA_VERSION))
    checks['schemas_readme_lists_entry_points'] = bool(
        'request_envelope.schema.json' in schemas_readme
        and 'response_envelope.schema.json' in schemas_readme
        and all(f'ops/{op}.payload.schema.json' in schemas_readme for op in OPS))
    checks['epistemic_autonomy_invariant_present'] = (
        'The educator may provide information, instruction, observations, demonstrations and feedback.' in autonomy
        and 'HRL/Frontier' in autonomy
        and 'own conclusions' in autonomy)
    checks['responsibility_and_gaps_documents_present'] = bool(
        'COGNITIVE_RESPONSIBILITY_MATRIX.md' in docs_text
        and 'LEARNER_STATE_CONTRACT.md' in docs_text
        and 'EVIDENCE_AND_COMMITMENT_CONTRACT.md' in docs_text
        and 'EXAMINATION_ISOLATION_CONTRACT.md' in docs_text
        and 'R12' in gaps and 'NEXUS-156A' in gaps)
    checks['status_matrix_covers_four_dimensions_and_prohibitions'] = bool(
        all(term in status_doc for term in (
            'transport_status', 'protocol_status', 'learner_outcome',
            'cognitive_outcome', 'protocol_violation', 'resource_exhausted',
            'abstain_insufficient_evidence', 'unsupported'))
        and 'accepted' in status_doc)
    fairness_result = _fairness_document_result(fairness)
    checks['fairness_document_defines_all_arms_and_arm_d'] = fairness_result['passed']
    # Validator regressions for normalized (case-insensitive) fairness matching:
    # the actual document contains 'Supervision' (capitalized) and must pass;
    # a synthetic mixed-case document must pass; removing a required term must
    # still fail. These test the validator, not the fairness contract.
    varied_case_text = (
        'ARM A Arm B arm c ARM D ORDER Supervision EXPOSURE Prerequisite '
        'RESOURCE No Additional Educational Exposure BASELINE MANDATORY ABSTENTION')
    varied_case_result = _fairness_document_result(varied_case_text)
    actual_missing_fairness = _fairness_document_result(fairness.replace('Arm D', ''))
    synthetic_missing = varied_case_text.replace('Supervision', '')
    synthetic_missing_result = _fairness_document_result(synthetic_missing)
    checks['validator_regression_case_insensitive_document_matching'] = bool(
        fairness_result['passed']
        and varied_case_result['passed']
        and 'Supervision' in fairness)
    checks['validator_regression_missing_fairness_term_rejected'] = bool(
        actual_missing_fairness['passed'] is False
        and 'arm d' in actual_missing_fairness['missing_terms']
        and synthetic_missing_result['passed'] is False
        and 'supervision' in synthetic_missing_result['missing_terms'])
    fairness_validator_regression = {
        'actual_document_passed': fairness_result['passed'],
        'actual_document_missing_terms': fairness_result['missing_terms'],
        'mixed_case_document_passed': varied_case_result['passed'],
        'mixed_case_document_missing_terms': varied_case_result['missing_terms'],
        'actual_document_missing_arm_d_rejected': not actual_missing_fairness['passed'],
        'actual_document_missing_terms_when_arm_d_removed': actual_missing_fairness['missing_terms'],
        'synthetic_missing_supervision_rejected': not synthetic_missing_result['passed'],
        'synthetic_missing_terms': synthetic_missing_result['missing_terms'],
    }
    checks['traceability_matrix_covers_probes_and_controls'] = bool(
        all(probe in traceability for probe in REQUIRED_PROBES)
        and 'requested_policy' in traceability
        and 'verify_hashes' in traceability
        and 'schema entry' in traceability.lower())
    checks['status_fields_documented'] = all(
        token in joined_text()
        for token in ('DESIGN_ONLY', 'PENDING', 'NOT_RUN', 'NONE'))
    checks['not_proven_claims_are_explicit'] = (
        'not' in joined_text().lower()
        and 'semantic' in joined_text().lower()
        and ('schema' in joined_text().lower()))
    # Schema-level static invariant assertions.
    defs = (docs.get('common.defs.json') or {}).get('$defs') or {}
    req = defs.get('requestEnvelope') or {}
    feedback = defs.get('feedbackItem') or {}
    query = defs.get('queryPayload') or {}
    checks['schema_separates_request_and_event_identity'] = bool(
        'request_id' in (req.get('required') or [])
        and 'event_id' in (req.get('required') or [])
        and 'uuid4' in (req.get('properties') or {}).get('request_id', {}).get('$ref', '')
        and 'eventId' in (req.get('properties') or {}).get('event_id', {}).get('$ref', ''))
    checks['schema_query_mutually_exclusive'] = (
        isinstance(query.get('oneOf'), list) and len(query.get('oneOf')) == 2)
    checks['schema_feedback_has_no_tutor_policy_field'] = bool(
        'requested_policy' not in (feedback.get('properties') or {}))
    return {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'missing_deliverables': missing,
        'documents_present': sorted(docs_text.keys()),
        'fairness_check': fairness_result,
        'fairness_validator_regression': fairness_validator_regression,
    }


def _parent_defect_reproduction():
    parent_path = REPO / 'NEXUS-170-DESIGN-B' / 'schemas' / 'joint_contract.v0_2.proposal.schema.json'
    items = []
    summary = {
        'parent_schema_path': str(parent_path),
        'parent_schema_exists': parent_path.is_file(),
        'items': items,
    }
    if not parent_path.is_file():
        summary['error'] = 'parent schema unavailable'
        return summary
    try:
        parent = _load_json(parent_path)
    except Exception as exc:
        summary['error'] = repr(exc)
        return summary
    root_validator = Draft202012Validator(parent)
    empty_accepted = root_validator.is_valid({})
    arbitrary = {'op': 'grade', 'gold_answer': '2', 'expected_answer': '2'}
    arbitrary_accepted = root_validator.is_valid(arbitrary)
    defs = parent.get('$defs') or {}
    feedback_item = defs.get('feedbackItem') or {}
    reload_payload = defs.get('reloadPayload') or {}
    teach_item = defs.get('teachItem') or {}
    observe_item = defs.get('observeItem') or {}
    query_payload = defs.get('queryPayload') or {}
    response_env = defs.get('responseEnvelope') or {}
    request_env = defs.get('requestEnvelope') or {}
    cognitive = defs.get('cognitiveOutcome') or {}

    def has_condition_requiring(schema, field):
        for rule in schema.get('allOf') or []:
            if isinstance(rule, dict):
                then = rule.get('then') or {}
                if isinstance(then, dict) and field in (then.get('required') or []):
                    return True
        return False

    feedback_allof = json.dumps(feedback_item.get('allOf') or [])
    response_allof = json.dumps(response_env.get('allOf') or [])
    request_allof = json.dumps(request_env.get('allOf') or [])
    items.extend([
        {
            'id': 'R01',
            'finding': 'Parent root schema has no effective root constraint; empty JSON object accepted as message',
            'evidence': {
                'root_keys': sorted(parent.keys()),
                'has_root_ref': '$ref' in parent,
                'has_root_required': 'required' in parent,
                'empty_object_valid_under_parent_root': empty_accepted,
            },
            'reproduced': bool(empty_accepted and '$ref' not in parent),
        },
        {
            'id': 'R02',
            'finding': 'Prohibited gold-answer fields accepted by parent root entry point; targeted query payload rejects unknown top-level fields but nested arbitrary context object can carry them',
            'evidence': {
                'arbitrary_gold_object_valid_under_parent_root': arbitrary_accepted,
                'query_payload_has_legitimately_available_context_property': 'legitimately_available_context' in (query_payload.get('properties') or {}),
                'query_payload_additionalProperties': query_payload.get('additionalProperties'),
            },
            'reproduced': bool(arbitrary_accepted),
        },
        {
            'id': 'R03',
            'finding': 'Unknown operation accepted by parent root entry point (root inactive); direct requestEnvelope would enforce op enum',
            'evidence': {
                'unknown_op_object_valid_under_parent_root': arbitrary_accepted,
                'request_envelope_op_enum': ((request_env.get('properties') or {}).get('op') or {}).get('enum'),
            },
            'reproduced': bool(arbitrary_accepted),
        },
        {
            'id': 'R04',
            'finding': 'Raw-language examination request with supplied semantic interpretation accepted at root; parent query contract is not mutually exclusive and has arbitrary context object',
            'evidence': {
                'arbitrary_object_valid_under_parent_root': arbitrary_accepted,
                'query_payload_oneOf_present': 'oneOf' in query_payload,
                'query_payload_has_legitimately_available_context': 'legitimately_available_context' in (query_payload.get('properties') or {}),
            },
            'reproduced': bool(arbitrary_accepted and 'oneOf' not in query_payload),
        },
        {
            'id': 'R05',
            'finding': 'Parent observe item has no conditional requiring before/after/tokens for a before/after world-state observation',
            'evidence': {
                'observe_item_keys': sorted(observe_item.keys()),
                'observe_item_has_allOf': 'allOf' in observe_item,
                'observe_item_required': observe_item.get('required'),
            },
            'reproduced': 'allOf' not in observe_item,
        },
        {
            'id': 'R06',
            'finding': 'Parent paired-annotation teaching item does not require its annotation (conditional only forbids annotation for non-paired types)',
            'evidence': {
                'teach_item_allOf': teach_item.get('allOf'),
                'paired_annotation_requirement_present': has_condition_requiring(teach_item, 'annotation'),
            },
            'reproduced': not has_condition_requiring(teach_item, 'annotation'),
        },
        {
            'id': 'R07',
            'finding': 'Parent feedback item requires no valid target reference',
            'evidence': {
                'feedback_item_required': feedback_item.get('required'),
                'feedback_item_has_target_condition': 'allOf' in feedback_item and 'target' in feedback_allof,
            },
            'reproduced': not ('allOf' in feedback_item and 'target' in feedback_allof),
        },
        {
            'id': 'R08',
            'finding': 'Parent reload payload allows hash verification to be disabled via verify_hashes:false',
            'evidence': {
                'reload_payload_has_verify_hashes': 'verify_hashes' in (reload_payload.get('properties') or {}),
                'verify_hashes_schema': (reload_payload.get('properties') or {}).get('verify_hashes'),
            },
            'reproduced': 'verify_hashes' in (reload_payload.get('properties') or {}),
        },
        {
            'id': 'R09',
            'finding': 'Parent response envelope has no rule prohibiting accepted cognitive answer with protocol_violation',
            'evidence': {
                'response_envelope_allOf_mentions_protocol_violation': 'protocol_violation' in response_allof,
                'protocol_status_enum': ((response_env.get('properties') or {}).get('protocol_status') or {}).get('enum'),
            },
            'reproduced': 'protocol_violation' not in response_allof,
        },
        {
            'id': 'N01',
            'finding': 'Newly confirmed: parent feedback schema exposes tutor-directed requested_policy and retraction policy enum',
            'evidence': {
                'feedback_properties': sorted((feedback_item.get('properties') or {}).keys()),
                'requested_policy_schema': (feedback_item.get('properties') or {}).get('requested_policy'),
                'feedback_kind_enum': ((feedback_item.get('properties') or {}).get('feedback_kind') or {}).get('enum'),
            },
            'reproduced': 'requested_policy' in (feedback_item.get('properties') or {}),
        },
        {
            'id': 'N02',
            'finding': 'Newly confirmed: parent cognitive outcome revision includes tutor-policy outcome field, not learner-owned revision recording only',
            'evidence': {
                'revision_schema': ((cognitive.get('properties') or {}).get('revision') or {}).get('properties'),
            },
            'reproduced': 'policy_outcome' in ((((cognitive.get('properties') or {}).get('revision') or {}).get('properties') or {})),
        },
        {
            'id': 'N03',
            'finding': 'Parent request_id/event_id are separate fields with no equality enforcement; documentation described them as optional aliases',
            'evidence': {
                'request_id_schema': (request_env.get('properties') or {}).get('request_id'),
                'event_id_schema': (request_env.get('properties') or {}).get('event_id'),
                'request_envelope_allOf_mentions_event_id': 'event_id' in request_allof,
            },
            'reproduced': bool(
                (request_env.get('properties') or {}).get('event_id') is not None
                and 'event_id' not in request_allof),
        },
    ])
    reproduced = sum(1 for item in items if item.get('reproduced'))
    summary['reproduced_count'] = reproduced
    summary['total'] = len(items)
    summary['all_expected_parent_defects_reproduced'] = reproduced == len(items)
    return summary


def _tier3(docs, fixture_bundle):
    checks = {}
    details = {}
    docs_result = _verify_docs_and_consistency(docs)
    checks.update(docs_result['checks'])
    details['documents'] = docs_result
    matrix_result = _verify_matrix(fixture_bundle)
    checks.update(matrix_result['checks'])
    details['matrix'] = matrix_result
    manifest_result, manifest = _verify_manifest()
    checks.update(manifest_result['checks'])
    checks['manifest_json_parse'] = manifest is not None
    details['manifest'] = manifest_result
    native_result = _verify_native_references(manifest, manifest_result.get('local_checks') or [])
    checks.update(native_result['checks'])
    details['native_references'] = native_result
    reproduction = _parent_defect_reproduction()
    details['parent_defect_reproduction'] = reproduction
    checks['parent_review_defects_reproduced'] = bool(
        reproduction.get('all_expected_parent_defects_reproduced'))
    return {
        'status': 'PASS' if all(checks.values()) else 'FAIL',
        'checks': checks,
        'details': details,
    }


def _run_all(out):
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'SCHEMA_CONFORMANCE_FAILED',
        'design_status': 'REVISED_JOINT_CONTRACT_REMEDIATION_PARTIAL',
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_conformance': 'NOT_RUN',
        'cognitive_evaluation': 'NOT_RUN',
        'training_calls': 0,
        'inference_calls': 0,
        'training_updates': 0,
        'promotion': 'NONE',
        'validator': {
            'python': sys.version.split()[0],
            'jsonschema': _package_version('jsonschema'),
            'schema_draft': 'https://json-schema.org/draft/2020-12/schema',
        },
        'schema_meta_validation_is_not_message_validation': True,
        'semantic_isolation_claimed': False,
    }
    docs, parse_errors = _build_schema_bundle()
    registry, by_uri, registry_errors = _make_registry(docs)
    entry_validators = {}
    for rel in EXECUTABLE_ENTRY_POINTS:
        doc = docs.get(rel)
        if not isinstance(doc, dict):
            continue
        try:
            entry_validators[rel] = Draft202012Validator(doc, registry=registry)
        except Exception as exc:
            registry_errors.append({'file': rel, 'validator': repr(exc)})
    tier1 = _tier1(docs, parse_errors, registry, by_uri, entry_validators)
    fixture_bundle = _run_fixtures(entry_validators)
    tier2 = _tier2(docs, fixture_bundle)
    tier3 = _tier3(docs, fixture_bundle)
    result['tiers'] = {
        'tier1_schema_integrity': tier1,
        'tier2_message_conformance': tier2,
        'tier3_contract_consistency': tier3,
        'tier4_lifecycle_integrity': {
            'status': 'NOT_RUN',
            'reason': 'REQUIRES_NATIVE_ADAPTER',
            'note': 'Static/synthetic schema checks only; lifecycle invariants require an approved adapter.',
        },
        'tier5_native_cognitive_evaluation': {
            'status': 'NOT_RUN',
            'reason': 'REQUIRES_APPROVED_NATIVE_EXPERIMENT',
            'note': 'No native learner execution, training, inference or examination was performed.',
        },
    }
    result['registry_errors'] = registry_errors
    result['validator_regressions'] = {
        'missing_executable_entry_detected': bool(
            tier1['checks'].get('validator_regression_missing_executable_entry_detected')),
        'shared_library_distinguished': bool(
            tier1['checks'].get('validator_regression_shared_library_distinguished')),
        'case_insensitive_document_matching': bool(
            tier3['checks'].get('validator_regression_case_insensitive_document_matching')),
        'missing_required_fairness_term_rejected': bool(
            tier3['checks'].get('validator_regression_missing_fairness_term_rejected')),
    }
    result['entry_point_accounting'] = {
        'executable_entry_point_identities': tier1.get('entry_points', {}).get(
            'expected_executable_entry_point_identities'),
        'shared_definition_library': tier1.get('entry_points', {}).get(
            'shared_definition_library'),
        'actual_validator_identities': tier1.get('entry_points', {}).get(
            'actual_validator_identities'),
        'passes': tier1.get('entry_points', {}).get('passed'),
    }
    result['parent_defect_reproduction'] = tier3['details'].get('parent_defect_reproduction')
    failed_checks = []
    for tier_key in ('tier1_schema_integrity', 'tier2_message_conformance', 'tier3_contract_consistency'):
        for name, passed in (result['tiers'][tier_key].get('checks') or {}).items():
            if not passed:
                failed_checks.append({'tier': tier_key, 'check': name})
    all_pass = bool(
        tier1['status'] == 'PASS' and tier2['status'] == 'PASS'
        and tier3['status'] == 'PASS' and not registry_errors)
    result['failed_checks'] = failed_checks
    result['tier1_status'] = tier1['status']
    result['tier2_status'] = tier2['status']
    result['tier3_status'] = tier3['status']
    result['tier4_status'] = 'NOT_RUN'
    result['tier5_status'] = 'NOT_RUN'
    result['status'] = 'SCHEMA_CONFORMANCE_COMPLETE' if all_pass else 'SCHEMA_CONFORMANCE_FAILED'
    result['design_status'] = (
        'REVISED_JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW' if all_pass
        else 'REVISED_JOINT_CONTRACT_REMEDIATION_PARTIAL')
    result['seconds'] = round(time.monotonic() - started, 3)
    fixture_path = out / 'fixture-results.json'
    if not fixture_path.exists():
        _write_json(fixture_path, {
            'fixtures_total': tier2['fixtures_total'],
            'positive_fixtures': tier2['positive_fixtures'],
            'negative_fixtures': tier2['negative_fixtures'],
            'passed': tier2['fixtures_passed'],
            'failed': tier2['fixtures_failed'],
            'results': tier2['fixture_results'],
        })
    result['fixture_results_file'] = str(fixture_path)
    return result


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
    if JONSCHEMA_IMPORT_ERROR is not None:
        summary = {
            'version': VERSION,
            'status': 'FAIL_MISSING_DEPENDENCY',
            'design_status': 'REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING',
            'execution_scope': 'DESIGN_ONLY',
            'joint_approval': 'PENDING',
            'native_conformance': 'NOT_RUN',
            'cognitive_evaluation': 'NOT_RUN',
            'training_calls': 0,
            'inference_calls': 0,
            'promotion': 'NONE',
            'error': f'jsonschema/referencing import failed: {JONSCHEMA_IMPORT_ERROR}',
            'seconds': round(time.monotonic() - started, 3),
        }
        _write_json(out / 'summary.json', summary)
        print(json.dumps({'stage': 'ERROR', 'status': summary['status'],
                          'error': summary['error'], 'folder': str(out)},
                         ensure_ascii=True), flush=True)
        return 2
    try:
        summary = _run_all(out)
        _write_json(out / 'summary.json', summary)
        print(json.dumps({
            'stage': 'DONE', 'status': summary['status'],
            'design_status': summary['design_status'],
            'tier1': summary['tier1_status'], 'tier2': summary['tier2_status'],
            'tier3': summary['tier3_status'], 'tier4': summary['tier4_status'],
            'tier5': summary['tier5_status'],
            'fixtures_passed': summary['tiers']['tier2_message_conformance']['fixtures_passed'],
            'fixtures_total': summary['tiers']['tier2_message_conformance']['fixtures_total'],
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if summary['status'] == 'SCHEMA_CONFORMANCE_COMPLETE' else 2
    except Exception:
        summary = {
            'version': VERSION,
            'status': 'FAIL',
            'design_status': 'REVISED_JOINT_CONTRACT_REMEDIATION_PARTIAL',
            'execution_scope': 'DESIGN_ONLY',
            'joint_approval': 'PENDING',
            'native_conformance': 'NOT_RUN',
            'cognitive_evaluation': 'NOT_RUN',
            'training_calls': 0,
            'inference_calls': 0,
            'promotion': 'NONE',
            'error': traceback.format_exc(),
            'seconds': round(time.monotonic() - started, 3),
        }
        path = out / 'summary.json'
        if path.exists():
            path = out / 'error-summary.json'
        _write_json(path, summary)
        print(json.dumps({'stage': 'ERROR', 'detail': traceback.format_exc()},
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
