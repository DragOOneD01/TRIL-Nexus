"""Frozen semantic reconsideration over independently scoped typed observations."""
from dataclasses import dataclass
import hashlib
import json
import random

import torch
from torch.nn import functional as F

import nexus021r1 as hrl
import nexus076_e1 as e1
import nexus075r2_binding_verifier as vm
import nexus015ir3 as evidence

FIELDS = ('owner', 'item', 'quantity', 'ownership')
CATALOG = (
    ('recall', ('request',), 'observations'),
    ('verify', ('observations', 'proposals'), 'assessment'),
    ('revise', ('assessment',), 'reconsidered'),
    ('commit', ('reconsidered',), 'decision'),
)


@dataclass(frozen=True)
class Observation:
    field: str
    value: str | int
    source: str


@dataclass(frozen=True)
class Proposals:
    initial: tuple | None
    alternatives: tuple
    roles: dict


def valid(field, value):
    if field in FIELDS[:2]:
        return isinstance(value, str) and value.isalpha() and value == value.casefold()
    if field == 'quantity':
        return type(value) is int and 0 <= value <= e1.LIMIT
    return field == 'ownership' and type(value) is int and value in (0, 1)


def restore_formal_memory(core):
    """Use the verified integrated parent memory, a strict extension of 015H."""
    root = core.checkpoints_dir
    ir2 = root/'NEXUS-015IR2-PERSISTENT-INVESTIGATION'
    ir3 = root/'NEXUS-015IR3-GLOBAL-INVESTIGATION'
    parent = json.loads((ir2/'summary.json').read_text(encoding='utf-8'))
    integrated = json.loads((ir3/'summary.json').read_text(encoding='utf-8'))
    if (parent['status']!='SYSTEM_PERSISTENT_INVESTIGATION_PASS' or
        integrated['status']!='SYSTEM_GLOBAL_INVESTIGATION_PASS' or
        not all(parent['gates'].values()) or not all(integrated['gates'].values())):
        raise ValueError('Integrated formal memory lineage is not validated')
    for path in (ir2/'summary.json',ir3/'summary.json'):
        core.rt.paths[str(path)] = e1.file_hash(path)
    for name,key,attr in [('formal_memory.json','memory_sha256','mem'),
                          ('notation_map.json','notation_sha256','nt')]:
        path = ir2/name
        digest = e1.file_hash(path)
        if digest!=parent[key]:
            raise ValueError(f'Integrated parent integrity failure: {path}')
        data = json.loads(path.read_text(encoding='utf-8'))
        older = getattr(core.rt,attr)
        if any(data.get(k)!=v for k,v in older.items()):
            raise ValueError(f'Integrated parent changed existing {attr} definitions')
        setattr(core.rt,attr,data)
        core.rt.paths[str(path)] = digest


@torch.no_grad()
def propose(model, context, native, texts):
    """Expose E1 uncertainty. Use at most one alternate per coordinate."""
    try:
        tokens, hidden, pad = context.encode(texts)
    except ValueError:
        return [Proposals(None, (), {'error':'utterance exceeds E1 token bounds'}) for _ in texts]
    predictions = model(hidden, pad, native)[:4]
    results = []
    for index, words in enumerate(tokens):
        ranked = {}
        for role, logits in zip(FIELDS, predictions):
            probabilities = logits[index].softmax(-1)
            scores, ids = probabilities.topk(min(2, len(probabilities)))
            ranked[role] = tuple(
                (words[j].casefold() if role in FIELDS[:2] else j, round(score, 7))
                for j, score in zip(ids.tolist(), scores.tolist())
                if role not in FIELDS[:2] or (j<len(words) and words[j].isalpha()))
        first = tuple(ranked[f][0][0] for f in FIELDS) if all(ranked.values()) else None
        if first and first[0] == first[1]:
            first = None
        alternatives = []
        if first:
            alternatives.append(first)
            for i, field in enumerate(FIELDS):
                if len(ranked[field]) == 2:
                    alternative = first[:i] + (ranked[field][1][0],) + first[i+1:]
                    if alternative[0] != alternative[1]:
                        alternatives.append(alternative)
        results.append(Proposals(first, tuple(dict.fromkeys(alternatives)), ranked))
    return results


