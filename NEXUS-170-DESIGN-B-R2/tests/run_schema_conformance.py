"""NEXUS-170-DESIGN-B-R2 executable schema + synthetic design conformance runner.

Allowed design validation only: JSON parsing, Draft 2020-12 meta-validation,
static reference resolution, executable entry-point checks, R2 synthetic
fixtures, immutable R1R1 legacy regression, explicit mechanical migrated
counterparts, TRIL-CJ-1 canonicalization vectors, synthetic lifecycle reference
cases (test-only, NOT a native adapter), and design/source consistency.

Does NOT execute the native learner, a production adapter, native inference,
training, sealed examination or cognitive evaluation. Tier 4 native integration
and Tier 5 independent cognitive evaluation are NOT_RUN; promotion NONE.

Usage:
  python -u -B tests/run_schema_conformance.py --out runs/schema-conformance-v1
"""

import argparse
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012
except Exception as exc:  # pragma: no cover
    JSONSCHEMA_IMPORT_ERROR = repr(exc)
    Draft202012Validator = None
    Registry = None
    Resource = None
    DRAFT202012 = None
else:
    JSONSCHEMA_IMPORT_ERROR = None

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parent
if str(PKG / 'tests') not in sys.path:
    sys.path.insert(0, str(PKG / 'tests'))

import tril_canonical as canon
import migrate_r1r1_fixtures as migration

VERSION = 'NEXUS-170-DESIGN-B-R2'
PROTOCOL = 'tril-nexus-educational-contract'
VERSION_TEXT = '0.4-proposed-joint-m1'
SCHEMA_VERSION = 'tril-educational-interface/0.4-proposed-joint-m1'
PROFILE = 'm1-candidate-r2'
OPS = ['reset', 'teach', 'observe', 'feedback', 'query', 'save', 'reload', 'inspect']
SCHEMA_DIR = PKG / 'schemas'
LEGACY_SCHEMA_DIR = PKG / 'legacy' / 'r1r1' / 'schemas'
LEGACY_FIXTURE_DIR = PKG / 'legacy' / 'r1r1' / 'fixtures'
VALID_DIR = PKG / 'fixtures' / 'valid'
NEGATIVE_DIR = PKG / 'fixtures' / 'negative'
RUNS_DIR = PKG / 'runs'
ENTRY_POINTS = [
    'request_envelope.schema.json', 'response_envelope.schema.json',
] + [f'ops/{op}.payload.schema.json' for op in OPS]
ENTRY_EXPECT = {
    'request_envelope.schema.json': 'requestEnvelope',
    'response_envelope.schema.json': 'responseEnvelope',
}
for _op in OPS:
    ENTRY_EXPECT[f'ops/{_op}.payload.schema.json'] = f'{_op}Payload'
