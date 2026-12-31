"""NEXUS-170-DESIGN-A read-only design validator.

Checks design deliverable presence, JSON parseability, authoritative audit
inputs, operation mapping references against the two machine-readable audit
inventories, and prohibits the defective historical NEXUS-156A source as a
functional dependency. This is NOT an implementation, conformance test against
an implementation, training or inference. Writes only a validation summary in
the requested fresh runs folder. `promotion=NONE`.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-170-DESIGN-A'
AUDIT_170 = (
    ROOT / 'NEXUS-170-AUDIT' / 'runs' / 'audit-v1')
AUDIT_R1R2 = (
    ROOT / 'NEXUS-170-AUDIT-R1R2' / 'runs' / 'audit-r1r2-v1')
REQUIRED_FILES = [
    'REPORT.md', 'NATIVE_OPERATION_MAPPING.md',
    'native_operation_mapping.json', 'LEARNER_STATE_CONTRACT.md',
    'EXAMINATION_ISOLATION_CONTRACT.md', 'OPEN_INTERFACE_QUESTIONS.md',
    'IMPLEMENTATION_GAP_INVENTORY.md', 'EVIDENCE_BOUNDARIES.md',
    'REMEDIATION_NEXUS_156A.md',
    'schemas/request_envelope.schema.json',
    'schemas/response_envelope.schema.json',
    'schemas/payloads.schema.json',
]
OPERATIONS = ['reset', 'teach', 'observe', 'feedback', 'query', 'save',
              'reload', 'inspect']
CLASSIFICATIONS = ['AVAILABLE', 'PARTIAL', 'UNSUPPORTED', 'UNVERIFIED']


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _inventory_index():
    index = {}
    for root in (AUDIT_170, AUDIT_R1R2):
        inv = _read(root / 'INTERFACE_INVENTORY.json')
        for comp in inv.get('components') or []:
            rel = comp.get('relative')
            iface = comp.get('interface') or {}
            classes = {}
            for cls in iface.get('classes') or []:
                classes[cls['name']] = {
                    m['name'] for m in (cls.get('methods') or [])}
            functions = {f['name'] for f in iface.get('functions') or []}
            index[rel] = dict(classes=classes, functions=functions)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-170-DESIGN-A/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='DESIGN_ONLY',
        provenance_status='UNKNOWN', promotion='NONE',
        training_updates=0, inference_calls=0, schema_conformance_claimed=False)
    try:
        checks = {}
        missing = [rel for rel in REQUIRED_FILES if not (HERE / rel).is_file()]
        checks['required_files_present'] = bool(not missing)

        json_files = [
            'native_operation_mapping.json',
            'schemas/request_envelope.schema.json',
            'schemas/response_envelope.schema.json',
            'schemas/payloads.schema.json',
        ]
        parsed = {}
        parse_errors = []
        for rel in json_files:
            try:
                parsed[rel] = _read(HERE / rel)
            except Exception as exc:
                parse_errors.append(dict(file=rel, error=repr(exc)))
        checks['json_documents_parse'] = bool(not parse_errors)

        mapping = parsed.get('native_operation_mapping.json') or {}
        ops = mapping.get('operations') or {}
        checks['operations_complete'] = bool(
            list(ops.keys()) == OPERATIONS
            and all(ops[op].get('classification') in CLASSIFICATIONS
                    for op in OPERATIONS))
        checks['classification_rubric_present'] = bool(
            mapping.get('classification_rubric'))

        # Verify referenced native sources/classes/methods exist in audits.
        index = _inventory_index()
        ref_errors = []
        ref_count = 0
        for op, item in ops.items():
            for ref in item.get('existing_interfaces') or []:
                ref_count += 1
                rel = ref.get('source')
                if rel == 'NEXUS-156A/synthesis156a.py':
                    ref_errors.append(dict(
                        operation=op, source=rel,
                        reason='defective historical source prohibited'))
                    continue
                if rel not in index:
                    ref_errors.append(dict(
                        operation=op, source=rel,
                        reason='source not in authoritative inventories'))
                    continue
                if 'class' in ref:
                    cls = ref['class']
                    method = ref.get('method')
                    if cls not in index[rel]['classes']:
                        ref_errors.append(dict(
                            operation=op, source=rel, cls=cls,
                            reason='class not found'))
                    elif method not in index[rel]['classes'][cls]:
                        ref_errors.append(dict(
                            operation=op, source=rel, cls=cls, method=method,
                            reason='method not found'))
                elif 'function' in ref:
                    fn = ref['function']
                    if fn not in index[rel]['functions']:
                        ref_errors.append(dict(
                            operation=op, source=rel, function=fn,
                            reason='function not found'))
                else:
                    ref_errors.append(dict(
                        operation=op, source=rel,
                        reason='reference has neither class nor function'))
        checks['mapping_references_exist'] = bool(not ref_errors)
        checks['no_defective_156a_functional_dependency'] = bool(
            not any(ref.get('source') == 'NEXUS-156A/synthesis156a.py'
                    for item in ops.values()
                    for ref in item.get('existing_interfaces') or []))
        checks['historical_156a_defect_recorded'] = bool(
            (mapping.get('defective_historical_dependency') or {}).get(
                'status') == 'NON_FUNCTIONAL_DEPENDENCY_PROHIBITED')

        audits = {}
        for label, root in (('NEXUS-170-AUDIT', AUDIT_170),
                            ('NEXUS-170-AUDIT-R1R2', AUDIT_R1R2)):
            summary_path = root / 'summary.json'
            inv_path = root / 'INTERFACE_INVENTORY.json'
            summary = _read(summary_path)
            audits[label] = dict(
                summary_path=str(summary_path),
                summary_sha256=_sha(summary_path),
                inventory_path=str(inv_path),
                inventory_sha256=_sha(inv_path),
                status=summary.get('status'),
                capability_result=summary.get('capability_result'),
                provenance_status=summary.get('provenance_status'),
                promotion=summary.get('promotion'),
                protocol_gates_all_true=summary.get(
                    'protocol_gates_all_true'))
        checks['authoritative_audits_verified'] = bool(all(
            item['status'] == 'AUDIT_COMPLETE'
            and item['provenance_status'] == 'VERIFIED'
            and item['promotion'] == 'NONE'
            and item['protocol_gates_all_true'] is True
            for item in audits.values()))

        request_schema = parsed.get(
            'schemas/request_envelope.schema.json') or {}
        response_schema = parsed.get(
            'schemas/response_envelope.schema.json') or {}
        payload_schema = parsed.get('schemas/payloads.schema.json') or {}
        req_props = (request_schema.get('properties') or {})
        resp_props = (response_schema.get('properties') or {})
        req_required = set(request_schema.get('required') or [])
        resp_required = set(response_schema.get('required') or [])
        checks['request_envelope_fields'] = bool({
            'schema_version', 'event_id', 'operation',
            'architecture_baseline', 'experiment_id', 'learner_id',
            'run_id', 'seed', 'resource_budget', 'payload'}.issubset(
                req_required))
        checks['response_envelope_fields'] = bool({
            'schema_version', 'request_event_id', 'operation',
            'architecture_baseline', 'experiment_id', 'learner_id',
            'run_id', 'protocol_status', 'cognitive_outcome',
            'state_hashes', 'consumed_evidence_refs',
            'resource_consumption'}.issubset(resp_required))
        checks['protocol_and_cognitive_statuses_separate'] = bool(
            'protocol_status' in resp_props
            and 'cognitive_outcome' in resp_props
            and 'status' in (
                (resp_props.get('cognitive_outcome') or {}).get(
                    'properties') or {}))
        checks['payload_defs_present'] = bool({
            'resetPayload', 'teachPayload', 'observePayload',
            'feedbackPayload', 'queryPayload', 'savePayload',
            'reloadPayload', 'inspectPayload'}.issubset(
                set((payload_schema.get('$defs') or {}).keys())))

        all_checks = all(checks.values())
        result.update(
            status='DESIGN_VALIDATION_COMPLETE' if all_checks
            else 'DESIGN_VALIDATION_PARTIAL',
            provenance_status='VERIFIED' if all_checks else 'UNKNOWN',
            checks=checks,
            missing_files=missing,
            json_parse_errors=parse_errors,
            mapping_reference_count=ref_count,
            mapping_reference_errors=ref_errors,
            audits=audits,
            note=('Read-only design validation only: checks documents, JSON '
                  'parseability, audit provenance and mapping reference '
                  'existence; does NOT claim schema conformance against any '
                  'implementation or integrated functionality; no training/'
                  'inference/implementation.'),
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            checks=checks, folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_checks else 2
    except Exception:
        import traceback
        result.update(status='FAIL', provenance_status='UNKNOWN',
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
