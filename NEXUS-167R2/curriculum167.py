"""NEXUS-167R2 curriculum wrapper: fixes the curriculum selfcheck fixture.

All curriculum logic is imported read-only from NEXUS-167/curriculum167.py.
Only selfcheck() is replaced: the delivered fixture passed an all-ones
probability vector against a partial multi-label gold vector, so its own
metrics_exact check was false and blocked every run at startup.
"""

import importlib.util
from pathlib import Path

_legacy_path = (
    Path(__file__).resolve().parent.parent / 'NEXUS-167' / 'curriculum167.py')
_spec = importlib.util.spec_from_file_location(
    '_nexus167_legacy_curriculum', _legacy_path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)


def selfcheck():
    row = dict(
        evidence_tokens=['ROLES', 'USED', 'USED', 'SEP', 'REL', 'add',
                         'q0', 'q1', 'v0', 'GOAL', 'v0', 'ANSWER'],
        root_op='add', quantities_values=[5, 3])
    labels = concept_set(row)
    vector = concept_vector(row)
    metrics = concept_metrics([vector], [vector])
    checks = dict(
        parse_roundtrip=bool(len(parse_evidence_tokens(
            row['evidence_tokens'])['relations']) == 1),
        concept_labels=bool(
            {'op_add', 'root_add', 'role_all_used', 'qty_2',
             'rel_1', 'goal_computed'} <= labels),
        vector_length=bool(len(vector) == len(CONCEPT_LABELS)),
        metrics_exact=bool(
            metrics['exact_set'] == 1
            and metrics['micro_f1'] == 1.0
            and metrics['macro_f1'] == 1.0),
        simple_threshold=bool(choose_simple_threshold([row]) == 1),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
