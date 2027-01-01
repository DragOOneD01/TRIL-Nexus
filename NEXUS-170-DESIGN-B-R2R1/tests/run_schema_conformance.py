"""NEXUS-170-DESIGN-B-R2R1 executable schema + synthetic design conformance runner.

Allowed design validation only: JSON parsing, Draft 2020-12 meta-validation,
static reference resolution, executable entry-point checks, preserved R1R1/R2
legacy fixtures and schemas, R2R1 synthetic/schema fixtures, explicit mechanical
R1R1 migrated counterparts, TRIL-CJ-1 canonicalization vectors V01-V28,
preserved L01-L11 plus R2R1 strict identity/replay/state-scope lifecycle
reference cases, independent-inventory manifest completeness reference cases,
R2 defect reproduction probes, and design/source consistency.

Does NOT execute the native learner, a production adapter, native inference,
training, sealed examination or cognitive evaluation. Tier 4 native integration
and Tier 5 independent cognitive evaluation are NOT_RUN; promotion NONE.

Usage:
  python -u -B tests/run_schema_conformance.py --out runs/schema-conformance-v1
"""

import argparse
import copy
import hashlib
import importlib.util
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
import lifecycle_reference as reference

VERSION = 'NEXUS-170-DESIGN-B-R2R1'
PROTOCOL = 'tril-nexus-educational-contract'
VERSION_TEXT = '0.4-proposed-joint-m1'
SCHEMA_VERSION = 'tril-educational-interface/0.4-proposed-joint-m1'
PROFILE = 'm1-candidate-r2'
OPS = ['reset', 'teach', 'observe', 'feedback', 'query', 'save', 'reload', 'inspect']
SCHEMA_DIR = PKG / 'schemas'
LEGACY_R1R1_SCHEMA_DIR = PKG / 'legacy' / 'r1r1' / 'schemas'
LEGACY_R1R1_FIXTURE_DIR = PKG / 'legacy' / 'r1r1' / 'fixtures'
LEGACY_R2_SCHEMA_DIR = PKG / 'legacy' / 'r2' / 'schemas'
LEGACY_R2_FIXTURE_DIR = PKG / 'legacy' / 'r2' / 'fixtures'
VALID_DIR = PKG / 'fixtures' / 'valid'
NEGATIVE_DIR = PKG / 'fixtures' / 'negative'
R2R1_VALID_DIR = PKG / 'fixtures' / 'r2r1' / 'valid'
R2R1_NEGATIVE_DIR = PKG / 'fixtures' / 'r2r1' / 'negative'
RUNS_DIR = PKG / 'runs'
R2_PACKAGE_DIR = REPO / 'NEXUS-170-DESIGN-B-R2'
R1R1_PACKAGE_DIR = REPO / 'NEXUS-170-DESIGN-B-R1R1'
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
    'R2_TO_R2R1_CHANGELOG.md', 'INTEGRITY_DEFECT_REPRODUCTION.md',
    'CURRENT_LEARNER_BASELINE.md', 'CURRENT_LEARNER_BASELINE.json',
    'NATIVE_INTEGRATION_BOUNDARIES.md', 'R2R1_REGRESSION_REPORT.md',
    'SNAPSHOT_MANIFEST_REQUIREMENTS.json', 'RENE_JOINT_REVIEW_BRIEF.md',
    'SOURCE_MANIFEST.json',
    'schemas/common.defs.json', 'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json',
    'tests/run_schema_conformance.py', 'tests/tril_canonical.py',
    'tests/migrate_r1r1_fixtures.py', 'tests/lifecycle_reference.py',
    'validate_design.py', 'fixtures/lifecycle_cases.json',
    'fixtures/lifecycle_cases_r2r1.json', 'fixtures/manifest_cases.json',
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


def _run_canonical_vectors():
    doc = _load_json(PKG / 'CANONICALIZATION_VECTORS.json')
    results = []
    vector_ids = []
    for vector in doc.get('vectors') or []:
        vid = vector['id']
        vector_ids.append(vid)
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
    original_ids = [f'V{i:02d}' for i in range(1, 13)]
    original_results = [r for r in results if r['id'] in original_ids]
    return {
        'status': 'PASS' if results and all(r['passed'] for r in results) else 'FAIL',
        'total': len(results),
        'passed': sum(1 for r in results if r['passed']),
        'vector_ids': vector_ids,
        'original_v01_v12_present': all(vid in vector_ids for vid in original_ids),
        'original_v01_v12_all_pass': bool(
            len(original_results) == 12
            and all(r['passed'] for r in original_results)),
        'results': results,
    }


def _run_legacy_lifecycle_cases():
    path = PKG / 'fixtures' / 'lifecycle_cases.json'
    cases = _load_json(path).get('cases') or []
    results = []
    for case in cases:
        accept, reason = reference.check_legacy_lifecycle_case(case)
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
        'status': 'PASS' if len(results) == 11 and all(r['passed'] for r in results) else 'FAIL',
        'total': len(results),
        'passed': sum(1 for r in results if r['passed']),
        'results': results,
        'note': 'Preserved original R2 L01-L11 synthetic reference cases; legacy checker retained for immutable historical fixtures, not the strict R2R1 checker.',
    }


def _resolve_identity_case(case, base_record, base_continuation):
    data = case.get('input') or {}
    first = copy.deepcopy(base_record)
    second = copy.deepcopy(base_record)
    second.update(copy.deepcopy(data.get('second_overrides') or {}))
    continuation = None
    if data.get('use_continuation') or data.get('continuation_overrides'):
        continuation = copy.deepcopy(base_continuation)
        continuation.update(copy.deepcopy(data.get('continuation_overrides') or {}))
        if continuation.get('continuation_digest') == 'AUTO_VALID':
            body = {key: continuation.get(key) for key in (
                'continuation_id', 'experiment_id', 'learner_id', 'run_id',
                'arm_id', 'seed', 'old_session_id', 'new_session_id',
                'snapshot_id', 'state_hash', 'core_hash',
                'frozen_component_manifest_sha256',
                'mutable_state_manifest_sha256', 'event_ledger_sha256')}
            continuation['continuation_digest'] = canon.domain_digest(
                'tril-continuation-v1', body)
    return {
        'first': first, 'second': second,
        'restored_after_cold_reload': bool(data.get('restored_after_cold_reload', False)),
        'continuation': continuation,
    }


