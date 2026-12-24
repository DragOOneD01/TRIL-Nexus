"""Reproduce the legacy representation round trip before any optimizer step."""

from collections import Counter

from corpus091r3 import grounding, write
from curriculum092 import candidates
from diagnose091r4 import trace_row
from learner091r2 import parse, stream, transferable
from train092 import PARENT, load_parent


FOCUSES = {
    'two_initializations': 'init_init',
    'independent_entities': 'different_entities',
    'independent_attributes': 'same_item_distinct_attributes',
    'independent_quantities': 'different_entities',
    'multiple_transitions': 'three_ops_same_entity',
    'independent_declarations_and_goal': 'independent_initializations_goal',
    'contextual_owner': 'antecedent_followup',
}


def audit(core, original, dev, folder, emit):
    model, _ = load_parent(PARENT, core)
    model.eval()
    pool = candidates(original)
    witnesses = []
    missing = []
    for label, focus in FOCUSES.items():
        found = False
        for row in pool:
            if row['focus'] != focus or not transferable(row):
                continue
            ops = row['operations']
            if label == 'independent_quantities' and ops[0]['quantity'] == ops[1]['quantity']:
                continue
            proof = grounding(core, row)
            if proof['status'] != 'EXECUTED':
                continue
            witnesses.append((label, row))
            found = True
            break
        if not found:
            missing.append(label)
    witnesses += [('development', r) for r in dev[:12]]
    records = []
    forced = Counter()
    for label, row in witnesses:
        serialized = stream(row['operations'])
        decoded = parse(serialized)
        exact = decoded == row['operations']
        proof = grounding(core, dict(row, operations=decoded)) if exact else {'status': 'ROUNDTRIP_MISMATCH'}
        trace = trace_row(model, row)
        for i, (role, value, ordinal) in enumerate(trace['ordered']):
            if ordinal == 1:
                kind = 'operation' if role == 'op' else 'argument'
                forced[kind+'_total'] += 1
                forced[kind+'_forced'] += trace['forced_tokens'][i] == value
                forced[kind+'_free'] += i < len(trace['free_tokens']) and trace['free_tokens'][i] == value
        record = dict(probe=label, serialized=serialized, decoded=decoded, round_trip=exact, native=proof, trace=trace)
        records.append(record)
        emit('REPRESENTATION', probe=label, id=row['id'], round_trip=exact,
             native=proof['status'], first_free_error=trace['first_error'])
    passed = not missing and all(r['round_trip'] and r['native']['status']=='EXECUTED' for r in records)
    write(folder/'representation-audit.json', dict(
        passed=passed, missing=missing, probes=records, second_operation=dict(forced),
        implementation=dict(
            operation='Existing explicit 091 tags and fixed role arities delimit operations.',
            pointers='Shared lexical copy head. The existing target accepts multiple occurrences of the same surface.',
            masks='Existing autoregressive inference mask used in the forced probe as well.',
            history='True previous tokens for forced decoding, generated previous tokens for autonomous decoding.',
            source_attention='Existing 081 contextual memory and source padding mask; no causal attention attribution.',
            consistency='Both paths use the existing encoder and decoder. Examiner targets never reach autonomous inference.',
            role_supervision='Clause occurrences are compatible with existing pointer indices. No HRL vector is substituted.')))
    if not passed:
        raise RuntimeError('Phase A failed; the representation audit contains the missing or failing witnesses')
