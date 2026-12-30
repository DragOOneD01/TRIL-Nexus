"""NEXUS-147B-1 evidence integrity ledger (separate audit layer).

Four states per active evidence record (CellBoundary-inspired principle only):
- VERIFIED: hash matches content, claim matches content, source declared,
  references present, no cycle/contradiction;
- UNVERIFIED: verification insufficient (missing hash, missing/unknown source,
  missing reference);
- MISSING: referenced evidence record absent;
- INVALID: hash mismatch, content-claim mismatch, circular reference or
  active contradiction.

Hash integrity is not truth: this ledger checks contract integrity and internal
consistency; external/independent verification is kept separate. No network,
no model, no evaluator labels.
"""

from collections import defaultdict
from hashlib import sha256
import json


def canonical_hash(value):
    payload = json.dumps(value, ensure_ascii=True, sort_keys=True,
                         separators=(',', ':')).encode('utf-8')
    return sha256(payload).hexdigest()


def make_record(evidence_id, content, source=None, references=(),
                include_hash=True, sha_override=None, claim=None):
    record = dict(
        id=evidence_id,
        content=content,
        claim=content if claim is None else claim,
        source=source,
        references=list(references),
    )
    if include_hash:
        record['sha256'] = (sha_override if sha_override is not None
                            else canonical_hash(content))
    return record


def _source_ok(source):
    return (isinstance(source, dict) and bool(source.get('id'))
            and bool(source.get('kind')))


def _cycle_nodes(by_id, references):
    color = {}
    stack = []
    cycles = set()

    def visit(node):
        color[node] = 1
        stack.append(node)
        for nxt in references.get(node, []):
            if nxt not in by_id:
                continue
            if color.get(nxt, 0) == 1:
                index = stack.index(nxt)
                cycles.update(stack[index:])
            elif color.get(nxt, 0) == 0:
                visit(nxt)
        stack.pop()
        color[node] = 2

    for node in sorted(by_id):
        if color.get(node, 0) == 0:
            visit(node)
    return sorted(cycles)


def audit_evidence(records, withdrawn=()):
    by_id = {}
    for record in records:
        by_id[record['id']] = record
    invalid = defaultdict(list)
    unverified = defaultdict(list)
    missing = set()
    references = {}

    for record in records:
        rid = record['id']
        content = record.get('content')
        claim = record.get('claim')
        expected = record.get('sha256')
        actual = canonical_hash(content) if content is not None else None
        if not isinstance(content, dict) or not content:
            invalid[rid].append('content_missing_or_malformed')
        if expected is None:
            unverified[rid].append('hash_missing')
        elif actual is not None and str(expected).lower() != actual:
            invalid[rid].append('hash_mismatch')
        if not isinstance(claim, dict) or not claim:
            invalid[rid].append('claim_missing')
        elif isinstance(content, dict):
            if any(content.get(key) != value for key, value in claim.items()):
                invalid[rid].append('content_claim_mismatch')
        if not _source_ok(record.get('source')):
            unverified[rid].append('source_unverified')
        refs = list(record.get('references') or [])
        references[rid] = refs
        for ref in refs:
            if ref not in by_id:
                missing.add(ref)
                unverified[rid].append(f'missing_reference:{ref}')

    cycles = _cycle_nodes(by_id, references)
    for rid in cycles:
        invalid[rid].append('circular_reference')

    # Verify withdrawal records early; withdrawals remove targets from active
    # evidence before contradiction detection.
    withdrawn = set(withdrawn)
    withdrawal_records = []
    for record in records:
        content = record.get('content') or {}
        if content.get('kind') == 'withdrawal':
            withdrawal_records.append(record)
            rid = record['id']
            if invalid[rid] or unverified[rid]:
                continue
            target = content.get('withdraws')
            targets = ([target] if isinstance(target, str)
                       else list(target or []))
            for item in targets:
                if item in by_id:
                    withdrawn.add(item)
                else:
                    missing.add(item)
                    unverified[rid].append(f'missing_withdrawal_target:{item}')

    facts_by_key = defaultdict(list)
    for record in records:
        rid = record['id']
        if rid in withdrawn:
            continue
        content = record.get('content') or {}
        fact = content.get('fact')
        if (isinstance(fact, dict) and fact.get('op') in ('init', 'amend')
                and fact.get('owner') is not None
                and fact.get('item') is not None
                and fact.get('attribute') is not None
                and isinstance(fact.get('quantity'), int)):
            key = (fact['owner'], fact['item'], fact['attribute'])
            facts_by_key[key].append((rid, fact['quantity']))

    contradictions = []
    for key in sorted(facts_by_key):
        rows = facts_by_key[key]
        quantities = sorted({quantity for _rid, quantity in rows})
        if len(quantities) > 1:
            ids = sorted(rid for rid, _quantity in rows)
            contradictions.append(dict(key=list(key), ids=ids,
                                       quantities=quantities))
            for rid in ids:
                if 'contradiction' not in invalid[rid]:
                    invalid[rid].append('contradiction')

    states = {}
    active_facts = []
    for record in records:
        rid = record['id']
        if rid in withdrawn:
            continue
        reasons = []
        if invalid[rid]:
            state = 'INVALID'
            reasons = sorted(invalid[rid])
        elif unverified[rid]:
            state = 'UNVERIFIED'
            reasons = sorted(unverified[rid])
        else:
            state = 'VERIFIED'
        states[rid] = dict(state=state, reasons=reasons)
        if state == 'VERIFIED':
            fact = (record.get('content') or {}).get('fact')
            if isinstance(fact, dict):
                active_facts.append(fact)
    for item in sorted(missing):
        if item not in by_id:
            states[item] = dict(state='MISSING', reasons=['evidence_absent'])

    return dict(
        states=states,
        missing_ids=sorted(missing),
        cycles=sorted(cycles),
        contradictions=contradictions,
        withdrawn=sorted(withdrawn),
        active_facts=active_facts,
    )


def states_only(audit):
    return {key: row['state'] for key, row in sorted(audit['states'].items())}
