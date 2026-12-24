"""Offline corpus custody and independent controlled English evaluation material."""

from collections import Counter
from pathlib import Path
import random

from corpus091r3 import grounding, load, sha, write, rows, PILOT
from curriculum092 import normalize, pattern
from learner091r2 import transferable
from lessons091r2 import op
from sampler092r1 import FAMILIES, competency, historical_exposure


ROOT=Path(__file__).resolve().parents[1]
LEGACY=ROOT/'NEXUS-092/runs/pilot-v1'
OLD_PREP=ROOT/'NEXUS-092/runs/phase-a-v1/prepared'
PARENT=LEGACY/'B/step-2048.pt'
PARENT_SHA='21478e5f42963679d1e4c6473f8a983e5cd0e81dbad92e90d185417bfd2996e2'
CORPUS_SHA='e6f2507982f26d68513300ba48803a51a9853e2bc43907a4b2ffef6d9cf6cd53'
GROUPS=('declaration','transition','two','extended','objective','context')
FACTORS=('familiar_recombined','grammar','entity','attribute','quantity','joint')


def legacy_corpus():
    p=OLD_PREP/'curriculum.json'
    if sha(p)!=CORPUS_SHA or load(OLD_PREP/'curriculum-manifest.json')['sha256']!=CORPUS_SHA:
        raise ValueError(f'Protected 092 curriculum differs: {p}')
    data=load(p)
    if len(data['original'])!=2014 or len(data['mechanical'])!=1653 or any(
        row['certificate']['status']!='EXECUTED' for row in [*data['original'],*data['mechanical']]
    ):
        raise ValueError('Historical verified curriculum inventory changed')
    return data