class WitnessMemory:
    """010 Journal/Index via 015IR3. Assertions are public episode context."""
    def __init__(self, runtime):
        self.memory = evidence.EvidenceMemory(runtime.memory)
        self.sources = {}

    def add(self, scope, observation):
        if not valid(observation.field, observation.value) or not observation.source:
            raise ValueError('Invalid typed observation')
        key = (scope, observation.field, observation.source)
        former = self.sources.setdefault(key, set())
        if former and observation.value not in former:
            self.memory.record(scope,':'.join(key[1:]),16,'conflicting observations for same witness')
        former.add(observation.value)
        self.memory.record(scope,':'.join(key[1:]),2,'certified as episode input')

    def recall(self, scope):
        values = {field:{} for field in FIELDS}
        conflicts = set()
        for (window, field, name), facts in self.sources.items():
            if window != scope:
                continue
            _, value, quarantine = self.memory.lookup(window,f'{field}:{name}')
            if quarantine:
                conflicts.add(field)
            elif value == 2:
                for fact in facts:
                    values[field].setdefault(fact,[]).append(name)
        for field in FIELDS:
            if len(values[field])>1:
                conflicts.add(field)
        return values, sorted(conflicts)


def make_route(runtime, episode, field, observations, ranked, seed):
    """Declare role → independently observed source → value. No path traversal here."""
    rng = random.Random(f'{seed}:{field}')
    symbols = list(runtime.r9.SYMBOLS)
    rng.shuffle(symbols)
    start, witness, decoy, distractor, target, *pool = symbols
    value = next(iter(observations))
    options = {target:value}
    for alternate, _ in ranked:
        if valid(field,alternate) and alternate not in options.values():
            options[pool.pop()] = alternate
    if len(options)==1:
        options[pool.pop()] = (value+1)%(e1.LIMIT+1) if field=='quantity' else (
            1-value if field=='ownership' else 'unattested')
    alternate = next(symbol for symbol in options if symbol!=target)
    edges = [(start,witness),(witness,target),(decoy,alternate),(distractor,decoy)]
    rng.shuffle(edges)
    r = runtime.r9
    graph = r.r6.Input(episode,tuple(edges),start,'forward',2,'base')
    typed = tuple(('R',a,b) for a,b in edges)
    native = r.Input(episode,typed,tuple(edges),start,(('R','forward'),),start,'mixed',r.N,'base')
    return graph,native,options, decoy


