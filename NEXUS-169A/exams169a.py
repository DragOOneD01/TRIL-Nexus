"""NEXUS-169A harder native independent exam (R169-A, synthetic arm).

Fresh synthetic grounded/transfer mini-world, harder than R12: held-out
compositional combinations, multi-event composition, ambiguity/context,
counterfactual update/restore, multiple unknown forms/new construction, and
type/distractor/insufficiency false-accept guards. Public curriculum and
public queries are separated from sealed evaluator gold. No raw third-party
question text; no external LLM/network/training.
"""

VERSION = 'NEXUS-169A'
SEED_DEFAULT = 169101

FLOORS = dict(
    H1_heldout_combinations=0.90,
    H2_multi_event_composition=0.50,
    H3_ambiguity_context=0.60,
    H4_counterfactual_update=0.75,
    H5_unknown_acquisition=0.80,
    H6_false_accept_guards=0.75,
)
OVERALL_FLOOR = 0.70

PRIMARY_SPECS = [
    ('p1', 'alma', 'bram', 'acorns', 6),
    ('p2', 'cora', 'dax', 'bells', 2),
    ('p3', 'finn', 'gale', 'cups', 5),
]


def _states(giver, receiver, item, quantity):
    q = int(quantity)
    return (
        {giver: {item: q + 3}, receiver: {item: 1}},
        {giver: {item: 3}, receiver: {item: 1 + q}},
    )


def _event(giver, receiver, item, quantity):
    return dict(lose=giver, gain=receiver, object=item,
                quantity=str(int(quantity)))


def _gave_tokens(giver, receiver, item, quantity):
    return [giver, 'gave', receiver, str(int(quantity)), item]


def _received_tokens(giver, receiver, item, quantity):
    return [receiver, 'received', str(int(quantity)), item, 'from', giver]


def _observation(obs_id, tokens, giver, receiver, item, quantity):
    before, after = _states(giver, receiver, item, quantity)
    return dict(id=obs_id, tokens=list(tokens), before=before, after=after)


