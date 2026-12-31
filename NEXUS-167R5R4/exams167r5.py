"""NEXUS-167R5R4 exams wrapper: fixes L1 prediction nesting + L2 gold positions.

Reexports NEXUS-167R5/exams167r5.py read-only. Overrides:
- evaluate(): normalizes flat L1 predictions (l1-identity/l1-discrim/l1-unknown)
  into the nested blocks expected by the delivered evaluator;
- build_suite(): recomputes L2 positions_of expected positions from the public
  sequence/query so a query letter that happens to occur later is not wrongly
  expected as an empty list.
No exam/runtime logic otherwise changed.
"""

import importlib.util
from pathlib import Path

_legacy_path = (
    Path(__file__).resolve().parent.parent / 'NEXUS-167R5' / 'exams167r5.py')
_spec = importlib.util.spec_from_file_location(
    '_nexus167r5_legacy_exams_r4', _legacy_path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)


def _normalize_l1_predictions(predictions):
    normalized = dict(predictions)
    if not isinstance(normalized.get('L1_identity'), dict):
        normalized['L1_identity'] = {
            key: value for key, value in predictions.items()
            if key.startswith('l1-identity')}
    if not isinstance(normalized.get('L1_discrimination'), dict):
        normalized['L1_discrimination'] = {
            key: value for key, value in predictions.items()
            if key.startswith('l1-discrim')}
    if not isinstance(normalized.get('L1_unknown'), dict):
        normalized['L1_unknown'] = {
            key: value for key, value in predictions.items()
            if key.startswith('l1-unknown')}
    return normalized


def evaluate(predictions, gold):
    return _legacy.evaluate(_normalize_l1_predictions(predictions), gold)


def build_suite(train_words, heldout_words, seed=167500):
    suite = _legacy.build_suite(train_words, heldout_words, seed=seed)
    for item in suite['public'].get('L2_binding', []):
        if item.get('type') != 'positions_of':
            continue
        concepts = [oracle_concept(form) for form in item['sequence']]
        query = oracle_concept(item['query_form'])
        if any(value is None for value in concepts) or query is None:
            expected = dict(status='no_commitment')
        else:
            expected = dict(
                status='ok',
                positions=[index + 1 for index, value in enumerate(concepts)
                           if value == query])
        suite['gold']['L2'][item['id']] = expected
    return suite
