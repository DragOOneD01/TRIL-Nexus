"""Recombine independently verified clauses outside the linguistic runtime."""

from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
import random
import re

from corpus091r3 import grounding, load, sha, write
from learner091r2 import CAP, stream, tokens, transferable
from lessons091r2 import QUESTIONS


ROOT = Path(__file__).resolve().parents[1]
R3 = ROOT / 'NEXUS-091R3'
DATA = R3 / 'runs/diagnostic-v2/C'
EXPECTED_DATA = 'cc6c512572bb59aa52d515db8efd664cd36396624494316afd93f5120933eaa6'


def key(op):
    return op['owner'], op['item'], op.get('attribute')


def pattern(row):
    return '+'.join(op['op'] for op in row['operations'])


def normalize(text):
    return ' '.join(tokens(text))


def original_rows():
    p = DATA / 'dataset.json'
    if sha(p) != EXPECTED_DATA or load(DATA / 'dataset.seal.json')['sha256'] != EXPECTED_DATA:
        raise ValueError(f'Protected R3 corpus changed: {p}')
    data = load(p)
    if len(data) != 2014 or len({r['id'] for r in data}) != 2014 or any(
        r.get('certificate', {}).get('status') != 'EXECUTED' for r in data
    ):
        raise ValueError('Historical native target certificates are incomplete')
    return data


def inventory(data):
    types = Counter(pattern(row) for row in data)
    return dict(total=len(data), sequences=dict(types),
                singles={op: types[op] for op in ('init', 'add', 'sub', 'current', 'initial')},
                independent_inits=sum(sum(op['op']=='init' for op in row['operations'])>=2 for row in data),
                multi_with_goal=sum(len(r['operations'])>1 and r['operations'][-1]['op'] in QUESTIONS for r in data),
                context_references=sum(bool(r.get('context')) for r in data),
                multi_turn=sum(bool(r.get('turns')) for r in data),
                original_surfaces=dict(Counter(r['surface_for_training'] for r in data)))


def clause(row):
    return row['text'] if row['text'][-1:] in '.?!' else row['text']+'.'


def composed(id_, level, units, background=(), focus='', contextual=False):
    pieces = [clause(row) for row in units]
    operations = [deepcopy(row['operations'][0]) for row in units]
    if contextual:
        # A pronoun is licensed only when all prior clauses have one owner.
        original = pieces[-1]
        owner = operations[-1]['owner']
        background = operations[:-1]
        query = original
        if {op['owner'] for op in background} == {owner}:
            person = re.compile(r'\b'+re.escape(owner)+r'\b', re.I)
            query, count = person.subn('that person', original)
            if count != 1:
                return None
        pieces[-1] = query
        operations = operations[-1:]
        return dict(id=id_,level=level,family='context',operations=operations,background=list(background),
            text=' | '.join(pieces),turn_text=query,prior_text=' | '.join(pieces[:-1]),reverse_text=original,
            pieces=pieces, clause_indices=[len(pieces)-1], support=[row['id'] for row in units],
            provenance='verified clauses in a controlled conversation, with single-antecedent rewriting',focus=focus)
    return dict(id=id_,level=level,family='two' if level in (2,3) else 'extended',
        operations=operations,background=list(background),text=' '.join(pieces),pieces=pieces,
        clause_indices=list(range(len(units))),support=[row['id'] for row in units],
        provenance='mechanical concatenation of unchanged verified single clauses',focus=focus)


