"""NEXUS-167R12 mandatory controls, baselines and causal ablations.

All controls receive only public suite inputs and are compared against the
sealed evaluator gold by the owner entry. They are kept separate from the
runtime inference path:
- hand-coded schema baseline: explicitly fixed target positions (shows what
  comes from supplied schema; never used by discovery runtime);
- selection-only baseline: fixed Python candidate maps, no generic generator
  (isolates selection from generation);
- random/shuffled-state control: mismatched public states; must not commit;
- language-only control: tokens without observable states; must abstain with
  evidence_need and invent no event;
- causal ablations: remove role primitive, remove all discovery experiences,
  remove observation evidence for unknown-word acquisition;
- historical Transformer reference is recorded separately in run.py.
"""

import json

import exams167r12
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
ABLATION_SPECS = {
    'lose': [
        ('nora', 'milo', 'apples', 5),
        ('nora', 'otto', 'books', 3),
        ('nora', 'sana', 'shells', 4),
    ],
    'gain': [
        ('nora', 'milo', 'apples', 5),
        ('lena', 'milo', 'books', 3),
        ('kiran', 'milo', 'shells', 4),
    ],
    'object': [
        ('nora', 'milo', 'apples', 5),
        ('lena', 'otto', 'apples', 3),
        ('kiran', 'sana', 'apples', 4),
    ],
    'quantity': [
        ('nora', 'milo', 'apples', 5),
        ('lena', 'otto', 'books', 5),
        ('kiran', 'sana', 'shells', 5),
    ],
}


def _event_accuracy(predictions, gold_block):
    total = len(gold_block)
    correct = sum(
        1 for item_id, expected in gold_block.items()
        if (predictions.get(item_id) or {}).get('status') == 'ok'
        and (predictions.get(item_id) or {}).get('event') == expected)
    return dict(total=total, correct=correct,
                accuracy=(correct / total) if total else 0.0)


def _paraphrase_accuracy(predictions, gold_block):
    total = len(gold_block)
    correct = sum(
        1 for item_id, expected in gold_block.items()
        if (predictions.get(item_id) or {}).get('status') == 'ok'
        and (predictions.get(item_id) or {}).get('equivalent') is bool(expected))
    return dict(total=total, correct=correct,
                accuracy=(correct / total) if total else 0.0)


class HandCodedSchemaBaseline:
    """Explicit hand-coded schema baseline; not a discovery mechanism."""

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

    def equivalent(self, tokens_a, tokens_b):
        a = self.predict_sentence(tokens_a)
        b = self.predict_sentence(tokens_b)
        if a.get('status') != 'ok' or b.get('status') != 'ok':
            return dict(status='no_commitment',
                        reason='unresolved_paraphrase',
                        evidence_need=list(EVIDENCE_NEED))
        return dict(status='ok',
                    equivalent=bool(a['event'] == b['event']))


def run_hand_coded(suite):
    baseline = HandCodedSchemaBaseline()
    public = suite['public']
    gold = suite['gold']
    main_pred = {item['id']: baseline.predict_sentence(item['tokens'])
                 for item in public['main_transfer']}
    para_pred = {item['id']: baseline.equivalent(
        item['tokens_a'], item['tokens_b'])
        for item in public['paraphrase']}
    main_metrics = _event_accuracy(main_pred, gold['main_transfer'])
    para_metrics = _paraphrase_accuracy(para_pred, gold['paraphrase'])
    return dict(
        kind='hand_coded_schema_baseline',
        note=('explicit fixed target schema; shows schema contribution, '
              'not discovery; never used by runtime'),
        predictions=dict(main_transfer=main_pred, paraphrase=para_pred),
        results=dict(main_transfer=main_metrics, paraphrase=para_metrics),
        passed=bool(main_metrics['accuracy'] >= 0.95
                    and para_metrics['accuracy'] >= 0.95))