def _run_identity_state_cases():
    doc = _load_json(PKG / 'fixtures' / 'lifecycle_cases_r2r1.json')
    base_record = doc.get('base_record') or {}
    base_continuation = doc.get('base_continuation') or {}
    identity_results = []
    state_results = []
    for case in doc.get('cases') or []:
        kind = case.get('kind')
        if kind == 'identity_replay':
            resolved = _resolve_identity_case(case, base_record, base_continuation)
            outcome = reference.check_identity_case({'input': resolved})
            expected = case.get('expected') or {}
            passed = all(outcome.get(k) == v for k, v in expected.items())
            identity_results.append({
                'id': case.get('id'), 'name': case.get('name'),
                'expected': expected, 'actual': outcome, 'passed': passed,
            })
        elif kind == 'state_scope':
            outcome = reference.check_state_scope_case(case)
            expected = case.get('expected') or {}
            passed = all(outcome.get(k) == v for k, v in expected.items())
            state_results.append({
                'id': case.get('id'), 'name': case.get('name'),
                'expected': expected, 'actual': outcome, 'passed': passed,
            })
    required_identity = [f'I{i:02d}' for i in range(1, 17)]
    required_state = [f'S{i:02d}' for i in range(1, 7)]
    identity_ids = [r['id'] for r in identity_results]
    state_ids = [r['id'] for r in state_results]
    return {
        'identity_status': 'PASS' if (
            all(i in identity_ids for i in required_identity)
            and identity_results and all(r['passed'] for r in identity_results)) else 'FAIL',
        'state_scope_status': 'PASS' if (
            all(i in state_ids for i in required_state)
            and state_results and all(r['passed'] for r in state_results)) else 'FAIL',
        'identity_total': len(identity_results),
        'identity_passed': sum(1 for r in identity_results if r['passed']),
        'state_total': len(state_results),
        'state_passed': sum(1 for r in state_results if r['passed']),
        'identity_results': identity_results,
        'state_results': state_results,
        'note': 'Synthetic test-only reference checker; NOT native adapter or lifecycle enforcement.',
    }


def _raw_sha_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _manifest_base(doc, requirements):
    base_files = copy.deepcopy(doc['base_files'])
    base_context = copy.deepcopy(doc['base_context'])
    approved = copy.deepcopy(doc['approved_baseline'])
    required_frozen = [item['path'] for item in
                       requirements.get('required_frozen_artifacts') or []]
    optional = list(requirements.get('optional_artifacts') or [])
    approved['file_hashes'] = {
        path: _raw_sha_text(base_files[path]) for path in required_frozen
    }
    approved.setdefault('frozen_component_manifest', {})
    approved['frozen_component_manifest']['file_hashes'] = {
        path: approved['file_hashes'][path] for path in required_frozen
    }
    base_context['persistent_state'] = copy.deepcopy(base_context.get('persistent_state', {}))
    base_context['admin_state'] = copy.deepcopy(base_context.get('admin_state', {}))
    enabled = list(base_context.get('enabled_components') or [])
    persistent_map = requirements.get('persistent_cognitive_component_paths') or {}
    primary_paths = requirements.get('primary_component_journal_paths') or {}
    required_persistent = []
    for component in enabled:
        required_persistent.extend(persistent_map.get(component) or [])
    required_admin = list(requirements.get('required_administrative_artifacts') or [])
    required_all = required_frozen + required_persistent + required_admin
    for path in required_all:
        if path not in base_files:
            raise RuntimeError(f'manifest fixture missing base file: {path}')
    return {
        'base_files': base_files, 'base_context': base_context,
        'approved': approved, 'required_frozen': required_frozen,
        'required_persistent': required_persistent, 'required_admin': required_admin,
        'required_all': required_all, 'optional': optional,
        'enabled': enabled, 'primary_paths': primary_paths,
    }


def _resolve_manifest_case(case, base):
    base_files = base['base_files']
    base_context = base['base_context']
    approved = base['approved']
    mutations = case.get('mutations') or {}
    actual_files = copy.deepcopy(base_files)
    symlinks = []
    digest_override = None
    simulate_restore_attempt = False

    # Optional paths can be specifically omitted from actual files.
    if mutations.get('omit_optional_from_actual'):
        for path in base['optional']:
            actual_files.pop(path, None)

    omit_manifest = set(mutations.get('omit_from_manifest') or [])
    omit_after = set(mutations.get('omit_from_actual') or [])
    for path in omit_after:
        actual_files.pop(path, None)

    # Base manifest file entries from actual files before additions.
    files_entries = [
        {'path': path, 'sha256': _raw_sha_text(content)}
        for path, content in sorted(actual_files.items())
        if path not in omit_manifest
    ]

    manifest = {
        'manifest_schema_version': requirements_manifest_version(),
        'snapshot_id': base_context['snapshot_id'],
        'experiment_id': base_context['experiment_id'],
        'learner_id': base_context['learner_id'],
        'run_id': base_context['run_id'],
        'session_id': base_context['session_id'],
        'arm_id': base_context['arm_id'],
        'seed': base_context['seed'],
        'state_hash': canon.domain_digest(
            'tril-state-v1', base_context['persistent_state']),
        'core_hash': approved['core_hash'],
        'frozen_component_identity': {
            'identifier': approved['identifier'],
            'core_hash': approved['core_hash'],
            'core_hashes': copy.deepcopy(approved['core_hashes']),
        },
        'component_hashes': {
            component: _raw_sha_text(actual_files[base['primary_paths'][component]])
            for component in base['enabled']
        },
        'event_ledger_sha256': canon.domain_digest(
            'tril-admin-state-v1', base_context['admin_state']),
        'files': files_entries,
    }
    manifest['frozen_component_manifest_sha256'] = canon.domain_digest(
        'tril-manifest-v1', approved['frozen_component_manifest'])
    manifest['mutable_state_manifest_sha256'] = canon.domain_digest(
        'tril-mutable-state-v1', reference.mutable_manifest_projection(manifest))

    # Apply fixture mutations.
    add_artifact = mutations.get('add_evidence_artifact')
    if isinstance(add_artifact, dict):
        path = add_artifact['path']
        content = add_artifact.get('content', '')
        actual_files[path] = content
        manifest['files'].append({'path': path, 'sha256': _raw_sha_text(content)})
    duplicate = mutations.get('duplicate_manifest_entry')
    if isinstance(duplicate, dict):
        path = duplicate['path']
        for entry in list(manifest['files']):
            if entry.get('path') == path:
                manifest['files'].append(copy.deepcopy(entry))
                break
    override_hash = mutations.get('override_file_hash')
    if isinstance(override_hash, dict):
        for entry in manifest['files']:
            if entry.get('path') == override_hash['path']:
                entry['sha256'] = override_hash['sha256']
    if isinstance(mutations.get('override_manifest_fields'), dict):
        manifest.update(copy.deepcopy(mutations['override_manifest_fields']))
    if mutations.get('frozen_component_core_hash_override') is not None:
        core_override = mutations['frozen_component_core_hash_override']
        manifest['core_hash'] = core_override
        manifest['frozen_component_identity'] = copy.deepcopy(
            manifest.get('frozen_component_identity') or {})
        manifest['frozen_component_identity']['core_hash'] = core_override
    if isinstance(mutations.get('override_component_hash'), dict):
        manifest['component_hashes'] = copy.deepcopy(
            manifest.get('component_hashes') or {})
        manifest['component_hashes'].update(
            copy.deepcopy(mutations['override_component_hash']))
    if mutations.get('symlinks'):
        symlinks = list(mutations['symlinks'])
    if mutations.get('simulate_restore_attempt'):
        simulate_restore_attempt = True
    if mutations.get('manifest_digest_override') is not None:
        digest_override = mutations['manifest_digest_override']

    # Refresh derived mutable manifest digest unless explicitly overridden.
    explicit_overrides = mutations.get('override_manifest_fields') or {}
    if 'mutable_state_manifest_sha256' not in explicit_overrides:
        manifest['mutable_state_manifest_sha256'] = canon.domain_digest(
            'tril-mutable-state-v1', reference.mutable_manifest_projection(manifest))
    manifest_digest = (
        digest_override if digest_override is not None
        else canon.domain_digest('tril-snapshot-manifest-v1', manifest))
    return {
        'id': case.get('id'), 'name': case.get('name'),
        'input': {
            'manifest': manifest,
            'manifest_digest': manifest_digest,
            'actual_files': actual_files,
            'symlinks': symlinks,
            'context': base_context,
            'approved_baseline': approved,
            'simulate_restore_attempt': simulate_restore_attempt,
        },
        'expected': case.get('expected') or {},
    }