def case(split,index,owners,items,seen_quantities):
    rng=random.Random((926321 if split=='dev' else 927521)+index)
    family=GROUPS[index%6]
    variant=(index//6)%24
    factor=FACTORS[variant%6]
    fresh=('Auneth','Bolliren','Cendrev','Dovrine','Evenlo','Farlas') if split=='dev' else (
        'Galdrene','Hesvian','Istrenne','Juvair','Keldrin','Larvane','Mervinor','Norleth')
    names=fresh if factor in ('entity','joint') else owners
    a,b,c=rng.sample(names,3)
    item,other=rng.sample(items,2)
    color,alt=rng.sample(('orange','violet','purple','pink') if factor in ('attribute','joint')
                         else ('blue','yellow','green','red'),2)
    n,m=rng.sample(range(21,46) if factor not in ('quantity','joint') else
                   [q for q in range(90,194) if q not in seen_quantities],2)
    qty=rng.randint(2,7)
    sign='add' if (variant//6+index)%2==0 else 'sub'
    grammar=factor in ('grammar','joint')
    begin='initial' if (variant//6+variant)%2 else 'current'
    first=op('init',a,item,color,n)
    second=op('init',b,other,alt,m)
    third=op('init',c,item,alt,n)
    change=op(sign,a,item,color,qty)
    goal=op(begin,a,item,color)

    def declare(owner,amount,attr,noun,ordinal=0):
        if grammar:
            return (f'In {owner}’s collection there are {amount} {attr} {noun}.' if ordinal%2==0 else
                    f'The {amount} {attr} {noun} belong to {owner}.')
        return f'{owner} {"has" if ordinal%2 else "owns"} {amount} {attr} {noun}.'

    def transition(owner,amount,attr,noun,action):
        if grammar:
            return (f'{owner} acquires {amount} more {attr} {noun}.' if action=='add' else
                    f'{owner} parts with {amount} of their {attr} {noun}.')
        return f'{owner} {"gets" if action=="add" else "loses"} {amount} {attr} {noun}.'

    x=declare(a,n,color,item)
    y=declare(b,m,alt,other,1)
    z=declare(c,n,alt,item)
    step=transition(a,qty,color,item,sign)
    question=(f'How many {color} {item} does {a} have left?' if begin=='current' else
              f'How many {color} {item} did {a} have initially?')
    if grammar:
        question=(f'Of the {color} {item}, how many does {a} still own?' if begin=='current' else
                  f'Of the {color} {item}, how many did {a} start with?')
        x=f'There are {n} {color} {item} in the collection of {a}.'
        z=f'There are {n} {alt} {item} in the collection of {c}.'
    bg=[]
    extra={}
    if family=='declaration':
        text,ops=x,[first]
    elif family=='transition':
        text,ops,bg=step,[change],[first]
    elif family=='two':
        order=(variant+variant//6)%6
        if order in (0,1):
            owner=a if order else b
            independent=op('init',owner,item,alt,m)
            text,ops=x+' '+declare(owner,m,alt,item,1),[first,independent]
        elif order in (2,3):
            mode='add' if order==2 else 'sub'
            text,ops=x+' '+transition(a,qty,color,item,mode),[first,op(mode,a,item,color,qty)]
        else:
            mode,other_mode=('add','sub') if order==4 else ('sub','add')
            text=' '.join((transition(a,qty,color,item,mode),transition(a,qty+1,color,item,other_mode)))
            ops,bg=[op(mode,a,item,color,qty),op(other_mode,a,item,color,qty+1)],[first]
    elif family=='extended':
        tail=transition(b,qty+1,alt,other,'sub')
        if split=='dev':
            text,ops=' '.join((y,x,step)),[second,first,change]
        else:
            text,ops=' '.join((z,x,y,step,tail)),[third,first,second,change,op('sub',b,other,alt,qty+1)]
    elif family=='objective':
        text,ops=' '.join((x,step,question)),[first,change,goal]
        if split=='exam':
            text,ops=y+' '+text,[second,*ops]
    else:
        follow=(f'How many {color} {item} does this person still own?' if begin=='current' else
                f'How many {color} {item} did this person start with?')
        if grammar:
            follow=(f'What was the starting count of {color} {item} for that owner?' if begin=='initial' else
                    f'What is the remaining number of {color} {item} for that owner?')
        prior=[x] if variant%2 else [x,step]
        bg=[first] if variant%2 else [first,change]
        text,ops=' | '.join([*prior,follow]),[goal]
        extra=dict(turn_text=follow,prior_text=' | '.join(prior),prior_turns=prior)
    return dict(id=f'092r1-{split}-{index:03}',text=text,seed=text,family=family,factor=factor,
                operations=ops,background=bg,provenance='New controlled English constructed offline',**extra)


def prepare(core, folder, emit):
    folder.mkdir()
    data=legacy_corpus()
    corpus=[*data['original'],*data['mechanical']]
    owners=sorted({op['owner'].capitalize() for row in corpus for op in row['operations']})
    items=sorted({op['item'] for row in corpus for op in row['operations']})
    known_qty={op.get('quantity') for row in corpus for op in row['operations']}
    exposed={normalize(row['text']) for row in corpus}
    for path in (OLD_PREP/'development.json',OLD_PREP/'exam.json'):
        exposed.update(normalize(row['text']) for row in load(path))
    for row in rows(PILOT/'teacher-output.jsonl'):
        exposed.update(normalize(row.get(key) or '') for key in ('text','seed'))
    from evaluate091r4 import holdout
    old_exam,_=holdout()
    exposed.update(normalize(row['seed']) for row in old_exam)
    excluded=0
    sets={}
    for split,count in (('dev',72),('exam',144)):
        selected=[]
        for i in range(count):
            cue=case(split,i,owners,items,known_qty)
            for attempt in range(30):
                cue=case(split,i+144*attempt,owners,items,known_qty)
                if normalize(cue['text']) not in exposed:
                    break
                excluded+=1
            else:
                raise ValueError(f'Distinct surface unavailable for {split}:{i}')
            cue['id']=f'092r1-{split}-{i:03}'
            if not transferable(cue):
                raise ValueError(f'Unrepresentable diagnostic target: {cue}')
            proof=grounding(core,cue)
            if proof['status']!='EXECUTED':
                raise ValueError(f'Native reference failed: {cue["id"]}: {proof}')
            exposed.add(normalize(cue['text']))
            selected.append(cue)
        name='development' if split=='dev' else 'exam'
        path=folder/f'{name}.json'
        write(path,selected)
        sets[name]=dict(sha256=sha(path),families=dict(Counter(r['family'] for r in selected)),
                        factors=dict(Counter(r['factor'] for r in selected)),
                        held_sequences=sorted({pattern(r) for r in selected}-{pattern(r) for r in corpus}))
    exposure=historical_exposure(data,load(LEGACY/'progression.json'),load(LEGACY/'training.json'))
    write(folder/'historical-exposure.json',exposure)
    counts=Counter(competency(row) for row in corpus)
    write(folder/'seal.json',dict(partitions=sets, corpus=CORPUS_SHA, corpus_families=dict(counts),
                                 historical_exclusions=excluded, literal_overlap=0,
                                 families_without_material=sorted(set(FAMILIES)-set(counts)),
                                 independent_human='UNAVAILABLE'))
    emit('PREPARED',partitions=sets, corpus_families=dict(counts))
