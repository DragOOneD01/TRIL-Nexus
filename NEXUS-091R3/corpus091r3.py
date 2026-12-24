"""Offline custody. Verify meaning against authored lessons, never student predictions."""

from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
import re
from pathlib import Path

from lessons091r2 import lesson, NOUNS, PREFIX
from nexus015j import cardinal


ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT/'NEXUS-091R2/runs/pilot-v1'
TOKEN = re.compile(r"[a-z]+(?:-[a-z]+)*|[0-9]+|[^\w\s]")
# Offline reviewer certificates for edits observed in this batch. The untouched
# occurrence sequence must agree. These records are never read by inference.
REVIEWED = {
    ('owns', 'has'): 'unchanged positive possession assertion',
    ('owns', 'possesses'): 'unchanged positive possession assertion',
    ('receives', 'gets'): 'unchanged positive inventory transition',
    ('initially', 'at first'): 'unchanged initial temporal objective',
    ('initially', 'at the start'): 'unchanged initial temporal objective',
    ('initially', 'originally'): 'unchanged initial temporal objective',
    ('left', 'remaining'): 'unchanged current temporal objective',
    ('left', 'now'): 'unchanged current temporal objective',
    ('left', ''): 'unmarked present-tense objective in the unchanged question',
}
INFLECTION = dict(books='book', pears='pear', cups='cup', tools='tool', boxes='box', apples='apple')