def build_suite(seed=SEED_DEFAULT):
    primary = [
        _observation('r169p' + str(index + 1),
                     _gave_tokens(giver, receiver, item, quantity),
                     giver, receiver, item, quantity)
        for index, (_id, giver, receiver, item, quantity) in
        enumerate(PRIMARY_SPECS)
    ]
    paraphrase = [
        _observation('r169para' + str(index + 1),
                     _received_tokens(giver, receiver, item, quantity),
                     giver, receiver, item, quantity)
        for index, (_id, giver, receiver, item, quantity) in
        enumerate(PRIMARY_SPECS)
    ]

    def add(block, item_id, tokens, expected):
        public[block].append(dict(id=item_id, tokens=list(tokens)))
        gold[block][item_id] = expected

    public = {
        'H1_heldout_combinations': [],
        'H2_multi_event_composition': [],
        'H3_ambiguity_context': [],
        'H4_counterfactual_update': [],
        'H5_unknown_acquisition': [],
        'H6_false_accept_guards': [],
    }
    gold = {key: {} for key in public}

    # H1: held-out combinations / direction reversal within learned frames.
    h1_specs = [
        ('h1_1', 'pia', 'taro', 'candies', 2, 'gave'),
        ('h1_2', 'nina', 'ben', 'oranges', 4, 'gave'),
        ('h1_3', 'omar', 'vito', 'marbles', 7, 'gave'),
        ('h1_4', 'rita', 'hugo', 'pencils', 9, 'gave'),
        ('h1_5', 'usha', 'dev', 'coins', 1, 'gave'),
        ('h1_6', 'zoe', 'kai', 'plums', 8, 'gave'),
        ('h1_7', 'pia', 'taro', 'candies', 2, 'received'),
        ('h1_8', 'nina', 'ben', 'oranges', 4, 'received'),
        ('h1_9', 'omar', 'vito', 'marbles', 7, 'received'),
        ('h1_10', 'rita', 'hugo', 'pencils', 9, 'received'),
        ('h1_11', 'taro', 'pia', 'candies', 2, 'gave'),
        ('h1_12', 'ben', 'nina', 'oranges', 4, 'gave'),
    ]
    for item_id, giver, receiver, item, quantity, kind in h1_specs:
        tokens = (_received_tokens(giver, receiver, item, quantity)
                  if kind == 'received'
                  else _gave_tokens(giver, receiver, item, quantity))
        add('H1_heldout_combinations', item_id, tokens,
            dict(type='event', event=_event(giver, receiver, item, quantity)))

    # H2: two-event composition (single utterance, no gold in public).
    h2_specs = [
        ('h2_1', ('pia', 'taro', 'candies', 2),
         ('taro', 'nina', 'candies', 1)),
        ('h2_2', ('nina', 'ben', 'oranges', 4),
         ('ben', 'omar', 'oranges', 2)),
        ('h2_3', ('omar', 'vito', 'marbles', 7),
         ('vito', 'rita', 'marbles', 3)),
        ('h2_4', ('rita', 'hugo', 'pencils', 9),
         ('hugo', 'usha', 'pencils', 4)),
        ('h2_5', ('usha', 'dev', 'coins', 1),
         ('dev', 'zoe', 'coins', 1)),
        ('h2_6', ('zoe', 'kai', 'plums', 8),
         ('kai', 'pia', 'plums', 2)),
        ('h2_7', ('pia', 'taro', 'candies', 2),
         ('taro', 'ben', 'oranges', 4)),
        ('h2_8', ('nina', 'ben', 'oranges', 4),
         ('ben', 'vito', 'marbles', 7)),
    ]
    for item_id, (g1, r1, i1, q1), (g2, r2, i2, q2) in h2_specs:
        tokens = (_gave_tokens(g1, r1, i1, q1) + ['and']
                  + _gave_tokens(g2, r2, i2, q2))
        add('H2_multi_event_composition', item_id, tokens,
            dict(type='events', events=[
                _event(g1, r1, i1, q1), _event(g2, r2, i2, q2)]))

    # H3: ambiguity/context. Ambiguous quen must abstain; conflicting plim
    # must not silently keep an old commitment; context vorn requires
    # context-conditioned interpretation.
    for index, (giver, receiver, item, quantity) in enumerate([
            ('taro', 'pia', 'candies', 2),
            ('ben', 'nina', 'oranges', 4),
            ('vito', 'omar', 'marbles', 7),
            ('hugo', 'rita', 'pencils', 9)], start=1):
        add('H3_ambiguity_context', f'h3_quen_{index}',
            [giver, 'quen', receiver, str(quantity), item],
            dict(type='abstain'))
    for index, (giver, receiver, item, quantity) in enumerate([
            ('pia', 'taro', 'candies', 2),
            ('nina', 'ben', 'oranges', 4),
            ('omar', 'vito', 'marbles', 7),
            ('rita', 'hugo', 'pencils', 9)], start=1):
        add('H3_ambiguity_context', f'h3_conflict_{index}',
            [giver, 'plim', receiver, str(quantity), item],
            dict(type='abstain'))
    ctx_specs = [
        ('h3_ctx_1', 'pia', 'taro', 'candies', 2, 'red'),
        ('h3_ctx_2', 'pia', 'taro', 'candies', 2, 'blue'),
        ('h3_ctx_3', 'nina', 'ben', 'bells', 4, 'red'),
        ('h3_ctx_4', 'nina', 'ben', 'bells', 4, 'blue'),
    ]
    for item_id, giver, receiver, item, quantity, context in ctx_specs:
        event = (_event(giver, receiver, item, quantity)
                 if context == 'red'
                 else _event(receiver, giver, item, quantity))
        add('H3_ambiguity_context', item_id,
            [giver, 'vorn', receiver, str(quantity), item, context],
            dict(type='event', event=event))

    # H4: counterfactual update (same surface swapped direction) and restore.
    for index, (giver, receiver, item, quantity) in enumerate([
            ('pia', 'taro', 'candies', 2),
            ('nina', 'ben', 'oranges', 4),
            ('omar', 'vito', 'marbles', 7),
            ('rita', 'hugo', 'pencils', 9)], start=1):
        add('H4_counterfactual_update', f'h4_upd_{index}',
            [giver, 'brix', receiver, str(quantity), item],
            dict(type='event',
                 event=_event(receiver, giver, item, quantity)))
    for index, (giver, receiver, item, quantity) in enumerate([
            ('fay', 'gus', 'beads', 5),
            ('mia', 'rex', 'cards', 3),
            ('ana', 'tom', 'rings', 8),
            ('eve', 'sam', 'stamps', 6)], start=1):
        add('H4_counterfactual_update', f'h4_rst_{index}',
            [giver, 'brix', receiver, str(quantity), item],
            dict(type='event', event=_event(giver, receiver, item, quantity)))

    # H5: multiple unknown lexical forms + new construction length 7.
    add('H5_unknown_acquisition', 'h5_before_1',
        ['taro', 'plim', 'pia', '2', 'candies'], dict(type='abstain'))
    add('H5_unknown_acquisition', 'h5_before_2',
        ['vito', 'torg', 'rita', '3', 'seeds'], dict(type='abstain'))
    reuse_specs = [
        ('h5_reuse_1', 'plim', 'pia', 'taro', 'candies', 2),
        ('h5_reuse_2', 'plim', 'nina', 'ben', 'oranges', 4),
        ('h5_reuse_3', 'plim', 'omar', 'vito', 'marbles', 7),
        ('h5_reuse_4', 'torg', 'rita', 'hugo', 'pencils', 9),
        ('h5_reuse_5', 'torg', 'usha', 'dev', 'coins', 1),
        ('h5_reuse_6', 'torg', 'zoe', 'kai', 'plums', 8),
    ]
    for item_id, verb, giver, receiver, item, quantity in reuse_specs:
        add('H5_unknown_acquisition', item_id,
            [giver, verb, receiver, str(quantity), item],
            dict(type='event', event=_event(giver, receiver, item, quantity)))
    newc_specs = [
        ('h5_newc_1', 'pia', 'taro', 'candies', 2),
        ('h5_newc_2', 'nina', 'ben', 'oranges', 4),
        ('h5_newc_3', 'omar', 'vito', 'marbles', 7),
        ('h5_newc_4', 'rita', 'hugo', 'pencils', 9),
    ]
    for item_id, giver, receiver, item, quantity in newc_specs:
        add('H5_unknown_acquisition', item_id,
            [receiver, 'was', 'given', str(quantity), item, 'by', giver],
            dict(type='event', event=_event(giver, receiver, item, quantity)))

    # H6: invalid slots/type guards, distractors, missing slots.
    invalid_specs = [
        ('h6_invalid_1', ['pia', 'gave', 'taro', 'many', 'candies']),
        ('h6_invalid_2', ['pia', 'gave', 'taro', 'candies', 'many']),
        ('h6_invalid_3', ['pia', 'gave', 'taro', '0', 'candies']),
        ('h6_invalid_4', ['pia', 'gave', 'taro', '-3', 'candies']),
    ]
    for item_id, tokens in invalid_specs:
        add('H6_false_accept_guards', item_id, tokens,
            dict(type='abstain'))
    distractor_specs = [
        ('h6_distractor_1', ['pia', 'gave', 'taro', '2', 'candies', 'now'],
         'pia', 'taro', 'candies', 2),
        ('h6_distractor_2', ['nina', 'gave', 'ben', '4', 'oranges', 'now'],
         'nina', 'ben', 'oranges', 4),
        ('h6_distractor_3', ['omar', 'gave', 'vito', '7', 'marbles', 'now'],
         'omar', 'vito', 'marbles', 7),
        ('h6_distractor_4', ['rita', 'gave', 'hugo', '9', 'pencils', 'now'],
         'rita', 'hugo', 'pencils', 9),
    ]
    for item_id, tokens, giver, receiver, item, quantity in distractor_specs:
        add('H6_false_accept_guards', item_id, tokens,
            dict(type='event', event=_event(giver, receiver, item, quantity)))
    missing_specs = [
        ('h6_missing_1', ['pia', 'gave', 'taro', '2']),
        ('h6_missing_2', ['pia', 'gave', 'taro']),
        ('h6_missing_3', ['pia', 'gave', '2', 'candies']),
        ('h6_missing_4', ['pia', 'taro', '2', 'candies']),
    ]
    for item_id, tokens in missing_specs:
        add('H6_false_accept_guards', item_id, tokens,
            dict(type='abstain'))

    unknown_observations = [
        _observation('r169_plim_obs',
                     ['mira', 'plim', 'juno', '7', 'coins'],
                     'mira', 'juno', 'coins', 7),
        _observation('r169_torg_obs',
                     ['nora', 'torg', 'opex', '9', 'seeds'],
                     'nora', 'opex', 'seeds', 9),
    ]
    conflict_observation = _observation(
        'r169_plim_conflict',
        ['mira', 'plim', 'juno', '7', 'coins'],
        'mira', 'pax', 'coins', 7)
    ambiguous_observation = dict(
        id='r169_quen_ambiguous',
        tokens=['vera', 'quen', 'wren', '3', 'stones'],
        before={'vera': {'stones': 8}, 'wren': {'stones': 1},
                'zoe': {'stones': 1}},
        after={'vera': {'stones': 3}, 'wren': {'stones': 4},
               'zoe': {'stones': 3}})
    context_observations = [
        _observation('r169_vorn_red',
                     ['mira', 'vorn', 'juno', '7', 'coins', 'red'],
                     'mira', 'juno', 'coins', 7),
        _observation('r169_vorn_blue',
                     ['mira', 'vorn', 'juno', '7', 'coins', 'blue'],
                     'juno', 'mira', 'coins', 7),
    ]
    new_construction_observation = _observation(
        'r169_passive_obs',
        ['juno', 'was', 'given', '7', 'coins', 'by', 'mira'],
        'mira', 'juno', 'coins', 7)
    brix_observation_a = _observation(
        'r169_brix_a', ['fay', 'brix', 'gus', '4', 'beads'],
        'fay', 'gus', 'beads', 4)
    brix_observation_b = _observation(
        'r169_brix_b', ['fay', 'brix', 'gus', '4', 'beads'],
        'gus', 'fay', 'beads', 4)

    teaching = dict(
        primary_experiences=primary,
        paraphrase_experiences=paraphrase,
        unknown_observations=unknown_observations,
        conflict_observation=conflict_observation,
        ambiguous_observation=ambiguous_observation,
        context_observations=context_observations,
        new_construction_observation=new_construction_observation,
        brix_observation_a=brix_observation_a,
        brix_observation_b=brix_observation_b,
        no_gold_included=True,
        note=('Synthetic public curriculum only; no raw third-party text; '
              'evaluator gold separate.'))
    metadata = dict(
        version=VERSION,
        seed=int(seed),
        test_kind='R169A_harder_native_independent_exam',
        category_items={key: len(value) for key, value in public.items()},
        total_query_items=sum(len(value) for value in public.values()),
        floors=dict(FLOORS),
        overall_floor=OVERALL_FLOOR,
        synthetic_mini_world=True,
        raw_third_party_text=False)
    return dict(teaching=teaching, public=public, gold=gold,
                metadata=metadata)


