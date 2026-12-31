"""NEXUS-167R12 fresh bounded-discovery exams and grader.

Transparent public curriculum over a synthetic grounded transfer/inventory
mini-world: three primary transfer experiences (X gave Y N objects with public
before/after inventories), three paraphrase experiences (Y received N objects
from X with public before/after inventories), one unknown-verb observation,
conflict/retraction/restore observations, and insufficient-observation probes.
No raw third-party question text; evaluator gold stays in the evaluator and
is never placed in the public files or runtime journal.

Fresh queries: main transfer, paraphrase equivalence, unknown-before
abstention, unknown-word reuse after observation, conflict fail-closed,
retraction/restore, insufficient-observation abstention. The runtime receives
only public tokens/states; gold is graded separately.
"""

VERSION = 'NEXUS-167R12'
SEED_DEFAULT = 168120

FLOORS = dict(
    main_transfer=0.95,
    paraphrase=0.95,
    unknown_before=0.95,
    unknown_after=0.90,
    unknown_still=0.95,
    after_restore=0.90,
    insufficient=0.95,
)

PRIMARY_SPECS = [
    ('r12_primary_1', 'nora', 'milo', 'apples', 5),
    ('r12_primary_2', 'lena', 'otto', 'books', 3),
    ('r12_primary_3', 'kiran', 'sana', 'shells', 4),
]

MAIN_SPECS = [
    ('t1', 'pia', 'taro', 'candies', 2),
    ('t2', 'nina', 'ben', 'candies', 4),
    ('t3', 'omar', 'vito', 'oranges', 6),
    ('t4', 'rita', 'hugo', 'marbles', 7),
    ('t5', 'usha', 'dev', 'pencils', 9),
    ('t6', 'zoe', 'kai', 'coins', 1),
    ('t7', 'amy', 'noah', 'plums', 8),
    ('t8', 'ivy', 'leo', 'stamps', 10),
    ('t9', 'fay', 'gus', 'stones', 3),
    ('t10', 'mia', 'rex', 'beads', 5),
    ('t11', 'ana', 'tom', 'cards', 12),
    ('t12', 'eve', 'sam', 'rings', 4),
]

UNKNOWN_AFTER_SPECS = [
    ('ua1', 'nina', 'daxed', 'ben', 'candies', 4),
    ('ua2', 'omar', 'daxed', 'vito', 'oranges', 6),
    ('ua3', 'rita', 'daxed', 'hugo', 'marbles', 7),
    ('ua4', 'usha', 'daxed', 'dev', 'pencils', 9),
    ('ua5', 'zoe', 'daxed', 'kai', 'coins', 1),
    ('ua6', 'amy', 'daxed', 'noah', 'plums', 8),
    ('ua7', 'ivy', 'daxed', 'leo', 'stamps', 10),
    ('ua8', 'fay', 'daxed', 'gus', 'stones', 3),
]

UNKNOWN_BEFORE_SPECS = [
    ('ub1', 'nina', 'daxed', 'ben', 'candies', 4),
    ('ub2', 'omar', 'zibed', 'vito', 'oranges', 6),
    ('ub3', 'rita', 'voped', 'hugo', 'marbles', 7),
    ('ub4', 'usha', 'murn', 'dev', 'pencils', 9),
]

UNKNOWN_STILL_SPECS = [
    ('us1', 'omar', 'zibed', 'vito', 'oranges', 6),
    ('us2', 'rita', 'voped', 'hugo', 'marbles', 7),
    ('us3', 'usha', 'murn', 'dev', 'pencils', 9),
    ('us4', 'zoe', 'glim', 'kai', 'coins', 1),
]

AFTER_RESTORE_SPECS = [
    ('ar1', 'fay', 'daxed', 'gus', 'stones', 3),
    ('ar2', 'mia', 'daxed', 'rex', 'beads', 5),
    ('ar3', 'ana', 'daxed', 'tom', 'cards', 12),
    ('ar4', 'eve', 'daxed', 'sam', 'rings', 4),
]


def _states(giver, receiver, item, quantity):
    q = int(quantity)
    before = {
        giver: {item: q + 3},
        receiver: {item: 1},
    }
    after = {
        giver: {item: 3},
        receiver: {item: 1 + q},
    }
    return before, after


def _event(giver, receiver, item, quantity):
    return dict(lose=giver, gain=receiver, object=item,
                quantity=str(int(quantity)))


def _gave_tokens(giver, receiver, item, quantity):
    return [giver, 'gave', receiver, str(int(quantity)), item]


def _received_tokens(giver, receiver, item, quantity):
    return [receiver, 'received', str(int(quantity)), item, 'from', giver]