def requirements_manifest_version():
    return _load_json(PKG / 'SNAPSHOT_MANIFEST_REQUIREMENTS.json').get(
        'manifest_schema_version', 'tril-snapshot-manifest/1')


def _run_manifest_cases(out):
    requirements = _load_json(PKG / 'SNAPSHOT_MANIFEST_REQUIREMENTS.json')
    doc = _load_json(PKG / 'fixtures' / 'manifest_cases.json')
    base = _manifest_base(doc, requirements)
    results = []
    resolved_cases = []
    for case in doc.get('cases') or []:
        resolved = _resolve_manifest_case(case, base)
        resolved_cases.append(resolved)
        outcome = reference.check_snapshot_manifest(resolved, requirements)
        expected = resolved['expected']
        passed = all(outcome.get(k) == v for k, v in expected.items())
        results.append({
            'id': resolved['id'], 'name': resolved['name'],
            'expected': expected, 'actual': outcome, 'passed': passed,
        })
    _write_json(out / 'manifest-cases-resolved.json', {
        'case_set': doc.get('case_set'),
        'note': doc.get('note'),
        'cases': resolved_cases,
    })
    required_ids = [f'M{i:02d}' for i in range(1, 20)]
    ids = [r['id'] for r in results]
    return {
        'status': 'PASS' if (
            all(i in ids for i in required_ids)
            and results and all(r['passed'] for r in results)) else 'FAIL',
        'total': len(results),
        'passed': sum(1 for r in results if r['passed']),
        'results': results,
        'note': 'Synthetic test-only manifest completeness reference checker; expected inventory from SNAPSHOT_MANIFEST_REQUIREMENTS.json + synthetic approved baseline, not from supplied manifest; NOT native adapter/atomic restore.',
    }