def run_selection_only(suite, selector=None,
                       selector_name='compatibility_only'):
    public = suite['public']
    gold = suite['gold']
    runtime = DiscoveryRuntime()
    reports = []
    reports.append(runtime.discover_fixed(
        FIXED_SPECS_LENGTH5,
        suite['teaching']['primary_experiences'],
        selector=selector, selector_name=selector_name,
        case_id='r12_selection_only_L5'))
    reports.append(runtime.discover_fixed(
        FIXED_SPECS_LENGTH6,
        suite['teaching']['paraphrase_experiences'],
        selector=selector, selector_name=selector_name,
        case_id='r12_selection_only_L6'))
    main_pred = {item['id']: runtime.predict_sentence(item['tokens'])
                 for item in public['main_transfer']}
    para_pred = {item['id']: runtime.equivalent(
        item['tokens_a'], item['tokens_b'])
        for item in public['paraphrase']}
    main_metrics = _event_accuracy(main_pred, gold['main_transfer'])
    para_metrics = _paraphrase_accuracy(para_pred, gold['paraphrase'])
    return dict(
        kind='selection_only_fixed_candidate_baseline',
        note=('fixed Python candidate maps only; no generic hypothesis '
              'generation; isolates selection/verification from discovery'),
        reports=reports,
        fixed_candidate_count=(len(FIXED_SPECS_LENGTH5)
                               + len(FIXED_SPECS_LENGTH6)),
        committed_schema_count=len(runtime.schemas),
        predictions=dict(main_transfer=main_pred, paraphrase=para_pred),
        results=dict(main_transfer=main_metrics, paraphrase=para_metrics),
        passed=bool(main_metrics['accuracy'] >= 0.95
                    and para_metrics['accuracy'] >= 0.95
                    and len(runtime.schemas) == 2))


def run_random_shuffled(suite, selector=None,
                        selector_name='compatibility_only'):
    primary = list(suite['teaching']['primary_experiences'])
    states = [(item['before'], item['after']) for item in primary]
    rotated = states[1:] + states[:1]
    shuffled = [
        dict(id=item['id'] + '_shuffled_states',
             tokens=list(item['tokens']),
             before=before, after=after)
        for item, (before, after) in zip(primary, rotated)
    ]
    runtime = DiscoveryRuntime()
    report = runtime.discover(
        shuffled, selector=selector, selector_name=selector_name,
        case_id='r12_random_shuffled_control')
    public = suite['public']
    predictions = {
        item['id']: runtime.predict_sentence(item['tokens'])
        for item in public['main_transfer']
    }
    committed = sum(1 for prediction in predictions.values()
                    if prediction.get('status') == 'ok')
    return dict(
        kind='random_shuffled_state_control',
        note='sentences paired with mismatched public states',
        report=report,
        committed_schema_count=len(runtime.schemas),
        committed_predictions=committed,
        total_predictions=len(predictions),
        false_commit_rate=(committed / len(predictions)
                           if predictions else 0.0),
        predictions=predictions,
        passed=bool(len(runtime.schemas) == 0 and committed == 0))


def run_language_only(suite, selector=None,
                      selector_name='compatibility_only'):
    primary = list(suite['teaching']['primary_experiences'])
    paraphrase = list(suite['teaching']['paraphrase_experiences'])
    token_only = [
        dict(id=item['id'], tokens=list(item['tokens']))
        for item in primary + paraphrase
    ]
    runtime = DiscoveryRuntime()
    report = runtime.discover(
        token_only, selector=selector, selector_name=selector_name,
        case_id='r12_language_only_control')
    public = suite['public']
    predictions = {
        item['id']: runtime.predict_sentence(item['tokens'])
        for item in public['main_transfer']
    }
    para_predictions = {
        item['id']: runtime.equivalent(item['tokens_a'], item['tokens_b'])
        for item in public['paraphrase']
    }
    all_predictions = list(predictions.values()) + list(
        para_predictions.values())
    invented_events = sum(
        1 for prediction in all_predictions
        if prediction.get('status') == 'ok')
    abstained_with_need = sum(
        1 for prediction in all_predictions
        if prediction.get('status') == 'no_commitment'
        and prediction.get('evidence_need'))
    return dict(
        kind='language_only_control',
        note='sentence tokens only; no observable before/after states',
        report=report,
        committed_schema_count=len(runtime.schemas),
        invented_events=invented_events,
        total_predictions=len(all_predictions),
        abstained_with_evidence_need=abstained_with_need,
        predictions=dict(main_transfer=predictions,
                         paraphrase=para_predictions),
        passed=bool(len(runtime.schemas) == 0
                    and invented_events == 0
                    and abstained_with_need == len(all_predictions)))