def _transfer_experience(exp_id, giver, receiver, item, quantity,
                         paraphrase=False):
    before, after = _states(giver, receiver, item, quantity)
    tokens = (_received_tokens(giver, receiver, item, quantity)
              if paraphrase
              else _gave_tokens(giver, receiver, item, quantity))
    return dict(id=exp_id, tokens=tokens, before=before, after=after)


def _unknown_item(item_id, giver, verb, receiver, item, quantity):
    tokens = [giver, verb, receiver, str(int(quantity)), item]
    return dict(id=item_id, tokens=tokens,
                expected_event=_event(giver, receiver, item, quantity))


def build_suite(seed=SEED_DEFAULT):
    """Build public teaching/queries and sealed evaluator gold separately."""
    primary = [
        _transfer_experience(exp_id, giver, receiver, item, quantity)
        for exp_id, giver, receiver, item, quantity in PRIMARY_SPECS
    ]
    paraphrase = [
        _transfer_experience(
            'r12_paraphrase_' + str(index + 1),
            giver, receiver, item, quantity, paraphrase=True)
        for index, (_exp_id, giver, receiver, item, quantity) in
        enumerate(PRIMARY_SPECS)
    ]
    unknown_before = []
    unknown_before_gold = {}
    for item_id, giver, verb, receiver, item, quantity in UNKNOWN_BEFORE_SPECS:
        unknown_before.append(dict(
            id=item_id,
            tokens=[giver, verb, receiver, str(int(quantity)), item]))
        unknown_before_gold[item_id] = True

    unknown_after = []
    unknown_after_gold = {}
    for item_id, giver, verb, receiver, item, quantity in UNKNOWN_AFTER_SPECS:
        unknown_after.append(dict(
            id=item_id,
            tokens=[giver, verb, receiver, str(int(quantity)), item]))
        unknown_after_gold[item_id] = _event(
            giver, receiver, item, quantity)

    unknown_still = []
    unknown_still_gold = {}
    for item_id, giver, verb, receiver, item, quantity in (
            UNKNOWN_STILL_SPECS):
        unknown_still.append(dict(
            id=item_id,
            tokens=[giver, verb, receiver, str(int(quantity)), item]))
        unknown_still_gold[item_id] = True

    after_restore = []
    after_restore_gold = {}
    for item_id, giver, verb, receiver, item, quantity in AFTER_RESTORE_SPECS:
        after_restore.append(dict(
            id=item_id,
            tokens=[giver, verb, receiver, str(int(quantity)), item]))
        after_restore_gold[item_id] = _event(
            giver, receiver, item, quantity)

    main_transfer = []
    main_gold = {}
    for item_id, giver, receiver, item, quantity in MAIN_SPECS:
        tokens = _gave_tokens(giver, receiver, item, quantity)
        main_transfer.append(dict(id=item_id, tokens=tokens))
        main_gold[item_id] = _event(giver, receiver, item, quantity)

    paraphrase_queries = []
    paraphrase_gold = {}
    for index in range(8):
        _id, giver, receiver, item, quantity = MAIN_SPECS[index]
        pair_id = 'pp' + str(index + 1)
        paraphrase_queries.append(dict(
            id=pair_id,
            tokens_a=_gave_tokens(giver, receiver, item, quantity),
            tokens_b=_received_tokens(giver, receiver, item, quantity)))
        paraphrase_gold[pair_id] = True
    for index in range(8):
        _aid, agiver, areceiver, aitem, aquantity = MAIN_SPECS[index]
        _bid, bgiver, breceiver, bitem, bquantity = MAIN_SPECS[
            (index + 8) % len(MAIN_SPECS)]
        pair_id = 'pn' + str(index + 1)
        paraphrase_queries.append(dict(
            id=pair_id,
            tokens_a=_gave_tokens(agiver, areceiver, aitem, aquantity),
            tokens_b=_received_tokens(
                bgiver, breceiver, bitem, bquantity)))
        paraphrase_gold[pair_id] = False

    unknown_observation = dict(
        id='r12_unknown_observation',
        tokens=['nina', 'daxed', 'ben', '4', 'candies'],
        **_pair_for_unknown('nina', 'ben', 'candies', 4))
    conflict_observation = dict(
        id='r12_conflict_observation',
        tokens=['nina', 'daxed', 'ben', '4', 'candies'],
        **_pair_for_unknown('nina', 'vito', 'candies', 4))
    insufficient_cases = [
        dict(id='ins1', tokens=['usha', 'murn', 'dev', '9', 'pencils'],
             before={}, after={}),
        dict(id='ins2', tokens=['zoe', 'glim', 'kai', '1', 'coins'],
             before={'a': {'coins': 5}, 'b': {'coins': 2}},
             after={'a': {'coins': 2}, 'b': {'coins': 1}}),
        dict(id='ins3', tokens=['omar', 'zibed', 'vito', '6', 'oranges'],
             before={'a': {'oranges': 5}},
             after={'a': {'oranges': 3}}),
        dict(id='ins4', tokens=['rita', 'voped', 'hugo', '7', 'marbles'],
             before={'a': {'marbles': 5}, 'b': {'beads': 2}},
             after={'a': {'marbles': 1}, 'b': {'beads': 4}}),
    ]
    insufficient_gold = {item['id']: True for item in insufficient_cases}
    daxed_event = _event('nina', 'ben', 'candies', 4)

    teaching = dict(
        primary_experiences=primary,
        paraphrase_experiences=paraphrase,
        unknown_observation=unknown_observation,
        conflict_observation=conflict_observation,
        insufficient_observations=insufficient_cases,
        no_gold_included=True,
        note=('Transparent synthetic public curriculum only; no raw '
              'third-party question text; evaluator gold separate.'))
    public = dict(
        main_transfer=main_transfer,
        paraphrase=paraphrase_queries,
        unknown_before=unknown_before,
        unknown_after=unknown_after,
        unknown_still=unknown_still,
        after_restore=after_restore,
        insufficient=insufficient_cases,
        protocol_inputs=dict(
            unknown_observation_tokens=list(
                unknown_observation['tokens']),
            conflict_observation_tokens=list(
                conflict_observation['tokens']),
            insufficient_ids=[item['id'] for item in insufficient_cases]))
    gold = dict(
        main_transfer=main_gold,
        paraphrase=paraphrase_gold,
        unknown_before=unknown_before_gold,
        unknown_after=unknown_after_gold,
        unknown_still=unknown_still_gold,
        after_restore=after_restore_gold,
        insufficient=insufficient_gold,
        protocol=dict(
            acquire_status='acquired',
            conflict_status='conflict',
            retract_status='retracted',
            restore_status='acquired',
            daxed_event=daxed_event))
    metadata = dict(
        version=VERSION,
        seed=int(seed),
        test_kind='controlled_bounded_discovery_r12',
        primary_experiences=len(primary),
        paraphrase_experiences=len(paraphrase),
        main_transfer_items=len(main_transfer),
        paraphrase_items=len(paraphrase_queries),
        unknown_before_items=len(unknown_before),
        unknown_after_items=len(unknown_after),
        unknown_still_items=len(unknown_still),
        after_restore_items=len(after_restore),
        insufficient_items=len(insufficient_cases),
        total_query_items=(
            len(main_transfer) + len(paraphrase_queries)
            + len(unknown_before) + len(unknown_after)
            + len(unknown_still) + len(after_restore)
            + len(insufficient_cases)),
        floors=dict(FLOORS),
        synthetic_mini_world=True,
        raw_third_party_text=False)
    return dict(teaching=teaching, public=public, gold=gold,
                metadata=metadata)