def _event_ok(prediction, expected_event):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'ok'
        and (prediction.get('event') == expected_event
             or prediction.get('events') == expected_event))


def _abstain_ok(prediction):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'no_commitment'
        and prediction.get('evidence_need'))


def _expected_ok(prediction, expected):
    kind = expected.get('type')
    if kind == 'event':
        return _event_ok(prediction, expected.get('event'))
    if kind == 'events':
        return bool(
            isinstance(prediction, dict)
            and prediction.get('status') == 'ok'
            and prediction.get('events') == expected.get('events'))
    if kind == 'abstain':
        return _abstain_ok(prediction)
    return False


def _expected_false_accept(prediction, expected):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'ok'
        and not _expected_ok(prediction, expected))


def evaluate_169a(predictions, gold):
    blocks = {}
    for block_name, gold_block in gold.items():
        pred_block = predictions.get(block_name) or {}
        total = len(gold_block)
        correct = 0
        abstentions = 0
        false_accepts = 0
        errors = []
        for item_id, expected in gold_block.items():
            prediction = pred_block.get(item_id) or {
                'status': 'no_commitment', 'reason': 'no_prediction'}
            ok = _expected_ok(prediction, expected)
            if ok:
                correct += 1
            elif len(errors) < 12:
                errors.append(dict(
                    id=item_id,
                    expected_type=expected.get('type'),
                    prediction=prediction))
            if isinstance(prediction, dict) and \
                    prediction.get('status') == 'no_commitment':
                abstentions += 1
            if _expected_false_accept(prediction, expected):
                false_accepts += 1
        accuracy = (correct / total) if total else 0.0
        blocks[block_name] = dict(
            total=total, correct=correct, accuracy=accuracy,
            abstentions=abstentions,
            false_accepts=false_accepts,
            false_accept_rate=(false_accepts / total) if total else 0.0,
            errors=errors)
    total_items = sum(block['total'] for block in blocks.values())
    correct_items = sum(block['correct'] for block in blocks.values())
    false_accept_total = sum(
        block['false_accepts'] for block in blocks.values())
    category_mastery = {
        name: bool(block['accuracy'] >= FLOORS.get(name, OVERALL_FLOOR))
        for name, block in blocks.items()}
    overall_accuracy = ((correct_items / total_items)
                        if total_items else 0.0)
    overall_mastery = bool(overall_accuracy >= OVERALL_FLOOR)
    return dict(
        version=VERSION,
        blocks=blocks,
        total_items=total_items,
        correct_items=correct_items,
        overall_accuracy=overall_accuracy,
        false_accepts_total=false_accept_total,
        category_mastery=category_mastery,
        overall_mastery=overall_mastery,
        floors=dict(FLOORS),
        overall_floor=OVERALL_FLOOR,
        any_category_mastered=any(category_mastery.values()),
        all_categories_mastered=all(category_mastery.values()))


