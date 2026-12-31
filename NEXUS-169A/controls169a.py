"""NEXUS-169A mandatory controls/baselines for the harder native exam.

Explicit baselines are kept outside the runtime path:
- hand-coded schema baseline on H1 (schema contribution, not discovery);
- selection-only fixed-list baseline on H1;
- random/shuffled-state control (must not commit);
- language-only control (must abstain with evidence_need, invent no event);
- role ablations on primary discovery (remove a declared primitive);
- no-observation ablation (H5 acquisition without public observation).
All controls receive only public suite data; evaluator gold is applied only
after predictions are produced. No gold in runtime; promotion NONE.
"""

import exams169a
from hypothesis_runtime import (
    ROLES, DiscoveryRuntime, EVIDENCE_NEED, apply_hypothesis,
)


FIXED_SPECS_LENGTH5 = [
    dict(length=5, role_positions=dict(
        lose=0, gain=2, object=4, quantity=3)),
    dict(length=5, role_positions=dict(
        lose=0, gain=2, object=3, quantity=4)),
    dict(length=5, role_positions=dict(
        lose=2, gain=0, object=4, quantity=3)),
]
FIXED_SPECS_LENGTH6 = [
    dict(length=6, role_positions=dict(
        gain=0, quantity=2, object=3, lose=5)),
    dict(length=6, role_positions=dict(
        gain=0, quantity=3, object=2, lose=5)),
    dict(length=6, role_positions=dict(
        gain=5, quantity=2, object=3, lose=0)),
]


def _score_block(preds, gold):
    result = exams169a.evaluate_169a(
        {'block': preds}, {'block': gold})['blocks']['block']
    return dict(total=result['total'], correct=result['correct'],
                accuracy=result['accuracy'],
                false_accepts=result['false_accepts'])


def _predict_block(runtime, public_block):
    return {item['id']: runtime.predict_sentence(item['tokens'])
            for item in public_block}


class HandCodedSchemaBaseline:
    """Explicit hand-coded schema baseline; never used by runtime."""

    def __init__(self):
        self.schemas = {
            5: dict(
                length=5, roles=list(ROLES),
                role_positions=dict(lose=0, gain=2, object=4, quantity=3),
                open_positions=[1], open_tokens={'1': 'gave'}),
            6: dict(
                length=6, roles=list(ROLES),
                role_positions=dict(gain=0, quantity=2, object=3, lose=5),
                open_positions=[1, 4],
                open_tokens={'1': 'received', '4': 'from'}),
        }

    def predict_sentence(self, tokens):
        schema = self.schemas.get(len(tokens or []))
        if schema is None:
            return dict(status='no_commitment', reason='no_schema',
                        evidence_need=list(EVIDENCE_NEED))
        return apply_hypothesis(schema, tokens)


def run_hand_coded(suite):
    public = suite['public']
    gold = suite['gold']
    baseline = HandCodedSchemaBaseline()
    preds = _predict_block(
        baseline, public['H1_heldout_combinations'])
    metrics = _score_block(
        preds, gold['H1_heldout_combinations'])
    return dict(
        kind='hand_coded_schema_baseline',
        note='explicit fixed schema on H1 only; not discovery runtime',
        predictions=preds, results=metrics,
        passed=bool(metrics['accuracy'] >= 0.95))


def run_selection_only(suite):
    public = suite['public']
    gold = suite['gold']
    runtime = DiscoveryRuntime()
    reports = [
        runtime.discover_fixed(
            FIXED_SPECS_LENGTH5,
            suite['teaching']['primary_experiences'],
            selector=None, selector_name='compatibility_only_baseline',
            case_id='r169a_selection_only_L5'),
        runtime.discover_fixed(
            FIXED_SPECS_LENGTH6,
            suite['teaching']['paraphrase_experiences'],
            selector=None, selector_name='compatibility_only_baseline',
            case_id='r169a_selection_only_L6'),
    ]
    preds = _predict_block(runtime, public['H1_heldout_combinations'])
    metrics = _score_block(preds, gold['H1_heldout_combinations'])
    return dict(
        kind='selection_only_fixed_candidate_baseline',
        note=('fixed Python candidate maps; no generic generator; H1 only '
              'baseline, never runtime component'),
        reports=reports,
        fixed_candidate_count=(len(FIXED_SPECS_LENGTH5)
                               + len(FIXED_SPECS_LENGTH6)),
        committed_schema_count=len(runtime.schemas),
        predictions=preds, results=metrics,
        passed=bool(metrics['accuracy'] >= 0.95
                    and len(runtime.schemas) == 2))


