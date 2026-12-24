"""Bounded induction and scoped associative storage for native relation operations."""

from collections import defaultdict
import json


SCOPE = 'nexus085-directed-english'
CONTRACTS = {'relation': 'frontier.directed_edge', 'objective': 'frontier.reachability',
             'bound': 'frontier.hop_bound', 'coverage': 'frontier.premise_coverage'}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def words(tokens):
    return tuple(word.casefold() for word in tokens)


def spans(tokens):
    """Split at punctuation without assigning grammatical roles."""
    offset = 0
    for i, word in enumerate(tokens):
        if word in ('.', '?', '!'):
            if offset < i:
                yield offset, i, word
            offset = i + 1
    if offset < len(tokens):
        yield offset, len(tokens), ''


class Store:
    def __init__(self, engine, memory, journal=None):
        self.engine, self.memory = engine, memory
        self.journal = memory.Journal() if journal is None else journal
        self.index = None

    def key(self, contract, cue):
        return self.engine.scope_key(SCOPE, encode([contract, list(cue)]))

    def commit(self, contract, cue, record):
        key = self.key(contract, cue)
        name = encode([contract, list(cue)])
        previous = next((r for r in self.journal.active() if r.key == key), None)
        revision = 1 if previous is None else previous.revision + 1
        payload = dict(record, contract=CONTRACTS[contract], cue=list(cue), revision=revision)
        self.journal.append(self.memory.Record(name, revision, key, (('operation', encode(payload)),),
                                               (('scope', SCOPE), ('expression', name))))
        self.index = None

    def retrieve(self, contract, cue):
        if self.index is None:
            active = self.journal.active()
            self.index = self.memory.Index(active) if len(active) >= 2 else {r.key: r for r in active}
        key = self.key(contract, cue)
        row = self.index.get(key) if isinstance(self.index, dict) else self.index.exact_get(key)
        if row is None:
            return None
        name = encode([contract, list(cue)])
        if row.id != name or row.graph != (('scope', SCOPE), ('expression', name)):
            raise ValueError('Scoped grammar record identity mismatch')
        value = json.loads(dict(row.typed)['operation'])
        if (value['contract'], value['cue'], value['revision']) != (CONTRACTS[contract], list(cue), row.revision):
            raise ValueError('Grammar record payload mismatch')
        return value

    def licensed(self, contract, cue):
        op = self.retrieve(contract, cue)
        return op if op and op['status'] == 'verified' else None


class Induction:
    def __init__(self, store):
        self.store = store
        self.evidence = defaultdict(dict)
        self.retired = set()

    def add(self, kind, cue, row, value, context, prefix=(), accepted=True, survivors=()):
        slot = (kind, tuple(cue))
        observations = self.evidence[slot]
        if row['id'] in observations:
            raise ValueError('Duplicate educational evidence')
        withdraw = set(row.get('withdraws', ()))
        if not withdraw <= observations.keys():
            raise ValueError('A correction can withdraw only earlier evidence for the same operation')
        if accepted:
            self.retired.update(withdraw)
        observations[row['id']] = dict(id=row['id'], provenance=row['provenance'], value=value,
                                       context=context, prefix=list(prefix), accepted=accepted,
                                       survivors=list(survivors), withdraws=sorted(withdraw))
        current = [item for key, item in observations.items() if key not in self.retired and item['accepted']]
        variants = {encode(item['value']) for item in current}
        verified = len(current) >= 2 and len(variants) == 1
        support = current if verified else []
        excluded = [item for item in observations.values() if item not in support]
        unresolved = variants | {encode(choice) for item in observations.values()
                                 if item['id'] not in self.retired and not item['accepted']
                                 for choice in item['survivors']}
        self.store.commit(kind, cue, dict(
            variables=['x0', 'x1'] if kind in ('relation', 'objective') else [],
            binding_constraint=current[0]['value'] if verified else None,
            status='verified' if verified else 'unresolved',
            alternatives=[json.loads(choice) for choice in sorted(variants if verified else unresolved)],
            prefixes=sorted({tuple(item['prefix']) for item in support}),
            context_cues=[item['context'] for item in support[-4:]],
            support=[item['id'] for item in support], contradictory_or_unverified=excluded,
            provenance={item['id']:item['provenance'] for item in observations.values()},
            withdrawn=sorted(set(observations) & self.retired)))


def lexical_candidates(record, lo, hi, kind, store, similarity):
    tokens = record['tokens']
    normalized = words(tokens)
    options = []
    for i in range(lo, hi - 2):
        for width in range(1, min(5, hi - i - 2) + 1):
            j = i + width + 1
            cue = normalized[i + 1:j]
            op = store.licensed(kind, cue)
            if op is None or list(normalized[lo:i]) not in op['prefixes']:
                continue
            if not all(tokens[p].isalpha() and
                       (tokens[p][0].isupper() or int(record['native_roles'][p]) == 1) for p in (i, j)):
                continue
            if tokens[i].casefold() == tokens[j].casefold():
                continue
            tail = normalized[j + 1:hi]
            limit = store.licensed('bound', tail) if kind == 'objective' else None
            if (kind == 'relation' and tail) or (kind == 'objective' and limit is None):
                continue
            direction = op['binding_constraint']
            endpoints = [(i, j)[index] for index in direction]
            options.append(dict(endpoints=endpoints, limit=limit,
                                kind=kind, cue=list(cue), operation_revision=op['revision'],
                                context_support=similarity(record, i + 1, j, op)))
    return sorted(options, key=lambda x: -x['context_support'])


def interpret(record, store, similarity):
    coverage, edges, queries, unread, retrieval = [], [], [], [], []
    tokens = record['tokens']
    for lo, hi, punctuation in spans(tokens):
        scope_op = store.licensed('coverage', words(tokens[lo:hi]))
        if scope_op is not None and punctuation != '?':
            coverage.append(scope_op['binding_constraint'])
            retrieval.append(scope_op['cue'])
            continue
        kind = 'objective' if punctuation == '?' else 'relation'
        options = lexical_candidates(record, lo, hi, kind, store, similarity)
        retrieval.extend(options)
        if len(options) != 1:
            unread.append([lo, hi])
            continue
        item = options[0]
        if kind == 'objective':
            queries.append([*item['endpoints'], item['limit']['binding_constraint']])
        else:
            edges.append(item['endpoints'])
    if not 1 <= len(edges) <= 3 or len(queries) != 1 or len({tuple(edge) for edge in edges}) != len(edges):
        return None, dict(retrieved=retrieval, unread=unread, scope=coverage)
    return dict(edges=edges, query=queries[0], complete=bool(coverage) and all(coverage) and not unread), dict(
        retrieved=retrieval, unread=unread, scope=coverage)
