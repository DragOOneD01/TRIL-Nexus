"""NEXUS-030 Native Causal Consequence Contract executed through Frozen HLR.

Extends nexus029_contract without modifying any prior version:
- Adds @causal native graph plans:
    @causal @fact <entity> <state_or_action> ...
            [@rule <cause> <effect> | @rule_neg <cause> <outcome> ...]
            @ask_causal <entity> <query_outcome> @end
- Executes natively via HLR multi-hop reachability (old.ir.graph_command):
    - Combines interlocutor-stated facts/rules with auditable background causal links
      (nexus030_causal_knowledge.json). Explicit prompt rules ALWAYS override conflicting
      background links so counterfactual premises flip HLR reachability cleanly.
    - Queries HLR for reachability from <entity> to <query_outcome> AND to not_<query_outcome>:
        * reachable(<query_outcome>) & not reachable(not_<query_outcome>) -> YES
        * reachable(not_<query_outcome>) & not reachable(<query_outcome>) -> NO
        * neither reachable (or conflicting paths)                        -> UNCERTAIN
"""

import json
from pathlib import Path

import nexus028 as old
import nexus028r5 as typed
import nexus029_contract as r29_contract


CAUSAL_KB_PATH = Path('nexus030_causal_knowledge.json')
_CAUSAL_KB = None


def load_causal_kb():
    global _CAUSAL_KB
    if _CAUSAL_KB is None:
        data = json.loads(CAUSAL_KB_PATH.read_text(encoding='utf-8'))
        _CAUSAL_KB = [(a.casefold(), b.casefold()) for a, b in data['links']]
    return _CAUSAL_KB


def causal_target(facts, rules, entity, outcome):
    """Build @causal target token sequence.

    rules: list of (cause, effect, negated_bool)
    """
    out = ['@causal']
    for e, st in facts:
        out.extend(('@fact', old.cp(e), old.cp(st)))
    for cause, effect, neg in rules:
        out.extend(('@rule_neg' if neg else '@rule', old.cp(cause), old.cp(effect)))
    out.extend(('@ask_causal', old.cp(entity), old.cp(outcome), '@end'))
    return out


def parse(proposal, x):
    tokens = proposal['tokens']
    if not tokens:
        raise ValueError('Empty proposal.')
    if tokens[0] == '@causal':
        if not proposal['terminated'] or len(tokens) < 8 or tokens[-1] != '@end':
            raise ValueError('Incomplete @causal proposal.')
        facts, rules = [], []
        query = None
        i = 1
        while i < len(tokens) - 1:
            tok = tokens[i]
            if tok == '@fact':
                if i + 2 >= len(tokens) - 1:
                    raise ValueError('Incomplete @fact in @causal.')
                e_t, s_t = tokens[i + 1], tokens[i + 2]
                if not (isinstance(e_t, dict) and isinstance(s_t, dict)):
                    raise ValueError('@causal @fact requires copied spans.')
                facts.append([e_t['copy'], s_t['copy']])
                i += 3
            elif tok in ('@rule', '@rule_neg'):
                if i + 2 >= len(tokens) - 1:
                    raise ValueError('Incomplete @rule in @causal.')
                c_t, ef_t = tokens[i + 1], tokens[i + 2]
                if not (isinstance(c_t, dict) and isinstance(ef_t, dict)):
                    raise ValueError('@causal @rule requires copied spans.')
                rules.append([c_t['copy'], ef_t['copy'], tok == '@rule_neg'])
                i += 3
            elif tok == '@ask_causal':
                if i + 2 >= len(tokens) - 1:
                    raise ValueError('Incomplete @ask_causal in @causal.')
                qe_t, qo_t = tokens[i + 1], tokens[i + 2]
                if not (isinstance(qe_t, dict) and isinstance(qo_t, dict)):
                    raise ValueError('@ask_causal requires copied spans.')
                query = [qe_t['copy'], qo_t['copy']]
                i += 3
            else:
                raise ValueError(f'Unexpected token in @causal: {tok!r}')
        if not facts or query is None:
            raise ValueError('@causal requires at least one @fact and one @ask_causal.')
        return {'kind': 'causal', 'facts': facts, 'rules': rules, 'query': query}
    return r29_contract.parse(proposal, x)


