"""NEXUS-114R1 probes: fix evidence-insufficient world and keep prior probes."""

import probes114 as _base


def unparsed_probes():
    return _base.unparsed_probes()


def ambiguity_probes():
    return _base.ambiguity_probes()


def realizer_failure_probes():
    return _base.realizer_failure_probes()


def verifier_conflict_probes():
    return _base.verifier_conflict_probes()


def evidence_probes():
    gold = _base._row('how many figs does vera have?', '@ask_count', '@possession',
                      '@how_many_do', '@positive', 'vera', 'figs', '@none')
    return [
        dict(id='evidence_insufficient', text=gold['text'], gold=gold,
             world=[dict(op='init', owner='vera', item='apples',
                         attribute='', quantity=3)],
             expected_layer='evidence_insufficient'),
        dict(id='evidence_sufficient', text=gold['text'], gold=gold,
             world=[dict(op='init', owner='vera', item='figs',
                         attribute='', quantity=3)],
             expected_layer='executable', expected_answer=3),
    ]