def run_random_shuffled(suite):
    primary = list(suite['teaching']['primary_experiences'])
    states = [(item['before'], item['after']) for item in primary]
    rotated = states[1:] + states[:1]
    shuffled = [
        dict(id=item['id'] + '_shuffled_states',
             tokens=list(item['tokens']), before=before, after=after)
        for item, (before, after) in zip(primary, rotated)
    ]
    runtime = DiscoveryRuntime()
    report = runtime.discover(
        shuffled, selector=None, selector_name='compatibility_only_control',
        case_id='r169a_random_shuffled')
    public = suite['public']
    preds = _predict_block(runtime, public['H1_heldout_combinations'])
    committed = sum(1 for pred in preds.values()
                    if pred.get('status') == 'ok')
    return dict(
        kind='random_shuffled_state_control',
        report=report,
        committed_schema_count=len(runtime.schemas),
        committed_predictions=committed,
        total_predictions=len(preds),
        predictions=preds,
        passed=bool(len(runtime.schemas) == 0 and committed == 0))


def run_language_only(suite):
    token_only = [
        dict(id=item['id'], tokens=list(item['tokens']))
        for item in (suite['teaching']['primary_experiences']
                     + suite['teaching']['paraphrase_experiences'])
    ]
    runtime = DiscoveryRuntime()
    report = runtime.discover(
        token_only, selector=None,
        selector_name='compatibility_only_control',
        case_id='r169a_language_only')
    public = suite['public']
    preds = _predict_block(runtime, public['H1_heldout_combinations'])
    invented = sum(1 for pred in preds.values()
                   if pred.get('status') == 'ok')
    abstained_with_need = sum(
        1 for pred in preds.values()
        if pred.get('status') == 'no_commitment'
        and pred.get('evidence_need'))
    return dict(
        kind='language_only_control',
        report=report,
        committed_schema_count=len(runtime.schemas),
        invented_events=invented,
        total_predictions=len(preds),
        abstained_with_evidence_need=abstained_with_need,
        predictions=preds,
        passed=bool(len(runtime.schemas) == 0 and invented == 0
                    and abstained_with_need == len(preds)))


def run_role_ablations(suite):
    public = suite['public']
    gold = suite['gold']
    out = {}
    for role in ROLES:
        active_roles = tuple(name for name in ROLES if name != role)
        runtime = DiscoveryRuntime(roles=active_roles)
        report = runtime.discover(
            suite['teaching']['primary_experiences'],
            selector=None, selector_name='compatibility_only_ablation',
            case_id='r169a_role_ablation_' + role)
        preds = _predict_block(runtime, public['H1_heldout_combinations'])
        metrics = _score_block(preds, gold['H1_heldout_combinations'])
        out[role] = dict(
            ablated_role=role,
            active_roles=list(active_roles),
            report=report,
            committed_schema_count=len(runtime.schemas),
            results=metrics,
            predictions=preds)
    return dict(
        kind='causal_role_ablations',
        note=('removing a declared role primitive leaves varying role '
              'evidence unexplained; primary generator proposes no schema; '
              'H1 degrades'),
        roles=out,
        all_degraded=bool(all(
            item['results']['accuracy'] <= 0.25
            for item in out.values())),
        passed=bool(all(
            item['results']['accuracy'] <= 0.25
            and item['committed_schema_count'] == 0
            for item in out.values())))


def run_no_observation_ablation(suite):
    runtime = DiscoveryRuntime()
    runtime.discover(
        suite['teaching']['primary_experiences'], selector=None,
        selector_name='compatibility_only_ablation',
        case_id='r169a_no_obs_primary')
    runtime.discover(
        suite['teaching']['paraphrase_experiences'], selector=None,
        selector_name='compatibility_only_ablation',
        case_id='r169a_no_obs_paraphrase')
    preds = _predict_block(
        runtime, suite['public']['H5_unknown_acquisition'])
    metrics = _score_block(
        preds, suite['gold']['H5_unknown_acquisition'])
    committed = sum(1 for pred in preds.values()
                    if pred.get('status') == 'ok')
    return dict(
        kind='causal_no_observation_ablation',
        note=('H5 without unknown-word observations; reuse must fail while '
              'unknown-before abstention remains safe'),
        committed_schema_count=len(runtime.schemas),
        committed_predictions=committed,
        results=metrics,
        predictions=preds,
        passed=bool(metrics['accuracy'] <= 0.30
                    and committed == 0))


def selfcheck():
    checks = dict(
        fixed_candidates_present=bool(
            len(FIXED_SPECS_LENGTH5) == 3
            and len(FIXED_SPECS_LENGTH6) == 3),
        roles_cover=bool(set(ROLES) == {'lose', 'gain', 'object',
                                        'quantity'}),
        hand_coded_positions_valid=bool(
            HandCodedSchemaBaseline().schemas[5]['role_positions'][
                'quantity'] == 3),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