def _norm_stem(word):
    """Lightweight morphological stem for matching causal KB keys (e.g. melts->melt, runs->run)."""
    w = word.casefold()
    for suf in ('ing', 'ed', 'es', 's'):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def execute_causal(x, a, plan):
    """Execute @causal plan natively via HLR multi-hop reachability (old.ir.graph_command)."""
    facts = plan['facts']
    rules = plan['rules']
    q_entity_raw, q_outcome_raw = plan['query']
    qe_cf = q_entity_raw.casefold()
    qo_cf = q_outcome_raw.casefold()
    qo_stem = _norm_stem(qo_cf)

    # 1. Explicit rules from prompt override conflicting background links for the same cause
    explicit_causes = set()
    edge_pairs = []  # (src_label, dst_label)
    for e, st in facts:
        edge_pairs.append((f'E:{e.casefold()}', f'S:{_norm_stem(st)}'))
    for cause, eff, neg in rules:
        c_stem = _norm_stem(cause)
        e_stem = _norm_stem(eff)
        explicit_causes.add(c_stem)
        dst = f'S:not_{e_stem}' if neg else f'S:{e_stem}'
        edge_pairs.append((f'S:{c_stem}', dst))

    # 2. Add non-conflicting background causal links relevant to states/causes present in the prompt
    active_states = {_norm_stem(st) for _, st in facts} | {_norm_stem(eff) for _, eff, _ in rules}
    for kb_cause, kb_eff in load_causal_kb():
        c_stem = _norm_stem(kb_cause)
        if c_stem in active_states and c_stem not in explicit_causes:
            if kb_eff.startswith('not_'):
                dst = f'S:not_{_norm_stem(kb_eff[4:])}'
            else:
                dst = f'S:{_norm_stem(kb_eff)}'
            edge_pairs.append((f'S:{c_stem}', dst))

    # 3. Ensure query entity and both positive/negative query outcomes exist as graph nodes
    ent_node = f'E:{qe_cf}'
    pos_node = f'S:{qo_stem}'
    neg_node = f'S:not_{qo_stem}'

    nodes = list(dict.fromkeys([ent_node, pos_node, neg_node] + [n for pair in edge_pairs for n in pair]))
    if len(nodes) > 16:
        return {'status': 'UNCERTAIN', 'kind': 'causal', 'verdict': 'UNCERTAIN', 'reason': 'graph_limit', 'plan': plan}

    nmap = {n: f'N{i}' for i, n in enumerate(nodes)}
    edges = [list(q) for q in sorted({(nmap[u], nmap[v]) for u, v in edge_pairs if u != v})]
    if not edges:
        return {
            'status': 'ANSWER', 'kind': 'causal', 'verdict': 'UNCERTAIN',
            'entity': q_entity_raw, 'outcome': q_outcome_raw, 'native_calls': [], 'plan': plan,
        }

    runner = lambda q: old.ir.graph_command(json.dumps(q), x, a)
    pos_res = runner({'edges': edges, 'start': nmap[ent_node], 'goal': nmap[pos_node]})
    neg_res = runner({'edges': edges, 'start': nmap[ent_node], 'goal': nmap[neg_node]})

    pos_reach = (pos_res.get('status') == 'ANSWER' and isinstance(pos_res.get('distance'), int) and pos_res['distance'] < 16)
    neg_reach = (neg_res.get('status') == 'ANSWER' and isinstance(neg_res.get('distance'), int) and neg_res['distance'] < 16)

    if pos_reach and not neg_reach:
        verdict = 'YES'
    elif neg_reach and not pos_reach:
        verdict = 'NO'
    else:
        verdict = 'UNCERTAIN'

    return {
        'status': 'ANSWER',
        'kind': 'causal',
        'verdict': verdict,
        'entity': q_entity_raw,
        'outcome': q_outcome_raw,
        'native_calls': {'positive': pos_res, 'negative': neg_res},
        'plan': plan,
        'scope': 'Native HLR causal reachability over prompt facts/rules + auditable background links.',
    }


def _causal_next_030(tokens):
    """Typed syntax for @causal @fact <e> <s> ... [@rule/@rule_neg <c> <e> ...] @ask_causal <e> <o> @end."""
    index, facts, rules, asked = 1, 0, 0, False
    while index < len(tokens):
        tok = tokens[index]
        index += 1
        if tok == '@end':
            return ('<eos>',), None
        if tok in ('@fact', '@rule', '@rule_neg', '@ask_causal'):
            if len(tokens) - index < 2:
                return (), typed.LABEL
            index += 2
            if tok == '@fact':
                facts += 1
            elif tok in ('@rule', '@rule_neg'):
                rules += 1
            else:
                asked = True
        else:
            return (), None
    markers = []
    if not asked:
        if facts < 6 and rules == 0:
            markers.append('@fact')
        if facts and rules < 4:
            markers.extend(('@rule', '@rule_neg'))
        if facts:
            markers.append('@ask_causal')
    else:
        markers.append('@end')
    return tuple(markers), None


def forward_admissible_030(prefix, ids, source, vocab):
    if not prefix:
        kinds = ('@quantity', '@causal', '@attr', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@causal':
        allowed = _causal_next_030(prefix)
        markers, pattern = allowed
        choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
        if pattern is not None:
            for i in range(1, len(source)):
                if pattern.fullmatch(source[i]):
                    choices.append(vocab.n + i)
        return choices
    return r29_contract.forward_admissible_029(prefix, ids, source, vocab)


def reverse_source(result):
    if result.get('kind') == 'causal' and result.get('status') == 'ANSWER':
        return ['@result', '@causal', '@verdict:' + result['verdict'], result['entity'], result['outcome']]
    return r29_contract.reverse_source(result)


def reverse_causal_target(result):
    verdict = result['verdict']
    ent = old.cp(result['entity'])
    out = old.cp(result['outcome'])
    if verdict == 'YES':
        return ['yes', ',', ent, 'will', out, '.']
    if verdict == 'NO':
        return ['no', ',', ent, 'will', 'not', out, '.']
    return ['it', 'is', 'uncertain', 'whether', ent, 'will', out, '.']


def checked_english(proposal, native):
    if native.get('kind') == 'causal':
        if not proposal['terminated'] or native['status'] != 'ANSWER':
            return None
        expected = reverse_causal_target(native)
        if proposal['tokens'] != expected:
            return None
        text = ' '.join(old.literal(proposal['tokens'])).replace(' ,', ',').replace(' .', '.')
        return text[0].upper() + text[1:]
    return r29_contract.checked_english(proposal, native)