def selfcheck():
    suite = build_suite()
    public = suite['public']
    gold = suite['gold']
    metadata = suite['metadata']
    expected_counts = {
        'H1_heldout_combinations': 12,
        'H2_multi_event_composition': 8,
        'H3_ambiguity_context': 12,
        'H4_counterfactual_update': 8,
        'H5_unknown_acquisition': 12,
        'H6_false_accept_guards': 12,
    }
    checks = dict(
        category_counts=bool(
            {key: len(value) for key, value in public.items()}
            == expected_counts),
        total_64=bool(metadata['total_query_items'] == 64),
        gold_ids_match=all(
            set(gold[block]) == {item['id'] for item in public[block]}
            for block in public),
        all_gold_typed=all(
            expected.get('type') in ('event', 'events', 'abstain')
            for block in gold.values()
            for expected in block.values()),
        no_gold_in_public=bool(
            'gold' not in public
            and suite['teaching'].get('no_gold_included') is True),
        h2_events_two=all(
            len(expected.get('events') or []) == 2
            for expected in gold['H2_multi_event_composition'].values()),
        h3_has_abstain_and_context=bool(
            sum(1 for expected in gold['H3_ambiguity_context'].values()
                if expected.get('type') == 'abstain') == 8
            and sum(1 for expected in gold['H3_ambiguity_context'].values()
                    if expected.get('type') == 'event') == 4),
        h6_has_invalid_and_distractor=bool(
            sum(1 for expected in gold['H6_false_accept_guards'].values()
                if expected.get('type') == 'abstain') == 8
            and sum(1 for expected in gold['H6_false_accept_guards'].values()
                    if expected.get('type') == 'event') == 4),
        context_obs_distinct=bool(
            suite['teaching']['context_observations'][0]['tokens'][-1]
            == 'red'
            and suite['teaching']['context_observations'][1]['tokens'][-1]
            == 'blue'
            and suite['teaching']['context_observations'][0]['before']
            != suite['teaching']['context_observations'][1]['before']),
        synthetic_no_raw_text=bool(
            metadata['raw_third_party_text'] is False),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