INVALID_PROBES = {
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
REQUIRED_DELIVERABLES = [
    'README.md', 'REPORT.md', 'JOINT_CONTRACT_SPECIFICATION.md',
    'JOINT_DECISION_REGISTER.md', 'CONTRACT_RECONCILIATION_MATRIX.json',
    'CANONICAL_SERIALIZATION_SPEC.md', 'CANONICALIZATION_VECTORS.json',
    'LIFECYCLE_INTEGRITY_CONTRACT.md', 'IDENTITY_AND_REPLAY_CONTRACT.md',
    'EVIDENCE_ACCOUNTING_CONTRACT.md', 'LEARNER_EPISTEMIC_AUTONOMY.md',
    'EXAMINATION_ISOLATION_CONTRACT.md', 'NATIVE_OPERATION_MAPPING.md',
    'NATIVE_OPERATION_MAPPING.json', 'M1_IMPLEMENTATION_SCOPE.md',
    'M1_ACCEPTANCE_PLAN.md', 'R1R1_TO_R2_CHANGELOG.md',
    'RENE_JOINT_REVIEW_BRIEF.md', 'SOURCE_MANIFEST.json',
    'schemas/common.defs.json', 'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json',
    'tests/run_schema_conformance.py', 'tests/tril_canonical.py',
    'tests/migrate_r1r1_fixtures.py', 'validate_design.py',
] + [f'schemas/ops/{op}.payload.schema.json' for op in OPS]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _collect_refs(obj, prefix=''):
    refs = []
    if isinstance(obj, dict):
        if isinstance(obj.get('$ref'), str):
            refs.append((prefix or '$', obj['$ref']))
        for key, value in obj.items():
            refs.extend(_collect_refs(value, f'{prefix}/{key}' if prefix else key))
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            refs.extend(_collect_refs(value, f'{prefix}/{index}'))
    return refs


def _resolve_pointer(doc, fragment):
    if fragment in ('', '#'):
        return doc
    if not fragment.startswith('#'):
        raise KeyError('fragment must start with #')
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


def _load_bundle(schema_dir):
    docs = {}
    parse_errors = []
    for path in sorted(Path(schema_dir).rglob('*.json')):
        rel = path.relative_to(schema_dir).as_posix()
        try:
            docs[rel] = _load_json(path)
        except Exception as exc:
            parse_errors.append({'file': rel, 'error': repr(exc)})
    resources = []
    by_uri = {}
    registry_errors = []
    for rel, doc in docs.items():
        sid = doc.get('$id')
        if not isinstance(sid, str) or not sid:
            registry_errors.append({'file': rel, 'error': 'missing $id'})
            continue
        by_uri[sid] = doc
        try:
            resources.append((sid, Resource.from_contents(
                doc, default_specification=DRAFT202012)))
        except Exception as exc:
            registry_errors.append({'file': rel, 'error': repr(exc)})
    registry = Registry().with_resources(resources)
    meta_errors = []
    for rel, doc in docs.items():
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:
            meta_errors.append({'file': rel, 'error': repr(exc)})
    unresolved = []
    ref_count = 0
    for rel, doc in docs.items():
        base = doc.get('$id') or ''
        for where, ref in _collect_refs(doc):
            ref_count += 1
            target = urljoin(base, ref)
            parts = urlsplit(target)
            uri = urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
            try:
                if uri not in by_uri:
                    raise KeyError(uri)
                _resolve_pointer(by_uri[uri], '#' + parts.fragment if parts.fragment else '')
            except Exception as exc:
                unresolved.append({'file': rel, 'where': where, 'ref': ref,
                                   'error': repr(exc)})
    validators = {}
    validator_errors = []
    for rel in ENTRY_POINTS:
        doc = docs.get(rel)
        if not isinstance(doc, dict):
            validator_errors.append({'file': rel, 'error': 'missing entry document'})
            continue
        try:
            validators[rel] = Draft202012Validator(doc, registry=registry)
        except Exception as exc:
            validator_errors.append({'file': rel, 'error': repr(exc)})
    return {
        'docs': docs, 'parse_errors': parse_errors,
        'registry_errors': registry_errors, 'meta_errors': meta_errors,
        'by_uri': by_uri, 'unresolved_refs': unresolved, 'refs_checked': ref_count,
        'validators': validators, 'validator_errors': validator_errors,
    }


def _entry_checks(bundle):
    errors = []
    docs = bundle['docs']
    common = docs.get('common.defs.json') or {}
    defs = common.get('$defs') or {}
    for rel in ENTRY_POINTS:
        doc = docs.get(rel)
        if not isinstance(doc, dict):
            errors.append({'file': rel, 'error': 'missing'})
            continue
        ref = doc.get('$ref')
        if not isinstance(ref, str) or not ref.endswith('#/$defs/' + ENTRY_EXPECT[rel]):
            errors.append({'file': rel, 'error': f'bad root ref {ref!r}'})
        if ENTRY_EXPECT[rel] not in defs:
            errors.append({'file': rel, 'error': 'target definition missing'})
        validator = bundle['validators'].get(rel)
        if validator is None:
            errors.append({'file': rel, 'error': 'validator not constructed'})
            continue
        try:
            outcome = _validate(validator, INVALID_PROBES[rel])
            if outcome['valid']:
                errors.append({'file': rel, 'error': 'invalid probe accepted'})
        except Exception as exc:
            errors.append({'file': rel, 'error': repr(exc)})
    return {'passed': not errors, 'errors': errors,
            'entry_points': sorted(ENTRY_POINTS),
            'validator_count': len(bundle['validators'])}


def _validate(validator, instance):
    errors = sorted(validator.iter_errors(instance),
                    key=lambda e: ([str(p) for p in e.absolute_path], e.message))
    return {'valid': not errors, 'error_count': len(errors),
            'errors': [{'path': [str(p) for p in e.absolute_path],
                        'message': e.message[:500],
                        'validator': getattr(e, 'validator', None)}
                       for e in errors[:5]]}


def _target_for(path):
    name = Path(path).name
    if name.startswith('request_'):
        return 'request_envelope.schema.json'
    if name.startswith('response_'):
        return 'response_envelope.schema.json'
    if name.startswith('payload_'):
        op = name[len('payload_'):].split('_', 1)[0]
        if op in OPS:
            return f'ops/{op}.payload.schema.json'
    return None


def _run_fixture_set(folder, expected_valid, bundle, label, out_migrated=None,
                     migrate=False):
    results = []
    if not folder.is_dir():
        return results
    for path in sorted(Path(folder).glob('*.json')):
        name = path.name
        record = {'set': label, 'name': name, 'expected_valid': expected_valid,
                  'actual_valid': None, 'passed': False, 'entry_point': None,
                  'errors': []}
        try:
            data = _load_json(path)
        except Exception as exc:
            record['errors'] = [{'message': f'parse error: {exc!r}'}]
            results.append(record)
            continue
        if migrate:
            data = migration.migrate_r1r1_message(data)
            if out_migrated is not None:
                out_migrated.mkdir(parents=True, exist_ok=True)
                with (out_migrated / name).open('x', encoding='utf-8',
                                                newline='\n') as stream:
                    json.dump(data, stream, indent=2, ensure_ascii=False,
                              allow_nan=False)
                    stream.write('\n')
        target = _target_for(path)
        record['entry_point'] = target
        if target is None or target not in bundle['validators']:
            record['errors'] = [{'message': f'no validator for {name}'}]
            results.append(record)
            continue
        try:
            outcome = _validate(bundle['validators'][target], data)
        except Exception as exc:
            record['errors'] = [{'message': f'validation exception: {exc!r}'}]
            results.append(record)
            continue
        record['actual_valid'] = outcome['valid']
        record['errors'] = outcome['errors']
        record['passed'] = outcome['valid'] == expected_valid
        results.append(record)
    return results


def _lifecycle_check(case):
    kind = case['kind']
    data = case['input']
    if kind == 'event_replay':
        first, second = data['first'], data['second']
        if first['event_id'] != second['event_id']:
            return True, 'new_educational_event'
        if (first['learner_id'] != second['learner_id']
                or first['arm_id'] != second['arm_id']):
            return False, 'cross_learner_or_arm_replay'
        if first['event_digest'] != second['event_digest']:
            return False, 'conflicting_duplicate_event'
        return True, 'idempotent_replay_no_duplicate_mutation'
    if kind == 'snapshot_identity':
        keys = ('experiment_id', 'learner_id', 'run_id', 'session_id',
                'arm_id', 'seed', 'core_hash')
        if all(data['current'].get(k) == data['manifest'].get(k) for k in keys):
            return True, 'identity_match'
        return False, 'identity_mismatch'
    if kind == 'state_hash_integrity':
        if data.get('algorithm') != 'tril-cj1-sha256-v1':
            return False, 'unsupported_hash_algorithm'
        computed = canon.domain_digest('tril-state-v1', data['state_object'])
        if computed == data.get('claimed_state_hash'):
            return True, 'state_hash_matches'
        return False, 'state_hash_mismatch'
    if kind == 'exam_mutation':
        if data.get('persistent_before') != data.get('persistent_after'):
            return False, 'persistent_state_mutated_in_exam'
        return True, 'persistent_state_unchanged'
    if kind == 'manifest_integrity':
        for rel, content in data.get('files', {}).items():
            expected = data.get('manifest_files', {}).get(rel)
            actual = canon.raw_bytes_digest(str(content))
            if actual != expected:
                return False, 'artifact_byte_hash_mismatch'
        return True, 'manifest_verified'
    return False, 'unknown_lifecycle_case_kind'


def _run_lifecycle_cases():
    path = PKG / 'fixtures' / 'lifecycle_cases.json'
    cases = _load_json(path).get('cases') or []
    results = []
    for case in cases:
        accept, reason = _lifecycle_check(case)
        expected = case.get('expected') or {}
        passed = bool(accept == expected.get('lifecycle_accept')
                      and reason == expected.get('reason_code'))
        results.append({
            'id': case.get('id'), 'name': case.get('name'),
            'kind': case.get('kind'), 'expected': expected,
            'actual': {'lifecycle_accept': accept, 'reason_code': reason},
            'passed': passed,
        })
    return {
        'status': 'PASS' if results and all(r['passed'] for r in results) else 'FAIL',
        'total': len(results),
        'passed': sum(1 for r in results if r['passed']),
        'results': results,
        'note': 'Synthetic test-only lifecycle reference checker; NOT native adapter or native lifecycle enforcement.',
    }


def _run_canonical_vectors():
    doc = _load_json(PKG / 'CANONICALIZATION_VECTORS.json')
    results = []
    for vector in doc.get('vectors') or []:
        vid = vector['id']
        kind = vector['kind']
        record = {'id': vid, 'kind': kind, 'passed': False, 'detail': None}
        try:
            if kind == 'canonicalize':
                parsed = canon.parse_json_strict(vector['input_json'])
                canonical = canon.canonicalize(parsed)
                raw = canon.raw_bytes_digest(canon.canonical_bytes(parsed))
                domains_ok = all(
                    canon.domain_digest(domain, parsed) == digest
                    for domain, digest in vector['expected_domain_digests'].items())
                ok = (canonical == vector['expected_canonical']
                      and raw == vector['expected_raw_sha256'] and domains_ok)
                record['detail'] = {'canonical_match': canonical == vector['expected_canonical'],
                                    'raw_match': raw == vector['expected_raw_sha256'],
                                    'domains_match': domains_ok}
                record['passed'] = ok
            elif kind == 'reject_parse':
                try:
                    parsed = canon.parse_json_strict(vector['input_json'])
                    canon.canonicalize(parsed)
                    record['detail'] = 'unexpected_accept'
                except canon.CanonicalError as exc:
                    record['detail'] = str(exc)
                    record['passed'] = vector['expected_error_fragment'] in str(exc)
            elif kind == 'manifest_paths_valid':
                got = canon.normalize_manifest_paths(vector['input_paths'])
                record['detail'] = got
                record['passed'] = got == vector['expected_paths']
            elif kind == 'manifest_paths_reject':
                rejected = []
                for item in vector['input_paths']:
                    try:
                        canon.normalize_manifest_path(item)
                    except canon.CanonicalError as exc:
                        rejected.append(str(exc))
                record['detail'] = rejected
                record['passed'] = (len(rejected) == len(vector['input_paths'])
                                    and all(vector['expected_error_fragment'] in x
                                            for x in rejected))
        except Exception as exc:
            record['detail'] = repr(exc)
        results.append(record)
    return {
        'status': 'PASS' if results and all(r['passed'] for r in results) else 'FAIL',
        'total': len(results),
        'passed': sum(1 for r in results if r['passed']),
        'results': results,
    }


def _tree_digest(root):
    root = Path(root)
    lines = []
    for path in sorted(root.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith('runs/') or '/runs/' in rel:
            continue
        lines.append(rel + '\n' + _sha(path) + '\n')
    return hashlib.sha256(''.join(lines).encode('utf-8')).hexdigest(), len(lines)


def _check_manifest():
    path = PKG / 'SOURCE_MANIFEST.json'
    checks = {}
    errors = []
    try:
        manifest = _load_json(path)
    except Exception as exc:
        return {'checks': {'manifest_parse': False}, 'errors': [repr(exc)],
                'manifest': None}
    checks['manifest_parse'] = True
    expected_status = {
        'execution_scope': 'DESIGN_ONLY', 'joint_approval': 'PENDING',
        'native_adapter_implementation': 'NOT_STARTED',
        'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
    }
    checks['manifest_required_status_fields'] = all(
        manifest.get(k) == v for k, v in expected_status.items())
    checks['manifest_missing_sources_empty'] = (
        manifest.get('missing_or_inaccessible_required_sources') == [])
    rev = manifest.get('source_revisions') or {}
    parent = rev.get('r1r1_parent_package') or {}
    r1r1_dir = REPO / 'NEXUS-170-DESIGN-B-R1R1'
    tree_digest, tree_count = _tree_digest(r1r1_dir)
    checks['r1r1_tree_digest_matches'] = bool(
        tree_digest == parent.get('tree_digest_sha256')
        and tree_count == parent.get('non_runs_file_count'))
    legacy = rev.get('r2_legacy_r1r1_copies') or {}
    schemas_digest, schemas_count = _tree_digest(
        PKG / 'legacy' / 'r1r1' / 'schemas')
    fixtures_digest, fixtures_count = _tree_digest(
        PKG / 'legacy' / 'r1r1' / 'fixtures')
    checks['legacy_r1r1_copies_match_manifest'] = bool(
        schemas_digest == legacy.get('schemas_tree_digest_sha256')
        and schemas_count == legacy.get('schemas_file_count')
        and fixtures_digest == legacy.get('fixtures_tree_digest_sha256')
        and fixtures_count == legacy.get('fixtures_file_count'))
    native_ok = True
    for entry in rev.get('native_operation_sources') or []:
        src = REPO / entry['path']
        if not src.is_file() or _sha(src) != entry.get('sha256'):
            native_ok = False
            errors.append(f'native source hash mismatch: {entry.get("path")}')
    checks['native_operation_source_hashes_match'] = native_ok
    info_ok = True
    for entry in rev.get('informational_audit_reference') or []:
        src = REPO / entry['path']
        if not src.is_file() or _sha(src) != entry.get('sha256'):
            info_ok = False
    checks['informational_audit_reference_hashes_match'] = info_ok
    eval_doc = rev.get('evaluator_phase15_16') or {}
    eval_files = eval_doc.get('files') or []
    checks['evaluator_pinned_revision_recorded'] = bool(
        eval_doc.get('pinned_commit') == '61600d13970f1a258b73cf48118cec0fc0baf053'
        and len(eval_files) == 28
        and all(isinstance(x.get('sha256'), str) and len(x['sha256']) == 64
                and all(c in '0123456789abcdef' for c in x['sha256'])
                for x in eval_files))
    return {'checks': checks, 'errors': errors, 'manifest': manifest}


def _check_native_mapping():
    path = PKG / 'NATIVE_OPERATION_MAPPING.json'
    checks = {}
    errors = []
    try:
        data = _load_json(path)
    except Exception as exc:
        return {'checks': {'native_mapping_parse': False}, 'errors': [repr(exc)]}
    checks['native_mapping_parse'] = True
    ops = data.get('operations') or {}
    checks['native_mapping_all_eight_ops'] = all(op in ops for op in OPS)
    required = ('r1r1_native_capability', 'm1_capability_status',
                'adapter_classification', 'native_callables',
                'required_dependencies', 'supported_inputs', 'native_output',
                'existing_capability_evidence', 'adapter_responsibility',
                'missing_lifecycle_infrastructure', 'unsupported_behavior',
                'proposed_acceptance_criteria')
    bad = []
    for op, entry in ops.items():
        for key in required:
            if not entry.get(key):
                bad.append({'op': op, 'error': f'missing {key}'})
        for item in entry.get('native_callables') or []:
            src = REPO / item.get('source_path', '')
            if not src.is_file():
                bad.append({'op': op, 'error': 'missing source', 'path': item.get('source_path')})
                continue
            lines = src.read_text(encoding='utf-8', errors='replace').splitlines()
            line = item.get('line')
            if not isinstance(line, int) or not (1 <= line <= len(lines)):
                bad.append({'op': op, 'error': 'invalid line', 'path': item.get('source_path'), 'line': line})
    checks['native_mapping_valid'] = not bad
    checks['native_mapping_scope_boundaries'] = bool(
        ops.get('feedback', {}).get('m1_capability_status') == 'partial'
        and ops.get('query', {}).get('m1_capability_status') == 'partial'
        and ops.get('reset', {}).get('m1_capability_status') == 'supported')
    return {'checks': checks, 'errors': errors, 'invalid': bad}


def _check_decision_register():
    checks = {}
    errors = []
    try:
        matrix = _load_json(PKG / 'CONTRACT_RECONCILIATION_MATRIX.json')
    except Exception as exc:
        return {'checks': {'decision_matrix_parse': False}, 'errors': [repr(exc)]}
    checks['decision_matrix_parse'] = True
    states = matrix.get('decision_states') or []
    rows = matrix.get('rows') or []
    register = (PKG / 'JOINT_DECISION_REGISTER.md').read_text(encoding='utf-8')
    checks['decision_matrix_states_complete'] = all(
        state in states for state in (
            'ALIGNED', 'PROPOSED_RESOLUTION', 'REQUIRES_JOINT_APPROVAL',
            'DEFERRED_BEYOND_M1', 'UNSUPPORTED_NATIVE_CAPABILITY'))
    row_errors = []
    for row in rows:
        if row.get('approval_status') not in states:
            row_errors.append({'id': row.get('id'), 'error': 'invalid status'})
        for key in ('topic', 'learner_side_definition', 'evaluator_side_definition',
                    'proposed_r2_resolution', 'semantic_rationale',
                    'compatibility_implications', 'native_implementation_implications',
                    'validation_requirements', 'approval_status'):
            if not row.get(key):
                row_errors.append({'id': row.get('id'), 'error': f'missing {key}'})
    checks['decision_matrix_rows_valid'] = bool(len(rows) >= 14 and not row_errors)
    checks['decision_register_states_listed'] = all(
        state in register for state in states)
    required_topics = (
        'Contract version', 'Native baseline', 'Request and educational event identity',
        'Frozen-component identity', 'Mutable learner-state identity',
        'Canonical serialization', 'Reset/save/cold-reload integrity',
        'Evidence accounting', 'Resource budgets',
        'Feedback and commitment semantics', 'Examination isolation',
        'Capability and outcome reporting', 'Minimal native adapter scope',
        'Compatibility and migration')
    checks['decision_register_14_topics'] = all(t in register for t in required_topics)
    return {'checks': checks, 'errors': errors, 'row_errors': row_errors}


def _check_docs_and_schema_consistency(r2_bundle):
    checks = {}
    errors = []
    missing = [name for name in REQUIRED_DELIVERABLES if not (PKG / name).is_file()]
    checks['required_deliverables_present'] = not missing
    if missing:
        errors.append('missing deliverables: ' + ', '.join(missing))
    docs = {}
    for name in REQUIRED_DELIVERABLES:
        if name.endswith('.md') and (PKG / name).is_file():
            docs[name] = (PKG / name).read_text(encoding='utf-8')
    spec = docs.get('JOINT_CONTRACT_SPECIFICATION.md', '')
    defs = (r2_bundle['docs'].get('common.defs.json') or {}).get('$defs') or {}
    req = defs.get('requestEnvelope', {}).get('properties', {})
    resp = defs.get('responseEnvelope', {}).get('properties', {})
    checks['schema_version_profile_consts_match'] = bool(
        req.get('version', {}).get('const') == VERSION_TEXT
        and req.get('schema_version', {}).get('const') == SCHEMA_VERSION
        and req.get('m1_profile', {}).get('const') == PROFILE
        and resp.get('version', {}).get('const') == VERSION_TEXT
        and resp.get('schema_version', {}).get('const') == SCHEMA_VERSION
        and resp.get('m1_profile', {}).get('const') == PROFILE
        and VERSION_TEXT in spec and SCHEMA_VERSION in spec and PROFILE in spec)
    def has(text, tokens):
        lower = ' '.join(text.lower().split())
        return all(' '.join(token.lower().split()) in lower for token in tokens)

    checks['spec_declares_status_negotiation'] = has(spec, (
        'profile_not_supported', 'unsupported_operation', 'rejected_invalid_request',
        'completed', 'learner_outcome', 'cognitive_outcome'))
    checks['schema_capability_declaration'] = bool(
        'capability_declaration' in (defs.get('resetResponsePayload', {}).get('required') or [])
        and 'capabilityDeclaration' in defs
        and defs.get('stateHashes', {}).get('properties', {}).get('algorithm', {}).get('enum')
        == ['tril-cj1-sha256-v1']
        and 'profile_not_supported' in (defs.get('protocolStatus', {}).get('enum') or []))
    checks['canonical_spec_complete'] = has(
        docs.get('CANONICAL_SERIALIZATION_SPEC.md', ''), (
            'RFC 8785', 'TRIL-CJ-1', 'UTF-8', 'duplicate', 'Unicode',
            'large', 'Non-finite', 'domain', 'raw artifact', 'joint approval'))
    checks['lifecycle_contract_covers_renes_cases'] = has(
        docs.get('LIFECYCLE_INTEGRITY_CONTRACT.md', ''), (
            'L05', 'L06', 'L07', 'JSON Schema validation', 'no partial restoration',
            'cold reload', 'Frozen components', 'transient'))
    checks['identity_replay_contract_complete'] = has(
        docs.get('IDENTITY_AND_REPLAY_CONTRACT.md', ''), (
            'event_id', 'request_id', 'idempotency', 'conflicting duplicate',
            'cross-learner', 'save and cold reload', 'exactly-once', 'correlation'))
    checks['evidence_accounting_contract_complete'] = has(
        docs.get('EVIDENCE_ACCOUNTING_CONTRACT.md', ''), (
            'offered', 'processed', 'consumed', 'rejected', 'deferred',
            'double-count', 'provenance', 'startup', 'steady-state'))
    checks['examination_contract_complete'] = has(
        docs.get('EXAMINATION_ISOLATION_CONTRACT.md', ''), (
            'raw-language examination', 'structured diagnostic', 'transient',
            'state_mutation_allowed', 'custody', 'sealed'))
    checks['autonomy_preserved_r1r1'] = bool(
        _sha(PKG / 'LEARNER_EPISTEMIC_AUTONOMY.md')
        == _sha(REPO / 'NEXUS-170-DESIGN-B-R1R1' / 'LEARNER_EPISTEMIC_AUTONOMY.md'))
    checks['m1_scope_plan_and_brief_complete'] = all(
        (PKG / name).is_file() for name in (
            'M1_IMPLEMENTATION_SCOPE.md', 'M1_ACCEPTANCE_PLAN.md',
            'RENE_JOINT_REVIEW_BRIEF.md', 'R1R1_TO_R2_CHANGELOG.md'))
    return {'checks': checks, 'errors': errors, 'missing_deliverables': missing}


def _run_all(out):
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'SCHEMA_CONFORMANCE_FAILED',
        'design_status': 'M1_JOINT_CONTRACT_REMEDIATION_PARTIAL',
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_adapter_implementation': 'NOT_STARTED',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
        'design_completeness': 'COMPLETE',
        'schema_validation': 'FAIL',
        'lifecycle_design_validation': 'FAIL',
        'tier4_native_integration': 'NOT_RUN',
        'tier5_independent_cognitive_evaluation': 'NOT_RUN',
        'validation_scope': (
            'Design-only: schema integrity/conformance, immutable R1R1 legacy '
            'regression, explicit migrated counterparts, TRIL-CJ-1 vectors, '
            'test-only synthetic lifecycle reference cases, design consistency. '
            'NOT native adapter execution, NOT lifecycle/cognitive validation.'),
    }
    r2_bundle = _load_bundle(SCHEMA_DIR)
    legacy_bundle = _load_bundle(LEGACY_SCHEMA_DIR)
    tier1_checks = {
        'r2_schema_parse': not r2_bundle['parse_errors'],
        'r2_meta_validation': bool(r2_bundle['docs']) and not r2_bundle['meta_errors'],
        'r2_reference_resolution': bool(r2_bundle['refs_checked'] and not r2_bundle['unresolved_refs']),
        'r2_validators_constructed': bool(not r2_bundle['validator_errors'] and not r2_bundle['registry_errors']),
    }
    r2_entry = _entry_checks(r2_bundle)
    tier1_checks['r2_executable_entry_points'] = r2_entry['passed']
    tier1_checks['legacy_r1r1_schema_integrity'] = bool(
        not legacy_bundle['parse_errors'] and not legacy_bundle['meta_errors']
        and not legacy_bundle['unresolved_refs']
        and not legacy_bundle['validator_errors']
        and _entry_checks(legacy_bundle)['passed'])
    tier1 = {
        'status': 'PASS' if all(tier1_checks.values()) else 'FAIL',
        'checks': tier1_checks,
        'r2_schema_errors': {k: r2_bundle[k] for k in (
            'parse_errors', 'meta_errors', 'unresolved_refs', 'validator_errors')},
        'r2_entry_points': r2_entry,
        'legacy_schema_errors': {k: legacy_bundle[k] for k in (
            'parse_errors', 'meta_errors', 'unresolved_refs', 'validator_errors')},
    }

    r2_valid = _run_fixture_set(VALID_DIR, True, r2_bundle, 'r2_valid')
    r2_neg = _run_fixture_set(NEGATIVE_DIR, False, r2_bundle, 'r2_negative')
    legacy_valid = _run_fixture_set(LEGACY_FIXTURE_DIR / 'valid', True,
                                    legacy_bundle, 'legacy_valid')
    legacy_neg = _run_fixture_set(LEGACY_FIXTURE_DIR / 'negative', False,
                                  legacy_bundle, 'legacy_negative')
    migrated_dir = out / 'migrated_r1r1_fixtures'
    migrated_valid = _run_fixture_set(
        LEGACY_FIXTURE_DIR / 'valid', True, r2_bundle, 'migrated_valid',
        out_migrated=migrated_dir / 'valid', migrate=True)
    migrated_neg = _run_fixture_set(
        LEGACY_FIXTURE_DIR / 'negative', False, r2_bundle, 'migrated_negative',
        out_migrated=migrated_dir / 'negative', migrate=True)
    lifecycle = _run_lifecycle_cases()
    canonical = _run_canonical_vectors()
    all_fixture_results = r2_valid + r2_neg + legacy_valid + legacy_neg + migrated_valid + migrated_neg
    failed_fixtures = [r for r in all_fixture_results if not r['passed']]
    tier2_checks = {
        'r2_own_fixtures': bool(r2_valid and r2_neg and not [r for r in r2_valid + r2_neg if not r['passed']]),
        'legacy_r1r1_original_63_preserved_and_pass': bool(
            len(legacy_valid) == 26 and len(legacy_neg) == 37
            and not [r for r in legacy_valid + legacy_neg if not r['passed']]),
        'migrated_r1r1_counterparts_63_pass': bool(
            len(migrated_valid) == 26 and len(migrated_neg) == 37
            and not [r for r in migrated_valid + migrated_neg if not r['passed']]),
        'all_fixture_expectations_met': not failed_fixtures,
        'lifecycle_reference_cases_L01_L11': lifecycle['status'] == 'PASS',
        'canonicalization_vectors_V01_V12': canonical['status'] == 'PASS',
    }
    r2_names = {r['name']: r for r in r2_valid + r2_neg}
    tier2_checks['r2_required_new_feature_fixtures_pass'] = all(
        name in r2_names and r2_names[name]['passed'] for name in (
            'response_reset_m1.json', 'request_teach_m1_retry.json',
            'response_profile_not_supported_m1.json',
            'request_reload_manifest_m1.json', 'request_m1_missing_profile.json',
            'request_m1_unsupported_profile.json',
            'response_m1_reset_missing_capability.json',
            'response_m1_legacy_hash_algorithm.json',
            'response_m1_profile_not_supported_accepted.json',
            'request_m1_feedback_requested_policy.json',
            'request_m1_raw_query_supplied_interpretation.json',
            'request_m1_missing_event_id.json'))
    tier2 = {
        'status': 'PASS' if all(tier2_checks.values()) else 'FAIL',
        'checks': tier2_checks,
        'counts': {
            'r2_valid': len(r2_valid), 'r2_negative': len(r2_neg),
            'legacy_valid': len(legacy_valid), 'legacy_negative': len(legacy_neg),
            'migrated_valid': len(migrated_valid), 'migrated_negative': len(migrated_neg),
            'lifecycle_cases': lifecycle['total'],
            'canonical_vectors': canonical['total'],
        },
        'failed_fixtures': failed_fixtures,
        'fixture_results': all_fixture_results,
        'lifecycle_reference_cases': lifecycle,
        'canonicalization_vectors': canonical,
        'migrated_fixtures_dir': str(migrated_dir),
    }

    manifest_result = _check_manifest()
    native_result = _check_native_mapping()
    register_result = _check_decision_register()
    doc_result = _check_docs_and_schema_consistency(r2_bundle)
    tier3_checks = {}
    tier3_checks.update(manifest_result['checks'])
    tier3_checks.update(native_result['checks'])
    tier3_checks.update(register_result['checks'])
    tier3_checks.update(doc_result['checks'])
    tier3 = {
        'status': 'PASS' if all(tier3_checks.values()) else 'FAIL',
        'checks': tier3_checks,
        'manifest': {'checks': manifest_result['checks'], 'errors': manifest_result['errors']},
        'native_mapping': {'checks': native_result['checks'], 'invalid': native_result.get('invalid')},
        'decision_register': {'checks': register_result['checks'], 'row_errors': register_result.get('row_errors')},
        'documents': {'checks': doc_result['checks'], 'missing': doc_result['missing_deliverables']},
    }
    tier4 = {'status': 'NOT_RUN', 'reason': 'REQUIRES_APPROVED_NATIVE_ADAPTER_IMPLEMENTATION'}
    tier5 = {'status': 'NOT_RUN', 'reason': 'REQUIRES_APPROVED_INDEPENDENT_EXPERIMENT'}
    result['tiers'] = {
        'tier1_schema_integrity': tier1,
        'tier2_schema_conformance': tier2,
        'tier3_design_and_lifecycle_consistency': tier3,
        'tier4_native_integration': tier4,
        'tier5_independent_cognitive_evaluation': tier5,
    }
    all_ok = tier1['status'] == 'PASS' and tier2['status'] == 'PASS' and tier3['status'] == 'PASS'
    result['schema_validation'] = 'PASS' if tier1['status'] == 'PASS' and tier2['status'] == 'PASS' else 'FAIL'
    result['lifecycle_design_validation'] = 'PASS' if lifecycle['status'] == 'PASS' else 'FAIL'
    result['design_completeness'] = 'COMPLETE' if all_ok else 'PARTIAL'
    result['status'] = 'SCHEMA_CONFORMANCE_COMPLETE' if all_ok else 'SCHEMA_CONFORMANCE_FAILED'
    result['design_status'] = (
        'M1_JOINT_CONTRACT_FINALIZATION_CANDIDATE_READY_FOR_REVIEW'
        if all_ok else 'M1_JOINT_CONTRACT_REMEDIATION_PARTIAL')
    result['seconds'] = round(time.monotonic() - started, 3)
    _write_json(out / 'fixture-results.json', {
        'counts': tier2['counts'],
        'results': all_fixture_results,
        'lifecycle_reference_cases': lifecycle,
        'canonicalization_vectors': canonical,
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS_DIR not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R2/runs')
    if out.exists():
        parser.error(f'output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    if JSONSCHEMA_IMPORT_ERROR is not None:
        summary = {
            'version': VERSION, 'status': 'FAIL_MISSING_DEPENDENCY',
            'design_status': 'M1_JOINT_CONTRACT_VALIDATION_PENDING',
            'design_completeness': 'BLOCKED',
            'schema_validation': 'NOT_RUN', 'lifecycle_design_validation': 'NOT_RUN',
            'execution_scope': 'DESIGN_ONLY', 'joint_approval': 'PENDING',
            'native_adapter_implementation': 'NOT_STARTED',
            'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
            'independent_cognitive_evaluation': 'NOT_RUN',
            'historical_mechanisms_modified': 'NONE', 'capability_promotion': 'NONE',
            'error': JSONSCHEMA_IMPORT_ERROR,
        }
        _write_json(out / 'summary.json', summary)
        print(json.dumps({'stage': 'ERROR', 'status': summary['status'],
                          'error': JSONSCHEMA_IMPORT_ERROR, 'folder': str(out)},
                         ensure_ascii=True), flush=True)
        return 2
    try:
        summary = _run_all(out)
        _write_json(out / 'summary.json', summary)
        print(json.dumps({
            'stage': 'DONE', 'status': summary['status'],
            'design_status': summary['design_status'],
            'schema_validation': summary['schema_validation'],
            'lifecycle_design_validation': summary['lifecycle_design_validation'],
            'tier1': summary['tiers']['tier1_schema_integrity']['status'],
            'tier2': summary['tiers']['tier2_schema_conformance']['status'],
            'tier3': summary['tiers']['tier3_design_and_lifecycle_consistency']['status'],
            'tier4': 'NOT_RUN', 'tier5': 'NOT_RUN',
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if summary['status'] == 'SCHEMA_CONFORMANCE_COMPLETE' else 2
    except Exception:
        summary = {
            'version': VERSION, 'status': 'FAIL',
            'design_status': 'M1_JOINT_CONTRACT_REMEDIATION_PARTIAL',
            'design_completeness': 'BLOCKED', 'schema_validation': 'FAIL',
            'lifecycle_design_validation': 'FAIL',
            'execution_scope': 'DESIGN_ONLY', 'joint_approval': 'PENDING',
            'native_adapter_implementation': 'NOT_STARTED',
            'native_inference': 'NOT_RUN', 'training': 'NOT_RUN',
            'independent_cognitive_evaluation': 'NOT_RUN',
            'historical_mechanisms_modified': 'NONE', 'capability_promotion': 'NONE',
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