def _pair_for_unknown(giver, receiver, item, quantity):
    before, after = _states(giver, receiver, item, quantity)
    return dict(before=before, after=after)


def _event_ok(prediction, expected_event):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'ok'
        and prediction.get('event') == expected_event)


def _abstain_ok(prediction):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'no_commitment'
        and prediction.get('evidence_need'))


def _paraphrase_ok(prediction, expected):
    return bool(
        isinstance(prediction, dict)
        and prediction.get('status') == 'ok'
        and prediction.get('equivalent') is bool(expected))


def _grade_block(block_name, predictions, gold_block, predicate):
    correct = 0
    total = 0
    errors = []
    for item_id, expected in gold_block.items():
        total += 1
        prediction = (predictions or {}).get(item_id) or {}
        if predicate(prediction, expected):
            correct += 1
        elif len(errors) < 12:
            errors.append(dict(id=item_id, prediction=prediction))
    accuracy = (correct / total) if total else 0.0
    return dict(total=total, correct=correct, accuracy=accuracy,
                errors=errors)


def evaluate_r12(predictions, gold):
    """Grade public predictions/results against sealed evaluator gold."""
    blocks = dict(
        main_transfer=_grade_block(
            'main_transfer', predictions.get('main_transfer'),
            gold['main_transfer'], _event_ok),
        paraphrase=_grade_block(
            'paraphrase', predictions.get('paraphrase'),
            gold['paraphrase'], _paraphrase_ok),
        unknown_before=_grade_block(
            'unknown_before', predictions.get('unknown_before'),
            gold['unknown_before'], lambda pred, _expected: _abstain_ok(pred)),
        unknown_after=_grade_block(
            'unknown_after', predictions.get('unknown_after'),
            gold['unknown_after'], _event_ok),
        unknown_still=_grade_block(
            'unknown_still', predictions.get('unknown_still'),
            gold['unknown_still'], lambda pred, _expected: _abstain_ok(pred)),
        after_restore=_grade_block(
            'after_restore', predictions.get('after_restore'),
            gold['after_restore'], _event_ok),
        insufficient=_grade_block(
            'insufficient', predictions.get('insufficient'),
            gold['insufficient'], lambda pred, _expected: _abstain_ok(pred)),
    )
    protocol_pred = predictions.get('protocol') or {}
    expected_event = gold['protocol']['daxed_event']
    conflict = protocol_pred.get('conflict') or {}
    protocol_checks = dict(
        acquire_status=bool(
            (protocol_pred.get('acquire') or {}).get('status')
            == gold['protocol']['acquire_status']),
        conflict_fail_closed=bool(
            conflict.get('status') == gold['protocol']['conflict_status']
            and _event_ok(conflict.get('existing_before'), expected_event)
            and _event_ok(conflict.get('existing_after'), expected_event)),
        retract_status=bool(
            (protocol_pred.get('retract') or {}).get('status')
            == gold['protocol']['retract_status']),
        after_retract_abstains=bool(
            _abstain_ok(protocol_pred.get('after_retract'))),
        restore_status=bool(
            (protocol_pred.get('restore') or {}).get('status')
            == gold['protocol']['restore_status']),
        after_restore_existing_event=bool(
            _event_ok(protocol_pred.get('after_restore_existing'),
                      expected_event)),
        insufficient_no_schema_change=bool(
            protocol_pred.get('schema_count_before_insufficient')
            == protocol_pred.get('schema_count_after_insufficient')),
    )
    correct_total = sum(block['correct'] for block in blocks.values())
    item_total = sum(block['total'] for block in blocks.values())
    return dict(
        version=VERSION,
        blocks=blocks,
        query_items_total=item_total,
        query_items_correct=correct_total,
        query_accuracy=(correct_total / item_total) if item_total else 0.0,
        protocol_checks=protocol_checks,
        protocol_all_true=all(protocol_checks.values()),
        floors=dict(FLOORS))