def load(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def rows(path):
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def intake(pilot=PILOT):
    for name in ('summary', 'admission'):
        path = pilot/(name+'.json')
        if sha(path) != load(pilot/(name+'.seal.json'))['sha256']:
            raise ValueError(f'Historical receipt changed: {path}')
    admission = load(pilot/'admission.json')
    historical = load(pilot/'dataset.json')
    if sha(pilot/'dataset.json') != admission['dataset_sha256']:
        raise ValueError('Historical selection differs from the admission receipt')
    generated = rows(pilot/'teacher-output.jsonl')
    verdicts = {r['case']:r['verdict'] for r in rows(pilot/'diagnostics.jsonl') if r['stage']=='NATIVE_ADMISSION'}
    indexed = {r['id']:r for r in generated}
    chosen = {r['id']:r for r in historical}
    if (len(generated), len(indexed), len(verdicts), len(historical), len(chosen),
            sum(v=='accepted' for v in verdicts.values())) != (2048,2048,2048,675,675,967):
        raise ValueError('Unexpected proposal, decision or historical selection counts')
    if indexed.keys()!=verdicts.keys() or not chosen.keys() <= indexed.keys():
        raise ValueError('Historical provenance sets differ')
    for row in generated:
        expected = lesson('train', int(row['id'].rsplit('-',1)[1]))
        if any(row[key]!=value for key,value in expected.items()):
            raise ValueError(f"Authored scenario differs from the saved source: {row['id']}")
        if row['id'] in chosen and (verdicts[row['id']]!='accepted' or
                any(chosen[row['id']][key]!=value for key,value in row.items())):
            raise ValueError(f"Historical selection differs from the proposal: {row['id']}")
    return generated, verdicts, chosen


def numbers(tokens):
    out = []
    i = 0
    while i < len(tokens):
        result = cardinal(tokens,i)
        if result and result[2]:
            value, stop, _ = result
            out.append(str(value))
            i = stop
        else:
            out.append(tokens[i])
            i += 1
    return out


def fidelity(row):
    text = row.get('text')
    if not text:
        return 'UNVERIFIED_PARAPHRASE', ['missing_realization']
    left = TOKEN.findall(row['seed'].casefold())
    right = TOKEN.findall(text.casefold())
    if left == right:
        return 'VERIFIED_SOURCE', ['same_ordered_occurrences']
    a,b = numbers(left), numbers(right)
    if [t for t in a if t.isdecimal()] != [t for t in b if t.isdecimal()] or a.count('?')!=b.count('?'):
        return 'INVALID', ['changed_quantity_or_dialogue_act']
    identities = {op[role] for op in row['operations'] for role in ('owner','recipient') if role in op}
    if any(a.count(name)!=b.count(name) for name in identities):
        return 'INVALID', ['changed_bound_entity_occurrences']
    notes = []
    if a!=left or b!=right:
        notes.append('015J cardinal equivalence')
    for kind, i,j,k,m in SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
        if kind=='equal':
            continue
        source,target=' '.join(a[i:j]),' '.join(b[k:m])
        proof=REVIEWED.get((source,target))
        if proof and source in ('owns','receives') and not (i and a[i-1] in identities):
            proof=None
        if proof and source in ('initially','left') and not (j<len(a) and a[j]=='?' and m<len(b) and b[m]=='?'):
            proof=None
        if not proof and INFLECTION.get(source)==target and i>=2 and a[i-2]=='1':
            proof='reviewed unit inflection after unchanged count of one'
        if not proof:
            return 'UNVERIFIED_PARAPHRASE', [f'uncovered edit {source!r} to {target!r}']
        notes.append(proof)
    return 'VERIFIED_PARAPHRASE', notes or ['same normalized occurrences']


def reference(row):
    """Offline arithmetic oracle for the independently authored finite inventory scenes."""
    initial, current = {}, {}
    def key(op):
        return op['owner'],op['item'],op.get('attribute')
    def update(op):
        k=key(op)
        if op['op']=='init':
            if k in initial: raise ValueError('Duplicate authored declaration')
            initial[k]=current[k]=op['quantity']
        elif op['op'] in ('add','sub'):
            current[k]+=op['quantity']*(1 if op['op']=='add' else -1)
            if current[k]<0: raise ValueError('Invalid authored transition')
        else:
            raise ValueError(f'Unsupported authored premise {op}')
    for op in row['background']:
        update(op)
    for op in row['operations']:
        if op['op'] not in ('initial','current'):
            update(op)
    goal=row['operations'][-1]
    return (initial if goal['op']=='initial' else current)[key(goal)]


def grounding(core,row):
    trial=core.try_native(row['operations'],row['background'],True)
    trace=core.explore([trial]) if trial.get('plan') else None
    wanted=reference(row)
    native=trial.get('native',{})
    delta=[op for op in row['operations'] if op['op'] not in ('initial','current')]
    if (native.get('status')!='EXECUTED' or native.get('answer')!=wanted or
            trial.get('revised')!=[*row['background'],*delta]):
        return dict(status='FAILED_TARGET',expected=wanted,native=native,trace=trace,issue=trial.get('issue'))
    return dict(status='EXECUTED',answer=wanted,contract='original_frontier_typed',trace=trace)


def plan_corpora():
    from learner091r2 import transferable
    generated, verdicts, chosen = intake()
    b,c,classification=[],[],[]
    for row in generated:
        category, evidence=fidelity(row)
        item=dict(row, category=category, evidence=evidence, previous_verdict=verdicts[row['id']],
                  original_selection=row['id'] in chosen)
        if category in ('VERIFIED_SOURCE','VERIFIED_PARAPHRASE'):
            if not transferable(item):
                item=dict(item,text=row['seed'], surface_for_training='verified_source_transport')
            else:
                item=dict(item,surface_for_training='teacher' if category=='VERIFIED_PARAPHRASE' else 'source')
            c.append(item)
            if row['id'] in chosen:
                b.append(item)
        classification.append(dict(id=row['id'],family=row['family'],category=category,
                                   evidence=evidence,previous_verdict=verdicts[row['id']],
                                   original_selection=row['id'] in chosen))
    if len(b)!=675:
        raise ValueError('Some B lessons failed independent English verification')
    return b,c,classification


def seal_corpus(folder, core, plan, emit, facts):
    output=[]
    for i,row in enumerate(plan,1):
        proof=facts.get(row['id'])
        if proof is None:
            proof=grounding(core,row)
            facts[row['id']]=proof
        if proof['status']!='EXECUTED':
            write(folder/'failed-target.json',dict(id=row['id'],proof=proof))
            raise ValueError(f"Authored target failed native verification: {row['id']}")
        output.append(dict(row,certificate=proof))
        if i==1 or i%64==0 or i==len(plan):
            emit('TARGET_VALIDATION',completed=i,total=len(plan))
    dest=folder/'dataset.json'
    write(dest,output)
    write(folder/'dataset.seal.json',dict(sha256=sha(dest),size=len(output),
              families=dict(Counter(r['family'] for r in output)),
              english=dict(Counter(r['surface_for_training'] for r in output))))
    return output,sha(dest)