def hash_tensor(vector):
    return hashlib.sha256(vector.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


@torch.no_grad()
def feedback_route(runtime, graph, typed, symbols, perturb, use_feedback):
    """Run unmodified R6. Intercept its second query input for one verified splice."""
    r = runtime.r9
    model = runtime.r6
    args = (model,[graph],runtime.d,runtime.arm)
    _, original = r.r6.rollout(*args)
    first = original[0,0]
    prior = first.softmax(-1)
    first_symbol = chr(int(first.argmax()))
    current = perturb if perturb is not None else first_symbol
    if current not in r.IDX:
        current = max(r.SYMBOLS,key=lambda s:float(first[ord(s)]))
    repaired = r.repair(runtime.models['core'], runtime.models['verifier'], [typed],
                        [[r.IDX[current]]], 'top4', 1,runtime.vth,runtime.d,runtime.a.batch)[0]
    trace = dict(initial_hop=first_symbol, committed_hop=current, repair=repaired)
    if not repaired['trace']:
        return None, dict(trace, blocked='009 could not verify first hop')

    verified = r.SYMBOLS[repaired['trace'][0]]
    # For the controlled perturbation both arms receive the same perturbed state.
    # Otherwise use exactly the unmodified R6 soft prior as the control input.
    base = prior.clone()
    if perturb is not None:
        base.zero_()
        base[ord(current)] = 1.
    # Condition the query state on the native rollback result. A rejected
    # intermediate symbol must not retain probability in a verified state.
    # With one certified witness this distribution has a single survivor.
    verified_posterior = torch.zeros_like(prior)
    verified_posterior[ord(verified)] = 1.
    posterior = verified_posterior if use_feedback else base
    embedding = posterior @ model.token.weight
    state_hashes = []
    visits = 0

    def splice(_module, args):
        nonlocal visits
        visits += 1
        if visits != 3:
            return None
        z, *rest = args
        state_hashes.append(hash_tensor(z))
        revised = z.clone()
        revised[:,3,:] = embedding + model.position.weight[3]
        state_hashes.append(hash_tensor(revised))
        return (revised,*rest)

    handle = model.blocks[0].register_forward_pre_hook(splice)
    try:
        final, _ = r.r6.rollout(*args)
    finally:
        handle.remove()
    if visits != 3 or len(state_hashes)!=2:
        raise RuntimeError('R6 recurrent hook did not run at the second hop')
    # A finite symbol vocabulary is a representation boundary. It cannot certify an edge.
    winner = max(symbols,key=lambda s:float(final[0,ord(s)]))
    second_job = [(typed,0,verified)]
    scores = r.verify(runtime.models['verifier'],second_job,[[r.IDX[winner]]],
                      runtime.d,runtime.a.batch)[0]
    logits = {s:float(final[0,ord(s)]) for s in symbols}
    # Raw edge coverage is checked against independent observations as well as native 008.
    supported = (graph.query,verified) in graph.edges and (verified,winner) in graph.edges
    accepted = bool(supported and scores[0]>=runtime.vth)
    trace.update(verified_hop=verified, base_mass=float(base[ord(verified)]),
                 reinjected_mass=float(posterior[ord(verified)]), input_state_hashes=state_hashes,
                 embedding_hash=hash_tensor(embedding), output_logits=logits,
                 chosen_symbol=winner, native_008_logit=scores[0], supported=supported,
                 accepted=accepted, unmodified_r6_logits={s:float(original[0,-1,ord(s)]) for s in symbols})
    return (symbols[winner] if accepted else None),trace


class Revision:
    def __init__(self, core, memory):
        self.core = core
        self.memory = memory
        restore_formal_memory(core)

    def run(self, episode, text, proposals, *, feedback=True, recall=True, live=(), perturb=False, seed=762):
        rt = self.core.rt
        state = {'request':text,'proposals':proposals}
        failed = set()
        events = []
        calls = 0
        for cycle in range(len(CATALOG)):
            ready, ids, goal, edges, size = hrl.graph(CATALOG,state,failed,'decision',seed+cycle)
            ranked, count = self.core.composer.paths(edges,[ids[row[0]] for row in ready],goal,size,episode)
            calls += count
            choices = [(entry['distance'],i) for i,entry in enumerate(ranked) if 0<entry['distance']<16]
            if not choices:
                break
            name, _, field = ready[min(choices)[1]]
            event = dict(contract=name, candidates=[row[0] for row in ready], neural_paths=ranked)
            events.append(event)
            if name == 'recall':
                values, conflicts = self.memory.recall(episode) if recall else ({f:{} for f in FIELDS}, [])
                for observation in live:
                    if not valid(observation.field,observation.value):
                        raise ValueError('Invalid live observation')
                    values[observation.field].setdefault(observation.value,[]).append(observation.source)
                state[field] = (values,sorted(set(conflicts)|{f for f in FIELDS if len(values[f])>1}))
                event['observations'] = {f:[dict(value=x,sources=y) for x,y in a.items()] for f,a in values.items()}
            elif name == 'verify':
                values, conflicts = state['observations']
                mismatches = [f for f,v in zip(FIELDS,proposals.initial or ()) if values[f] and v not in values[f]]
                state[field] = dict(values=values,conflicts=conflicts,mismatches=mismatches)
                event.update(conflicts=conflicts,mismatches=mismatches,initial=proposals.initial)
            elif name == 'revise':
                audit = state['assessment']
                revised = {}
                event['routes'] = {}
                for f in FIELDS:
                    if f in audit['conflicts'] or not audit['values'][f]:
                        continue
                    graph, typed, symbols, decoy = make_route(rt,episode,f,audit['values'][f],
                                                              proposals.roles.get(f,()),seed)
                    value, trace = feedback_route(rt,graph,typed,symbols,decoy if perturb else None,feedback)
                    event['routes'][f] = dict(trace, graph=graph.edges, query=graph.query,
                                              observation_provenance=audit['values'][f], symbol_values=symbols)
                    if value is not None:
                        revised[f] = value
                    if f=='ownership' and value==0:
                        break
                state[field] = revised
            else:
                revised = state['reconsidered']
                decision = None
                if revised.get('ownership') == 0:
                    decision = ('non_ownership',)
                if revised.get('ownership') == 1 and all(f in revised for f in FIELDS):
                    quantity, steps = vm.eval_formal_vm_015g(rt,str(revised['quantity']))
                    decision = (revised['owner'],revised['item'],quantity,1)
                    event['vm_steps'] = steps
                state[field] = decision
        return dict(utterance=text, initial=proposals.initial, initial_candidates=proposals.alternatives,
                    role_evidence=proposals.roles, final=state.get('decision'), steps=events,
                    controller_calls=calls)