def candidates(base):
    rng=random.Random(920207)
    pools=defaultdict(list)
    atomic=[row for row in base if len(row['operations'])==1 and row['text']]
    for row in atomic:
        operation=row['operations'][0]
        pools[(operation['op'],key(operation))].append(row)
    inits=[r for r in atomic if r['operations'][0]['op']=='init']
    first_order=sorted(inits,key=lambda r:r['id'])
    counters=Counter()
    seen=set()
    output=[]

    def add(level, units, background=(), focus='', contextual=False):
        if counters[(level,focus)]>=84:
            return
        result=composed(f'compose-{len(output):04}',level,units,background,focus,contextual)
        if result is None or len(tokens(result['text']))>=CAP or len(stream(result['operations']))>=CAP:
            return
        signature=(level,normalize(result['text']),tuple(key(op) for op in result['background']))
        if signature in seen:
            return
        seen.add(signature)
        counters[(level,focus)]+=1
        output.append(result)

    for init in first_order:
        a=init['operations'][0]
        k=key(a)
        other=[r for r in inits if r['operations'][0]['owner']!=a['owner']]
        same=[r for r in inits if r['operations'][0]['owner']==a['owner'] and key(r['operations'][0])!=k]
        if other:
            b=rng.choice(other)
            add(2,[init,b],focus='different_entities')
            add(3,[b,init],focus='init_init')
            same_count=[r for r in other if r['operations'][0]['quantity']==a['quantity']]
            if same_count:
                add(2,[init,rng.choice(same_count)],focus='identical_quantities')
            third=[r for r in other if key(r['operations'][0])!=key(b['operations'][0])]
            if third:
                add(4,[b,init,rng.choice(third)],focus='three_initializations')
        if same:
            add(2,[init,rng.choice(same)],focus='same_owner_distinct_slots')
        attrs=[r for r in same if r['operations'][0]['item']==a['item']]
        if attrs:
            add(2,[init,rng.choice(attrs)],focus='same_item_distinct_attributes')
        events={kind:pools[(kind,k)] for kind in ('add','sub')}
        goals=[r for kind in QUESTIONS for r in pools[(kind,k)]]
        for kind, choices in events.items():
            if choices:
                event=rng.choice(choices)
                add(2,[init,event],focus=f'independent_roles_init_{kind}')
                add(3,[init,event],focus=f'init_{kind}')
                if other:
                    add(4,[init,rng.choice(other),event],focus=f'extended_{kind}')
                if goals:
                    add(5,[init,event,rng.choice(goals)],focus=f'change_and_goal_{kind}')
                    add(6,[init,event,rng.choice(goals)],focus=f'followup_after_{kind}',contextual=True)
        if all(events.values()):
            inc,dec=rng.choice(events['add']),rng.choice(events['sub'])
            add(3,[inc,dec],[a],focus='add_sub')
            add(3,[dec,inc],[a],focus='sub_add')
            add(4,[init,inc,dec],focus='three_ops_same_entity')
        if goals and other:
            goal=rng.choice(goals)
            add(5,[init,rng.choice(other),goal],focus='independent_initializations_goal')
            add(6,[init,goal],focus='antecedent_followup',contextual=True)
            add(6,[rng.choice(other),init,goal],focus='new_topic_followup',contextual=True)

    for i, declaration in enumerate(first_order):
        a=declaration['operations'][0]
        others=[r for r in atomic if r['operations'][0]['op'] in ('add','sub')
                and r['operations'][0]['owner']!=a['owner'] and r['background']]
        if others:
            event=others[i%len(others)]
            add(2,[declaration,event],event['background'],focus='different_operations_entities')
    return output


def corpus(core, folder, report, emit, excluded=()):
    base=original_rows()
    reserved=set(excluded)
    base_text={normalize(r['text']) for r in base}
    if base_text & reserved:
        raise ValueError('Historical training material overlaps the reserved examination')
    accepted=[]
    rejected=[]
    for i,row in enumerate(candidates(base),1):
        if normalize(row['text']) in reserved:
            rejected.append(dict(id=row['id'],reason='reserved_surface'))
            continue
        if not transferable(row):
            rejected.append(dict(id=row['id'],reason='outside_existing_pointer_contract'))
            continue
        try:
            proof=grounding(core,row)
        except (ValueError, KeyError) as exc:
            rejected.append(dict(id=row['id'],reason='invalid_source_world',detail=str(exc)))
            continue
        if proof['status']!='EXECUTED':
            rejected.append(dict(id=row['id'],reason='native_target_validation',proof=proof))
            continue
        accepted.append(dict(row,certificate=proof))
        if i%64==0:
            emit('CURRICULUM',inspected=i,accepted=len(accepted),rejected=len(rejected))
    levels=Counter(row['level'] for row in accepted)
    if not all(levels[level] for level in range(2,7)):
        raise ValueError(f'No certified material in required curriculum levels: {dict(levels)}')
    dest=folder/'curriculum.json'
    write(dest,dict(original=base,mechanical=accepted))
    write(folder/'curriculum-rejected.json',rejected)
    write(folder/'curriculum-manifest.json',dict(sha256=sha(dest),original_sha256=EXPECTED_DATA,
        inventory=report,recombined=len(accepted),levels=dict(levels),
        recombined_sequences=dict(Counter(pattern(r) for r in accepted)),rejected=len(rejected)))
    return dest
