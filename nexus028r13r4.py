"""NEXUS-028R13R4: Open-domain evaluator & interactive runner using old.ir.graph_command for @attr HLR.

Zero retraining and zero edits to prior versions.
"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import sys
import time
import traceback

import nexus028 as old
import nexus028r1 as parent
import nexus028r3 as previous
import nexus028r13 as r13
import nexus028r13_model as r13_model
import nexus028r13r2 as r13r2
import nexus028r13r3 as r13r3


NAME = 'NEXUS-028R13R4-OPEN-EVAL'
OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
DEFAULT_CANDIDATE = r13r2.DEFAULT_CANDIDATE


def execute_attr_hlr_v4(x, a, plan):
    """Execute @attr natively via old.ir.graph_command (exact HLR path of nexus028.execute_plan)."""
    facts = plan['facts']
    query_raw = plan['query']
    q_cf = query_raw.casefold()

    ents, props = [], []
    for e, p in facts:
        if e.casefold() not in [u.casefold() for u in ents]:
            ents.append(e)
        if p.casefold() not in [v.casefold() for v in props]:
            props.append(p)

    matched = next((e for e in ents if e.casefold() == q_cf), None)
    if matched is None:
        return {
            'status': 'UNKNOWN', 'kind': 'attr', 'entity': query_raw, 'attributes': [],
            'plan': plan, 'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
        }
    if len(ents) + len(props) > 16:
        return {'status': 'UNKNOWN', 'kind': 'attr', 'entity': matched, 'attributes': [], 'reason': 'native graph limit', 'plan': plan}

    em = {u.casefold(): f'E{k}' for k, u in enumerate(ents)}
    pm = {v.casefold(): f'P{k}' for k, v in enumerate(props)}
    edges = [list(q) for q in sorted({(em[e.casefold()], pm[p.casefold()]) for e, p in facts})]
    runner = lambda q: old.ir.graph_command(json.dumps(q), x, a)

    found, trace = [], []
    for p in props:
        try:
            res = runner({'edges': edges, 'start': em[matched.casefold()], 'goal': pm[p.casefold()]})
        except Exception as exc:
            res = {'status': 'UNKNOWN', 'reason': str(exc)}
        trace.append({'entity': matched, 'attribute': p, 'native': res})
        if res.get('status') == 'ANSWER' and res.get('distance') == 1:
            found.append(p)

    return {
        'status': 'ANSWER' if found else 'UNKNOWN',
        'kind': 'attr',
        'entity': matched,
        'attributes': found,
        'native_calls': trace,
        'plan': plan,
        'scope': 'Conditional on interlocutor-provided facts; no world-fact promotion.',
    }


r13r3.execute_attr_hlr = execute_attr_hlr_v4
r13r3.NAME = NAME


if __name__ == '__main__':
    raise SystemExit(r13r3.main())
