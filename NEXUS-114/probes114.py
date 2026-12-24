"""NEXUS-114 epistemic-state probes (evaluation-only, separated from runtime)."""


def _row(text, intent, relation, structure, polarity, owner, item, quantity,
         constraints=None):
    return dict(text=text, intent=intent, relation=relation, structure=structure,
                polarity=polarity, owner=owner, item=item, quantity=quantity,
                constraints=dict(constraints or {}))


def unparsed_probes():
    """Out-of-contract utterances where forced parses should be flagged unresolved."""
    return [
        dict(id='yes_no_question', text='does vera have 3 figs?',
             reason='yes/no question is outside the 3 intent classes'),
        dict(id='modal', text='vera might have 3 figs.',
             reason='modal possibility is not in the schema'),
        dict(id='conditional', text='if vera has 3 figs then the cask is not empty.',
             reason='conditional is not in the schema'),
        dict(id='two_claims', text='vera has 3 figs, and walter has 2 spools.',
             reason='two claims cannot fit one frame'),
        dict(id='request', text='please tell me whether the cask contains 3 figs.',
             reason='request is not in the schema'),
        dict(id='open_wh', text='what is in the cask?',
             reason='open wh-question is outside the structure set'),
    ]


def evidence_probes():
    gold = _row('how many figs does vera have?', '@ask_count', '@possession',
                '@how_many_do', '@positive', 'vera', 'figs', '@none')
    return [
        dict(id='evidence_insufficient', text=gold['text'], gold=gold,
             world=[], expected_layer='evidence_insufficient'),
        dict(id='evidence_sufficient', text=gold['text'], gold=gold,
             world=[dict(op='init', owner='vera', item='figs',
                         attribute='', quantity=3)],
             expected_layer='executable', expected_answer=3),
    ]


def ambiguity_probes():
    gold = _row('there are not 34 beans in the coffer.', '@statement',
                '@containment', '@there_in', '@negative', 'coffer', 'beans', '34')
    return [dict(id='active_vs_teacher_novel', text=gold['text'], gold=gold,
                 expected_layer='multiple_hypotheses')]


def realizer_failure_probes():
    return [
        dict(id='novel_there_in_1', gold=_row(
            'there are not 34 beans in the coffer.', '@statement',
            '@containment', '@there_in', '@negative', 'coffer', 'beans', '34')),
        dict(id='novel_there_in_2', gold=_row(
            'there are not 35 nails in the safe.', '@statement',
            '@containment', '@there_in', '@negative', 'safe', 'nails', '35')),
    ]


def verifier_conflict_probes():
    return [
        dict(id='locker_negative', gold=_row(
            'which locker does not contain 24 shells?', '@ask_owner',
            '@containment', '@which_entity', '@negative', '@none',
            'shells', '24', {'@type': 'locker', '@color': None})),
        dict(id='safe_negative', gold=_row(
            'which safe does not hold 36 beans?', '@ask_owner',
            '@containment', '@which_entity', '@negative', '@none',
            'beans', '36', {'@type': 'safe', '@color': None})),
    ]