def _run_defect_reproduction(identity_state, manifest_result, canonical_result):
    details = {}
    try:
        # 1) Original R2 canonicalizer numeric defect.
        r2_canon_spec = importlib.util.spec_from_file_location(
            '_r2_original_canonical_probe',
            R2_PACKAGE_DIR / 'tests' / 'tril_canonical.py')
        r2_canon = importlib.util.module_from_spec(r2_canon_spec)
        r2_canon_spec.loader.exec_module(r2_canon)
        probe_text = '{"n":0.000001}'
        original_canonical = r2_canon.canonicalize(
            r2_canon.parse_json_strict(probe_text))
        corrected_canonical = canon.canonicalize(
            canon.parse_json_strict(probe_text))
        details['canonicalization'] = {
            'probe': probe_text,
            'r2_original_output': original_canonical,
            'r2_original_defect_reproduced': original_canonical == '{"n":1e-6}',
            'r2r1_corrected_output': corrected_canonical,
            'r2r1_corrected_matches_spec': corrected_canonical == '{"n":0.000001}',
        }
        # Supplementary: original R2 lone-surrogate key failure mode.
        try:
            bad = r2_canon.canonicalize(
                r2_canon.parse_json_strict('{"\\ud800":1}'))
            original_surrogate = f'unexpected_accept:{bad!r}'
        except Exception as exc:
            original_surrogate = type(exc).__name__ + ':' + str(exc)
        try:
            canon.canonicalize(canon.parse_json_strict('{"\\ud800":1}'))
            corrected_surrogate = 'unexpected_accept'
        except canon.CanonicalError as exc:
            corrected_surrogate = 'CanonicalError:' + str(exc)
        details['canonicalization']['supplementary_lone_surrogate_key'] = {
            'r2_original': original_surrogate,
            'r2r1_corrected': corrected_surrogate,
            'r2r1_corrected_rejects_as_canonical_error': corrected_surrogate == 'CanonicalError:lone_surrogate',
        }

        # 2) Original R2 identity/replay checker defect (only learner/arm checked).
        r2_runner_spec = importlib.util.spec_from_file_location(
            '_r2_original_runner_probe',
            R2_PACKAGE_DIR / 'tests' / 'run_schema_conformance.py')
        r2_runner = importlib.util.module_from_spec(r2_runner_spec)
        saved_path = list(sys.path)
        try:
            r2_runner_spec.loader.exec_module(r2_runner)
        finally:
            sys.path[:] = saved_path
        first = {
            'experiment_id': 'exp-one', 'learner_id': 'learner-a',
            'run_id': 'run-one', 'session_id': 'sess-0123456789abcdef',
            'arm_id': 'arm-A', 'seed': 20270101,
            'request_id': '11111111-1111-4111-8111-111111111111',
            'event_id': 'evt-0123456789abcdef',
            'event_digest': 'a' * 64, 'evidence_digest': 'b' * 64,
        }
        second = copy.deepcopy(first)
        second['experiment_id'] = 'exp-other'
        second['request_id'] = '22222222-2222-4222-8222-222222222222'
        r2_probe = {'kind': 'event_replay',
                    'input': {'first': first, 'second': second}}
        original_accept, original_reason = r2_runner._lifecycle_check(r2_probe)
        corrected = reference.check_identity_case({
            'input': {'first': first, 'second': second,
                      'restored_after_cold_reload': False,
                      'continuation': None}})
        details['identity_replay'] = {
            'probe': 'same event/learner/arm/digest but different experiment_id',
            'r2_original_accept': original_accept,
            'r2_original_reason': original_reason,
            'r2_original_defect_reproduced': bool(
                original_accept is True
                and original_reason == 'idempotent_replay_no_duplicate_mutation'),
            'r2r1_corrected_accept': corrected.get('lifecycle_accept'),
            'r2r1_corrected_reason': corrected.get('reason_code'),
            'r2r1_corrected_rejects_cross_experiment': bool(
                corrected.get('lifecycle_accept') is False
                and corrected.get('reason_code') == 'cross_experiment_replay'),
            'r2r1_identity_case_I06_passed': all(
                r['passed'] for r in identity_state.get('identity_results', [])
                if r.get('id') == 'I06'),
        }

        # 3) Original R2 manifest completeness checker defect.
        hello_sha = canon.raw_bytes_digest('hello')
        manifest_probe = {
            'kind': 'manifest_integrity',
            'input': {'files': {'journal.json': 'hello'},
                      'manifest_files': {'journal.json': hello_sha}},
        }
        original_manifest_accept, original_manifest_reason = (
            r2_runner._lifecycle_check(manifest_probe))
        corrected_manifest = next(
            (r for r in manifest_result.get('results', []) if r.get('id') == 'M08'),
            None)
        details['manifest_completeness'] = {
            'probe': 'manifest lists only journal.json with a valid hash; independent required component/admin artifacts absent',
            'r2_original_accept': original_manifest_accept,
            'r2_original_reason': original_manifest_reason,
            'r2_original_defect_reproduced': bool(
                original_manifest_accept is True
                and original_manifest_reason == 'manifest_verified'),
            'r2r1_corrected_case_M08': corrected_manifest,
            'r2r1_corrected_rejects_incomplete': bool(
                corrected_manifest is not None
                and corrected_manifest.get('actual', {}).get('lifecycle_accept') is False
                and corrected_manifest.get('actual', {}).get('reason_code') == 'missing_required_artifact'),
        }
        flags = [
            details['canonicalization']['r2_original_defect_reproduced'],
            details['canonicalization']['r2r1_corrected_matches_spec'],
            details['identity_replay']['r2_original_defect_reproduced'],
            details['identity_replay']['r2r1_corrected_rejects_cross_experiment'],
            details['manifest_completeness']['r2_original_defect_reproduced'],
            details['manifest_completeness']['r2r1_corrected_rejects_incomplete'],
        ]
        status = 'COMPLETE' if all(flags) else 'PARTIAL'
    except Exception:
        details['error'] = traceback.format_exc()
        status = 'BLOCKED'
    details['status'] = status
    details['note'] = ('Design/time synthetic probe only; original R2 modules loaded read-only to reproduce reported defects. No native learner run, no validation claim by author.')
    return details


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
    checks['manifest_contract_constants'] = bool(
        manifest.get('contract_version_proposed') == VERSION_TEXT
        and manifest.get('schema_version_proposed') == SCHEMA_VERSION
        and manifest.get('m1_profile_proposed') == PROFILE)
    checks['manifest_missing_sources_empty'] = (
        manifest.get('missing_or_inaccessible_required_sources') == [])
    checks['manifest_head_and_native_baseline_recorded'] = bool(
        manifest.get('local_head_commit')
        == '9b74b619d528dd175b4a8c35fbeb61341778d650'
        and manifest.get('primary_tril_baseline_commit')
        == '5334647cba1ce42146328754347ecf628b49901b')
    rev = manifest.get('source_revisions') or {}
    parent = rev.get('r1r1_parent_package') or {}
    tree_digest, tree_count = _tree_digest(R1R1_PACKAGE_DIR)
    checks['r1r1_tree_digest_matches'] = bool(
        tree_digest == parent.get('tree_digest_sha256')
        and tree_count == parent.get('non_runs_file_count'))
    r2_parent = rev.get('r2_published_package') or {}
    r2_digest, r2_count = _tree_digest(R2_PACKAGE_DIR)
    checks['r2_published_tree_digest_matches'] = bool(
        r2_digest == r2_parent.get('tree_digest_sha256')
        and r2_count == r2_parent.get('non_runs_file_count'))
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
    r2_preserved = rev.get('r2_preserved_copies') or {}
    r2_schema_digest, r2_schema_count = _tree_digest(
        PKG / 'legacy' / 'r2' / 'schemas')
    r2_fixture_digest, r2_fixture_count = _tree_digest(
        PKG / 'legacy' / 'r2' / 'fixtures')
    checks['legacy_r2_copies_match_manifest'] = bool(
        r2_schema_digest == r2_preserved.get('schemas_tree_digest_sha256')
        and r2_schema_count == r2_preserved.get('schemas_file_count')
        and r2_fixture_digest == r2_preserved.get('fixtures_tree_digest_sha256')
        and r2_fixture_count == r2_preserved.get('fixtures_file_count'))
    native_ok = True
    for entry in rev.get('native_operation_sources') or []:
        src = REPO / entry['path']
        if not src.is_file() or _sha(src) != entry.get('sha256'):
            native_ok = False
            errors.append(f'native source hash mismatch: {entry.get("path")}')
    checks['native_operation_source_hashes_match'] = native_ok
    baseline_ok = True
    for entry in rev.get('current_learner_baseline_sources') or []:
        src = REPO / entry['path']
        if not src.is_file() or _sha(src) != entry.get('sha256'):
            baseline_ok = False
            errors.append(f'baseline source hash mismatch: {entry.get("path")}')
    checks['current_learner_baseline_source_hashes_match'] = bool(
        rev.get('current_learner_baseline_sources') and baseline_ok)
    checkpoint_ok = True
    for entry in rev.get('hrl_checkpoints') or []:
        src = REPO / entry['path']
        if not src.is_file() or _sha(src) != entry.get('sha256'):
            checkpoint_ok = False
            errors.append(f'HRL checkpoint hash mismatch: {entry.get("path")}')
    checks['hrl_checkpoint_hashes_match'] = bool(
        len(rev.get('hrl_checkpoints') or []) == 4 and checkpoint_ok)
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
    checks['native_mapping_design_version'] = data.get('design_version') == VERSION
    checks['native_mapping_no_unified_entry_point'] = data.get(
        'unified_native_learner_entry_point') is False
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
    checks['decision_matrix_rows_valid'] = bool(len(rows) >= 22 and not row_errors)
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
    new_topic_tokens = (
        'canonicalization correction', 'identity and replay correction',
        'manifest completeness', 'administrative protocol state',
        'current learner baseline', 'native integration boundaries')
    matrix_topics = ' '.join(str(row.get('topic', '')).lower() for row in rows)
    checks['decision_matrix_r2r1_correction_topics'] = all(
        token in matrix_topics or token in register.lower()
        for token in new_topic_tokens)
    checks['decision_register_no_joint_approval'] = (
        'joint_approval=PENDING' in register
        and 'not jointly approved' in register.lower())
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
            'large', 'Non-finite', 'domain', 'raw artifact', 'joint approval',
            '0.000001', '1e-7', '1e20', '1e21', '-0.0', 'safe integer',
            'lone UTF-16 surrogates', 'tril-cj1-sha256-v1'))
    checks['lifecycle_contract_covers_renes_and_r2r1_cases'] = has(
        docs.get('LIFECYCLE_INTEGRITY_CONTRACT.md', ''), (
            'L05', 'L06', 'L07', 'M02', 'M08', 'M12', 'expected inventory',
            'missing required', 'symlink', 'no partial restoration',
            'cold reload', 'Frozen components', 'transient',
            'administrative protocol state', 'evaluator-owned'))
    checks['identity_replay_contract_complete'] = has(
        docs.get('IDENTITY_AND_REPLAY_CONTRACT.md', ''), (
            'event_id', 'request_id', 'idempotency', 'conflicting duplicate',
            'cross-learner', 'cross-arm', 'cross-experiment', 'cross-run',
            'cross_seed_replay', 'authorized cold-reload continuation',
            'unauthorized session change', 'invalid continuation identity',
            'duplicate event identity with different evidence',
            'save and cold reload', 'exactly-once', 'correlation'))
    checks['evidence_accounting_contract_complete'] = has(
        docs.get('EVIDENCE_ACCOUNTING_CONTRACT.md', ''), (
            'offered', 'processed', 'consumed', 'rejected', 'deferred',
            'double-count', 'provenance', 'startup', 'steady-state',
            'administrative records excluded'))
    checks['examination_contract_complete'] = has(
        docs.get('EXAMINATION_ISOLATION_CONTRACT.md', ''), (
            'raw-language examination', 'structured diagnostic', 'transient',
            'state_mutation_allowed', 'custody', 'sealed',
            'administrative protocol state', 'tril-admin-state-v1',
            'tril-state-v1', 'evaluator-owned', 'hidden source'))
    checks['autonomy_preserved_r1r1'] = bool(
        _sha(PKG / 'LEARNER_EPISTEMIC_AUTONOMY.md')
        == _sha(R1R1_PACKAGE_DIR / 'LEARNER_EPISTEMIC_AUTONOMY.md'))
    checks['m1_scope_plan_and_brief_complete'] = all(
        (PKG / name).is_file() for name in (
            'M1_IMPLEMENTATION_SCOPE.md', 'M1_ACCEPTANCE_PLAN.md',
            'RENE_JOINT_REVIEW_BRIEF.md', 'R1R1_TO_R2_CHANGELOG.md',
            'R2_TO_R2R1_CHANGELOG.md'))
    checks['r2r1_new_docs_required_content'] = (
        has(docs.get('INTEGRITY_DEFECT_REPRODUCTION.md', ''), (
            '0.000001', '1e-6', 'complete identity', 'manifest missing', 'reproduced'))
        and has(docs.get('NATIVE_INTEGRATION_BOUNDARIES.md', ''), (
            'no single existing native learner entry point', 'M1 adapter',
            'forbidden', 'raw-language', 'autonomous reconsideration'))
        and has(docs.get('R2R1_REGRESSION_REPORT.md', ''), (
            'V01', 'L01', 'I01', 'M01', 'NOT_RUN'))
        and has(docs.get('R2_TO_R2R1_CHANGELOG.md', ''), (
            'TRIL-CJ-1', 'identity', 'manifest', 'administrative', 'baseline')))
    baseline_json = None
    try:
        baseline_json = _load_json(PKG / 'CURRENT_LEARNER_BASELINE.json')
    except Exception:
        baseline_json = None
    components = (baseline_json or {}).get('components') or {}
    required_components = ('L', 'W', 'P', 'C', 'S', 'R11_TIER4',
                           'R12_R12R1', 'HRL_FRONTIER')
    baseline_component_fields = (
        'experiment_version', 'source_paths', 'native_callables',
        'required_checkpoints', 'required_persistent_state', 'dependencies',
        'existing_acquisition_mechanism', 'existing_mobilization_mechanism',
        'existing_composition_mechanism', 'existing_verification_mechanism',
        'existing_revision_or_recovery_mechanism', 'actual_hrl_involvement',
        'existing_integration_boundaries', 'historical_validation_evidence',
        'known_unsupported_behavior', 'availability_status')
    checks['current_learner_baseline_complete'] = bool(
        baseline_json
        and baseline_json.get('design_version') == VERSION
        and (baseline_json.get('mandatory_baseline_question') or {}).get(
            'single_existing_native_learner_entry_point_exposes_required_operations') is False
        and all(component in components for component in required_components)
        and all(
            all(field in components.get(component, {})
                and components.get(component, {}).get(field) is not None
                for field in baseline_component_fields)
            for component in required_components)
        and has(docs.get('CURRENT_LEARNER_BASELINE.md', ''), (
            'No.', 'single existing native learner entry point', 'NEXUS-169A',
            'NEXUS-169B', 'R12', 'NATIVE_AVAILABLE', 'NATIVE_PARTIAL',
            'AVAILABLE_BUT_NOT_INTEGRATED', 'UNSUPPORTED', 'UNVERIFIED')))
    checks['native_integration_boundaries_documented'] = (
        (PKG / 'NATIVE_INTEGRATION_BOUNDARIES.md').is_file()
        and (PKG / 'CURRENT_LEARNER_BASELINE.json').is_file())
    checks['manifest_requirements_present'] = bool(
        _load_json(PKG / 'SNAPSHOT_MANIFEST_REQUIREMENTS.json').get(
            'required_frozen_artifacts'))
    return {'checks': checks, 'errors': errors, 'missing_deliverables': missing}