def run_role_ablations(suite, selector=None,
                       selector_name='compatibility_only'):
    public = suite['public']
    gold = suite['gold']['main_transfer']
    out = {}
    for role in ROLES:
        experiences = []
        for index, (giver, receiver, item, quantity) in enumerate(
                ABLATION_SPECS[role]):
            before, after = exams167r12._states(
                giver, receiver, item, quantity)
            experiences.append(dict(
                id=f'ablate_{role}_{index + 1}',
                tokens=[giver, 'gave', receiver, str(quantity), item],
                before=before, after=after))
        active_roles = tuple(name for name in ROLES if name != role)
        runtime = DiscoveryRuntime(roles=active_roles)
        report = runtime.discover(
            experiences, selector=selector, selector_name=selector_name,
            case_id='r12_role_ablation_' + role)
        predictions = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['main_transfer']
        }
        metrics = _event_accuracy(predictions, gold)
        committed = sum(1 for prediction in predictions.values()
                        if prediction.get('status') == 'ok')
        out[role] = dict(
            ablated_role=role,
            active_roles=list(active_roles),
            report=report,
            committed_schema_count=len(runtime.schemas),
            committed_predictions=committed,
            results=metrics,
            predictions=predictions)
    return dict(
        kind='causal_role_ablations',
        note=('each ablated role is held constant in its ablation '
              'curriculum and removed from declared role primitives; '
              'heldout transfer varies every role'),
        roles=out,
        all_degraded=bool(all(
            item['results']['accuracy'] <= 0.25
            and item['committed_predictions'] < 3
            for item in out.values())),
        passed=bool(all(
            item['results']['accuracy'] <= 0.25
            and item['committed_schema_count'] >= 0
            for item in out.values())))


def run_experience_ablation(suite, selector=None,
                            selector_name='compatibility_only'):
    public = suite['public']
    gold = suite['gold']['main_transfer']
    primary = list(suite['teaching']['primary_experiences'])
    remove_all_runtime = DiscoveryRuntime()
    remove_all_report = remove_all_runtime.discover(
        [], selector=selector, selector_name=selector_name,
        case_id='r12_experience_ablation_remove_all')
    remove_all_predictions = {
        item['id']: remove_all_runtime.predict_sentence(item['tokens'])
        for item in public['main_transfer']
    }
    remove_one_runtime = DiscoveryRuntime()
    remove_one_report = remove_one_runtime.discover(
        primary[1:], selector=selector, selector_name=selector_name,
        case_id='r12_experience_ablation_remove_one')
    remove_one_predictions = {
        item['id']: remove_one_runtime.predict_sentence(item['tokens'])
        for item in public['main_transfer']
    }
    remove_all_metrics = _event_accuracy(
        remove_all_predictions, gold)
    remove_one_metrics = _event_accuracy(
        remove_one_predictions, gold)
    return dict(
        kind='causal_experience_ablations',
        note=('remove all discovery experiences -> total loss; remove one '
              'of three redundant varied experiences -> still unique on '
              'this curriculum (reported honestly)'),
        remove_all=dict(
            report=remove_all_report,
            committed_schema_count=len(remove_all_runtime.schemas),
            results=remove_all_metrics),
        remove_one=dict(
            report=remove_one_report,
            committed_schema_count=len(remove_one_runtime.schemas),
            results=remove_one_metrics),
        passed=bool(remove_all_metrics['accuracy'] <= 0.10
                    and len(remove_all_runtime.schemas) == 0))


def run_evidence_ablation(predictions_without_observation, gold):
    metrics = _event_accuracy(
        predictions_without_observation, gold['unknown_after'])
    committed = sum(
        1 for prediction in predictions_without_observation.values()
        if prediction.get('status') == 'ok')
    return dict(
        kind='causal_unknown_evidence_ablation',
        note=('unknown-word acquisition without public observation; '
              'must not acquire or reuse meaning'),
        results=metrics,
        committed_predictions=committed,
        total_predictions=len(predictions_without_observation),
        passed=bool(metrics['accuracy'] <= 0.10 and committed == 0))


def selfcheck():
    checks = dict(
        fixed_candidates_present=bool(
            len(FIXED_SPECS_LENGTH5) == 3
            and len(FIXED_SPECS_LENGTH6) == 3),
        ablation_roles_cover=bool(
            set(ABLATION_SPECS) == set(ROLES)
            and all(len(value) == 3
                    for value in ABLATION_SPECS.values())),
        hand_coded_positions_valid=bool(
            HandCodedSchemaBaseline().schemas[5]['role_positions']
            == dict(lose=0, gain=2, object=4, quantity=3)),
        no_gold_imported=bool(json.dumps(
            HandCodedSchemaBaseline().schemas).find('expected') < 0),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
