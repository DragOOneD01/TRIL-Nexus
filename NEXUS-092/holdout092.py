"""Independently authored synthetic probes. Never imported by the optimizer."""

import random

from lessons091r2 import op
from curriculum092 import normalize, ROOT
from corpus091r3 import load, rows


NAMES = {
    'dev': ('Adella','Freylen','Ismir','Laelia','Nozea','Varelo'),
    'exam': ('Breneth','Caldara','Dravik','Elynd','Iveren','Othala','Pryne','Rhasel'),
}
ITEMS = {
    'dev': ('vases','lanterns','coasters','lids','crates','plates'),
    'exam': ('badges','candles','envelopes','folding-fans','gamepieces','markers','pebbles','towels'),
}
FAMILIES = ('declaration','transition','two','extended','objective','context')


def authored(split,index):
    rng=random.Random((920117 if split=='dev' else 929153)+index)
    owner,other,third=rng.sample(NAMES[split],3)
    item,side=rng.sample(ITEMS[split],2)
    color,alternate=rng.sample(('red','green','yellow','blue'),2)
    n,m=rng.sample(range(11,63),2)
    qty=rng.randint(2,7)
    family=FAMILIES[index%len(FAMILIES)]
    start=op('init',owner,item,color,n)
    second=op('init',other,side,alternate,m)
    third_op=op('init',third,item,alternate,n) # shared quantity on two independent scopes
    change='add' if (index//6)%2 else 'sub'
    update=op(change,owner,item,color,qty)
    when='current' if (index//12)%2 else 'initial'
    goal=op(when,owner,item,color)
    if split=='dev':
        first=f'{owner} has {n} {color} {item}.'
        other_fact=f'{other} owns {m} {alternate} {side}.'
        third_fact=f'{third} has {n} {alternate} {item}.'
        event=f'{owner} {"gets" if change=="add" else "loses"} {qty} {color} {item}.'
        question=(f'How many {color} {item} does {owner} have left?' if when=='current' else
                  f'How many {color} {item} did {owner} have initially?')
    else:
        first=f'{owner} keeps {n} {color} {item} in stock.'
        other_fact=f'In storage, {other} has {m} {alternate} {side}.'
        third_fact=f'{third} holds {n} {alternate} {item}.'
        event=(f'{owner} receives {qty} more {color} {item}.' if change=='add' else
               f'{owner} takes {qty} {color} {item} out of their stock.')
        question=(f'How many {color} {item} remain with {owner} now?' if when=='current' else
                  f'How many {color} {item} did {owner} start with?')
    background=[]
    extra={}
    if family=='declaration':
        text,ops=first,[start]
    elif family=='transition':
        text,ops,background=event,[update],[start]
    elif family=='two':
        variant=(index//6)%6
        if variant==0:
            text,ops=' '.join((other_fact,first)),[second,start]
        elif variant==1:
            independent=op('init',owner,item,alternate,m)
            extra_fact=f'{owner} {"has" if split=="dev" else "holds"} {m} {alternate} {item}.'
            text,ops=' '.join((first,extra_fact)),[start,independent]
        elif variant in (2,3):
            change='add' if variant==2 else 'sub'
            verb=('gets' if change=='add' else 'loses') if split=='dev' else ('receives' if change=='add' else 'uses')
            extra_fact=f'{owner} {verb} {qty} {color} {item}.'
            text,ops=' '.join((first,extra_fact)),[start,op(change,owner,item,color,qty)]
        else:
            earlier,later=('add','sub') if variant==4 else ('sub','add')
            verbs=dict(add='gets',sub='loses') if split=='dev' else dict(add='receives',sub='uses')
            text=f'{owner} {verbs[earlier]} {qty} {color} {item}. {owner} {verbs[later]} {qty+1} {color} {item}.'
            ops,background=[op(earlier,owner,item,color,qty),op(later,owner,item,color,qty+1)],[start]
    elif family=='extended':
        text,ops=' '.join((third_fact,other_fact,first,event)),[third_op,second,start,update]
        if split=='exam':
            follow_up=f'{other} sees {qty} {alternate} {side} removed from their stock.'
            text+=' '+follow_up
            ops.append(op('sub',other,side,alternate,qty))
    elif family=='objective':
        text,ops=' '.join((other_fact,first,event,question)),[second,start,update,goal]
    else:
        # Independently authored two-turn reference, with a single salient antecedent.
        if split=='dev':
            follow=(f'How many {color} {item} did that person have initially?' if when=='initial' else
                    f'How many {color} {item} does that person have?')
        else:
            follow=(f'What was that person\'s starting count of {color} {item}?' if when=='initial' else
                    f'How many {color} {item} are left with that person?')
        prefix=first
        background=[start]
        if (index//24)%2:
            prefix+=' | '+event
            background.append(update)
        text,ops=prefix+' | '+follow,[goal]
        extra=dict(prior_text=prefix,turn_text=follow)
    return dict(id=f'092-{split}-{index:03}',text=text,seed=text,operations=ops,background=background,
                family=family,provenance='independently authored synthetic inventory experiment',**extra)


def partition():
    exposed=set()
    pilot=ROOT/'NEXUS-091R2/runs/pilot-v1/teacher-output.jsonl'
    for row in rows(pilot):
        exposed.update(normalize(row.get(key) or '') for key in ('text','seed'))
    latest=ROOT/'NEXUS-091R4/runs/pilot-v1-cold'
    for row in load(latest/'route-historical.json'):
        # Historical route receipts carry IDs rather than input text.
        index=int(row['id'].rsplit('-',1)[1])
        from lessons091r2 import lesson
        exposed.add(normalize(lesson('exam',index)['seed']))
    for row in load(latest/'A-detailed.json')['cases']:
        exposed.add(normalize(row['text']))
    dev=[authored('dev',i) for i in range(72)]
    exam=[authored('exam',i) for i in range(144)]
    a={normalize(r['text']) for r in dev}
    b={normalize(r['text']) for r in exam}
    if len(a)!=len(dev) or len(b)!=len(exam) or (a|b)&exposed or a&b:
        raise ValueError('Synthetic holdout overlaps an exposed surface or itself')
    return dev,exam