def _run_all(out):
    started = time.monotonic()
    result = {
        'version': VERSION,
        'status': 'SCHEMA_CONFORMANCE_FAILED',
        'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_PARTIAL',
        'integrity_defect_reproduction': 'BLOCKED',
        'canonicalization_validation': 'NOT_RUN',
        'identity_and_replay_reference_validation': 'NOT_RUN',
        'manifest_completeness_reference_validation': 'NOT_RUN',
        'current_learner_baseline_identification': 'NOT_RUN',
        'schema_validation': 'NOT_RUN',
        'historical_regression_validation': 'NOT_RUN',
        'execution_scope': 'DESIGN_ONLY',
        'joint_approval': 'PENDING',
        'native_adapter_implementation': 'NOT_STARTED',
        'native_inference': 'NOT_RUN',
        'training': 'NOT_RUN',
        'independent_cognitive_evaluation': 'NOT_RUN',
        'historical_mechanisms_modified': 'NONE',
        'capability_promotion': 'NONE',
        'design_completeness': 'PARTIAL',
        'lifecycle_design_validation': 'FAIL',
        'tier4_native_integration': 'NOT_RUN',
        'tier5_independent_cognitive_evaluation': 'NOT_RUN',
        'validation_scope': (
            'Design-only: schema integrity/conformance, immutable R1R1 and R2 '
            'legacy regression, explicit migrated counterparts, TRIL-CJ-1 '
            'vectors V01-V28, preserved L01-L11 plus strict R2R1 identity/'
            'replay/state-scope and manifest-completeness synthetic reference '
            'cases, R2 defect reproduction probes, learner baseline/source '
            'consistency. NOT native adapter execution, NOT lifecycle/'
            'cognitive validation.'),
    }
    r2r1_bundle = _load_bundle(SCHEMA_DIR)
    legacy_bundle = _load_bundle(LEGACY_R1R1_SCHEMA_DIR)
    legacy_r2_bundle = _load_bundle(LEGACY_R2_SCHEMA_DIR)
    tier1_checks = {
        'r2r1_schema_parse': not r2r1_bundle['parse_errors'],
        'r2r1_meta_validation': bool(r2r1_bundle['docs']) and not r2r1_bundle['meta_errors'],
        'r2r1_reference_resolution': bool(r2r1_bundle['refs_checked'] and not r2r1_bundle['unresolved_refs']),
        'r2r1_validators_constructed': bool(not r2r1_bundle['validator_errors'] and not r2r1_bundle['registry_errors']),
    }
    r2r1_entry = _entry_checks(r2r1_bundle)
    tier1_checks['r2r1_executable_entry_points'] = r2r1_entry['passed']
    tier1_checks['legacy_r1r1_schema_integrity'] = bool(
        not legacy_bundle['parse_errors'] and not legacy_bundle['meta_errors']
        and not legacy_bundle['unresolved_refs']
        and not legacy_bundle['validator_errors']
        and _entry_checks(legacy_bundle)['passed'])
    tier1_checks['legacy_r2_schema_integrity'] = bool(
        not legacy_r2_bundle['parse_errors'] and not legacy_r2_bundle['meta_errors']
        and not legacy_r2_bundle['unresolved_refs']
        and not legacy_r2_bundle['validator_errors']
        and _entry_checks(legacy_r2_bundle)['passed'])
    tier1 = {
        'status': 'PASS' if all(tier1_checks.values()) else 'FAIL',
        'checks': tier1_checks,
        'r2r1_schema_errors': {k: r2r1_bundle[k] for k in (
            'parse_errors', 'meta_errors', 'unresolved_refs', 'validator_errors')},
        'r2r1_entry_points': r2r1_entry,
        'legacy_r1r1_schema_errors': {k: legacy_bundle[k] for k in (
            'parse_errors', 'meta_errors', 'unresolved_refs', 'validator_errors')},
        'legacy_r2_schema_errors': {k: legacy_r2_bundle[k] for k in (
            'parse_errors', 'meta_errors', 'unresolved_refs', 'validator_errors')},
    }

    r2_original_valid = _run_fixture_set(
        VALID_DIR, True, r2r1_bundle, 'r2_original_valid')
    r2_original_negative = _run_fixture_set(
        NEGATIVE_DIR, False, r2r1_bundle, 'r2_original_negative')
    r2r1_extra_valid = _run_fixture_set(
        R2R1_VALID_DIR, True, r2r1_bundle, 'r2r1_extra_valid')
    r2r1_extra_negative = _run_fixture_set(
        R2R1_NEGATIVE_DIR, False, r2r1_bundle, 'r2r1_extra_negative')
    legacy_valid = _run_fixture_set(
        LEGACY_R1R1_FIXTURE_DIR / 'valid', True, legacy_bundle, 'legacy_r1r1_valid')
    legacy_negative = _run_fixture_set(
        LEGACY_R1R1_FIXTURE_DIR / 'negative', False, legacy_bundle, 'legacy_r1r1_negative')
    migrated_dir = out / 'migrated_r1r1_fixtures'
    migrated_valid = _run_fixture_set(
        LEGACY_R1R1_FIXTURE_DIR / 'valid', True, r2r1_bundle, 'migrated_r1r1_valid',
        out_migrated=migrated_dir / 'valid', migrate=True)
    migrated_negative = _run_fixture_set(
        LEGACY_R1R1_FIXTURE_DIR / 'negative', False, r2r1_bundle, 'migrated_r1r1_negative',
        out_migrated=migrated_dir / 'negative', migrate=True)
    r2_preserved_valid = _run_fixture_set(
        LEGACY_R2_FIXTURE_DIR / 'valid', True, legacy_r2_bundle, 'r2_preserved_valid')
    r2_preserved_negative = _run_fixture_set(
        LEGACY_R2_FIXTURE_DIR / 'negative', False, legacy_r2_bundle, 'r2_preserved_negative')
    r2_original_against_r2r1_schema = (
        _run_fixture_set(VALID_DIR, True, r2r1_bundle, 'r2_original_valid_r2r1_schema')
        + _run_fixture_set(NEGATIVE_DIR, False, r2r1_bundle, 'r2_original_negative_r2r1_schema'))

    lifecycle = _run_legacy_lifecycle_cases()
    identity_state = _run_identity_state_cases()
    manifest_result = _run_manifest_cases(out)
    canonical = _run_canonical_vectors()
    defect_reproduction = _run_defect_reproduction(
        identity_state, manifest_result, canonical)

    all_fixture_results = (
        r2_original_valid + r2_original_negative + r2r1_extra_valid
        + r2r1_extra_negative + legacy_valid + legacy_negative
        + migrated_valid + migrated_negative + r2_preserved_valid
        + r2_preserved_negative + r2_original_against_r2r1_schema)
    failed_fixtures = [r for r in all_fixture_results if not r['passed']]

    r2r1_names = {r['name']: r for r in (
        r2_original_valid + r2_original_negative
        + r2r1_extra_valid + r2r1_extra_negative)}
    required_r2_original_names = (
        'response_reset_m1.json', 'request_teach_m1_retry.json',
        'response_profile_not_supported_m1.json',
        'request_reload_manifest_m1.json', 'request_m1_missing_profile.json',
        'request_m1_unsupported_profile.json',
        'response_m1_reset_missing_capability.json',
        'response_m1_legacy_hash_algorithm.json',
        'response_m1_profile_not_supported_accepted.json',
        'request_m1_feedback_requested_policy.json',
        'request_m1_raw_query_supplied_interpretation.json',
        'request_m1_missing_event_id.json')
    required_r2r1_extra_names = (
        'request_query_raw_exam_context_only_r2r1.json',
        'response_query_unsupported_read_only_hashes_equal_r2r1.json',
        'request_reload_manifest_other_learner_schema_valid_r2r1.json',
        'response_query_state_mutation_allowed_true_r2r1.json',
        'request_query_raw_interpretation_field_r2r1.json',
        'request_reload_manifest_missing_learner_r2r1.json')
    historical_regression_ok = bool(
        len(legacy_valid) == 26 and len(legacy_negative) == 37
        and not [r for r in legacy_valid + legacy_negative if not r['passed']]
        and len(migrated_valid) == 26 and len(migrated_negative) == 37
        and not [r for r in migrated_valid + migrated_negative if not r['passed']]
        and len(r2_preserved_valid) == 4 and len(r2_preserved_negative) == 8
        and not [r for r in r2_preserved_valid + r2_preserved_negative if not r['passed']]
        and len(r2_original_valid) == 4 and len(r2_original_negative) == 8
        and not [r for r in r2_original_valid + r2_original_negative if not r['passed']]
        and not [r for r in r2_original_against_r2r1_schema if not r['passed']])
    tier2_checks = {
        'r2_original_12_fixtures_preserved_and_pass': bool(
            len(r2_original_valid) == 4 and len(r2_original_negative) == 8
            and all(name in r2r1_names and r2r1_names[name]['passed']
                    for name in required_r2_original_names)),
        'r2_original_12_pass_against_preserved_r2_schemas': bool(
            len(r2_preserved_valid) == 4 and len(r2_preserved_negative) == 8
            and not [r for r in r2_preserved_valid + r2_preserved_negative if not r['passed']]),
        'r2r1_extra_schema_fixtures_pass': bool(
            len(r2r1_extra_valid) == 3 and len(r2r1_extra_negative) == 3
            and all(name in r2r1_names and r2r1_names[name]['passed']
                    for name in required_r2r1_extra_names)),
        'legacy_r1r1_original_63_preserved_and_pass': bool(
            len(legacy_valid) == 26 and len(legacy_negative) == 37
            and not [r for r in legacy_valid + legacy_negative if not r['passed']]),
        'migrated_r1r1_counterparts_63_pass': bool(
            len(migrated_valid) == 26 and len(migrated_negative) == 37
            and not [r for r in migrated_valid + migrated_negative if not r['passed']]),
        'all_fixture_expectations_met': not failed_fixtures,
        'lifecycle_reference_cases_L01_L11_preserved': lifecycle['status'] == 'PASS',
        'identity_replay_reference_I01_I16': identity_state['identity_status'] == 'PASS',
        'state_scope_reference_S01_S06': identity_state['state_scope_status'] == 'PASS',
        'manifest_completeness_reference_M01_M19': manifest_result['status'] == 'PASS',
        'canonicalization_vectors_V01_V12_preserved': bool(
            canonical['original_v01_v12_present']
            and canonical['original_v01_v12_all_pass']),
        'canonicalization_vectors_V01_V28': canonical['status'] == 'PASS',
        'integrity_defect_reproduction_complete': (
            defect_reproduction.get('status') == 'COMPLETE'),
    }
    tier2 = {
        'status': 'PASS' if all(tier2_checks.values()) else 'FAIL',
        'checks': tier2_checks,
        'counts': {
            'r2_original_valid': len(r2_original_valid),
            'r2_original_negative': len(r2_original_negative),
            'r2r1_extra_valid': len(r2r1_extra_valid),
            'r2r1_extra_negative': len(r2r1_extra_negative),
            'legacy_r1r1_valid': len(legacy_valid),
            'legacy_r1r1_negative': len(legacy_negative),
            'migrated_r1r1_valid': len(migrated_valid),
            'migrated_r1r1_negative': len(migrated_negative),
            'r2_preserved_valid': len(r2_preserved_valid),
            'r2_preserved_negative': len(r2_preserved_negative),
            'lifecycle_original_cases': lifecycle['total'],
            'identity_cases': identity_state['identity_total'],
            'state_scope_cases': identity_state['state_total'],
            'manifest_cases': manifest_result['total'],
            'canonical_vectors': canonical['total'],
            'canonical_original_12': 12,
        },
        'failed_fixtures': failed_fixtures,
        'fixture_results': all_fixture_results,
        'lifecycle_reference_cases': lifecycle,
        'identity_state_reference_cases': identity_state,
        'manifest_reference_cases': manifest_result,
        'canonicalization_vectors': canonical,
        'defect_reproduction': defect_reproduction,
        'migrated_fixtures_dir': str(migrated_dir),
    }

    manifest_meta = _check_manifest()
    native_result = _check_native_mapping()
    register_result = _check_decision_register()
    doc_result = _check_docs_and_schema_consistency(r2r1_bundle)
    tier3_checks = {}
    tier3_checks.update(manifest_meta['checks'])
    tier3_checks.update(native_result['checks'])
    tier3_checks.update(register_result['checks'])
    tier3_checks.update(doc_result['checks'])
    tier3_checks['defect_reproduction_complete'] = (
        defect_reproduction.get('status') == 'COMPLETE')
    tier3 = {
        'status': 'PASS' if all(tier3_checks.values()) else 'FAIL',
        'checks': tier3_checks,
        'manifest': {'checks': manifest_meta['checks'], 'errors': manifest_meta['errors']},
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
    result['integrity_defect_reproduction'] = defect_reproduction.get('status', 'BLOCKED')
    result['canonicalization_validation'] = (
        'PASS' if tier2_checks['canonicalization_vectors_V01_V12_preserved']
        and tier2_checks['canonicalization_vectors_V01_V28'] else 'FAIL')
    result['identity_and_replay_reference_validation'] = (
        'PASS' if tier2_checks['identity_replay_reference_I01_I16']
        and tier2_checks['state_scope_reference_S01_S06'] else 'FAIL')
    result['manifest_completeness_reference_validation'] = (
        'PASS' if tier2_checks['manifest_completeness_reference_M01_M19'] else 'FAIL')
    result['schema_validation'] = (
        'PASS' if tier1['status'] == 'PASS' and tier2['status'] == 'PASS' else 'FAIL')
    result['historical_regression_validation'] = (
        'PASS' if historical_regression_ok else 'FAIL')
    baseline_ok = bool(
        doc_result['checks'].get('current_learner_baseline_complete')
        and doc_result['checks'].get('native_integration_boundaries_documented'))
    if baseline_ok:
        result['current_learner_baseline_identification'] = 'COMPLETE'
    else:
        result['current_learner_baseline_identification'] = (
            'PARTIAL' if (PKG / 'CURRENT_LEARNER_BASELINE.json').is_file()
            else 'BLOCKED')
    result['lifecycle_design_validation'] = (
        'PASS' if lifecycle['status'] == 'PASS'
        and identity_state['identity_status'] == 'PASS'
        and identity_state['state_scope_status'] == 'PASS'
        and manifest_result['status'] == 'PASS'
        and canonical['status'] == 'PASS' else 'FAIL')
    result['design_completeness'] = 'COMPLETE' if all_ok else 'PARTIAL'
    result['status'] = 'SCHEMA_CONFORMANCE_COMPLETE' if all_ok else 'SCHEMA_CONFORMANCE_FAILED'
    result['design_status'] = (
        'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW'
        if all_ok else 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_PARTIAL')
    result['seconds'] = round(time.monotonic() - started, 3)
    _write_json(out / 'fixture-results.json', {
        'counts': tier2['counts'],
        'results': all_fixture_results,
        'lifecycle_reference_cases': lifecycle,
        'identity_replay_cases': identity_state['identity_results'],
        'state_scope_cases': identity_state['state_results'],
        'manifest_reference_cases': manifest_result,
        'canonicalization_vectors': canonical,
        'defect_reproduction': defect_reproduction,
    })
    _write_json(out / 'defect-reproduction.json', defect_reproduction)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if RUNS_DIR not in out.parents:
        parser.error('--out must be inside NEXUS-170-DESIGN-B-R2R1/runs')
    if out.exists():
        parser.error(f'output directory already exists: {out}')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    if JSONSCHEMA_IMPORT_ERROR is not None:
        summary = {
            'version': VERSION, 'status': 'FAIL_MISSING_DEPENDENCY',
            'design_status': 'M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_VALIDATION_PENDING',
            'design_completeness': 'BLOCKED',
            'integrity_defect_reproduction': 'BLOCKED',
            'canonicalization_validation': 'NOT_RUN',
            'identity_and_replay_reference_validation': 'NOT_RUN',
            'manifest_completeness_reference_validation': 'NOT_RUN',
            'current_learner_baseline_identification': 'NOT_RUN',
            'schema_validation': 'NOT_RUN', 'historical_regression_validation': 'NOT_RUN',
            'lifecycle_design_validation': 'NOT_RUN',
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
            'integrity_defect_reproduction': summary['integrity_defect_reproduction'],
            'canonicalization_validation': summary['canonicalization_validation'],
            'identity_and_replay_reference_validation': summary[
                'identity_and_replay_reference_validation'],
            'manifest_completeness_reference_validation': summary[
                'manifest_completeness_reference_validation'],
            'current_learner_baseline_identification': summary[
                'current_learner_baseline_identification'],
            'schema_validation': summary['schema_validation'],
            'historical_regression_validation': summary[
                'historical_regression_validation'],
            'tier1': summary['tiers']['tier1_schema_integrity']['status'],
            'tier2': summary['tiers']['tier2_schema_conformance']['status'],
            'tier3': summary['tiers']['tier3_design_and_lifecycle_consistency']['status'],
            'tier4': 'NOT_RUN', 'tier5': 'NOT_RUN',
            'folder': str(out)}, ensure_ascii=True), flush=True)
        return 0 if summary['status'] == 'SCHEMA_CONFORMANCE_COMPLETE' else 2
    except Exception:
        summary = {
            'version': VERSION, 'status': 'FAIL',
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