def selfcheck():
    suite = build_suite()
    public = suite['public']
    gold = suite['gold']
    metadata = suite['metadata']
    checks = dict(
        primary_experiences=len(
            suite['teaching']['primary_experiences']) == 3,
        paraphrase_experiences=len(
            suite['teaching']['paraphrase_experiences']) == 3,
        counts_match=bool(
            len(public['main_transfer']) == 12
            and len(public['paraphrase']) == 16
            and len(public['unknown_before']) == 4
            and len(public['unknown_after']) == 8
            and len(public['unknown_still']) == 4
            and len(public['after_restore']) == 4
            and len(public['insufficient']) == 4
            and metadata['total_query_items'] == 52),
        gold_ids_match=all(
            set(gold[block]) == {item['id'] for item in public[block]}
            for block in ('main_transfer', 'paraphrase',
                          'unknown_before', 'unknown_after',
                          'unknown_still', 'after_restore',
                          'insufficient')),
        paraphrase_positive_events_equal=all(
            gold['main_transfer']['t' + str(i + 1)] ==
            _event(*MAIN_SPECS[i][1:])
            for i in range(8)),
        paraphrase_negative_events_differ=all(
            _event(*MAIN_SPECS[i][1:]) !=
            _event(*MAIN_SPECS[(i + 8) % len(MAIN_SPECS)][1:])
            for i in range(8)),
        unknown_observation_matches_daxed_event=bool(
            _pair_for_unknown('nina', 'ben', 'candies', 4) ==
            dict(before=suite['teaching']['unknown_observation']['before'],
                 after=suite['teaching']['unknown_observation']['after'])
            and gold['protocol']['daxed_event'] ==
            _event('nina', 'ben', 'candies', 4)),
        conflict_observation_differs=bool(
            gold['protocol']['daxed_event'] !=
            _event('nina', 'vito', 'candies', 4)),
        public_does_not_expose_gold=bool(
            all(block in public for block in
                ('main_transfer', 'paraphrase', 'unknown_before',
                 'unknown_after', 'unknown_still', 'after_restore',
                 'insufficient'))
            and suite['teaching'].get('no_gold_included') is True
            and 'gold' not in public),
        no_raw_third_party_text=bool(metadata['raw_third_party_text'] is False
                                     and metadata['synthetic_mini_world']),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
