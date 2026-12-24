"""Versioned examination authoring. Training never imports or samples the exam cohort."""
import random

from curriculum081 import examples, render
from examiner081 import edition as historical_edition

NEW_FORMS = {
    'stock_pos': ('{1} in {0} possession number {2}', 'As for {1} , {0} has {2} of them'),
    'stock_neg': ('{0} inventory of {1} does not number {2}', 'The number of {1} that {0} holds is not {2}'),
    'edge_pos': ('With {2} as reference , {0} is {1}', 'The diagram shows {0} {1} {2}'),
    'edge_neg': ('In relation to {2} , {0} is not {1}', 'It is false that {0} is {1} {2}'),
    'identity_pos': ('The category for {0} is {1}', '{0} is listed under {1}'),
    'identity_neg': ('The role of {0} is not {1}', '{0} is excluded from class {1}'),
    'count': ('Give {0} inventory count for {1}', 'What total of {1} is held by {0}'),
    'unknown': ('The facts supplied do not determine the answer', 'The outcome cannot be established'),
}
FAMILIES = ('entity','quantity','item','negation','identity','negative-identity',
            'direction','negative-edge','relation-kind','argument-role',
            'multiple','multiple-3','query-with-observation','explicit-uncertainty')
ATOMIC = FAMILIES[:10]


def fresh_text(graph, variant):
    lines=[]
    for frame in graph:
        tag=frame[0][1:]
        polarized=tag in ('stock','edge','identity')
        key=tag+('_pos' if frame[-1] else '_neg') if polarized else tag
        values=frame[1:-1] if polarized else frame[1:]
        lines.append(NEW_FORMS[key][variant].format(*values)+(' ?' if tag=='count' else ' .'))
    return ' '.join(lines)


def fresh_exam():
    rng=random.Random(812021)
    names='Zorin Maela Vireo Astra Niven Nuala Tovan Ilyan Odel Kestrel Nessa Taran'.split()
    items='anchors spools prisms clips cables tickets lanterns pegs tags crates ropes'.split()
    rows=[]
    seen=set()
    for i in range(84):
        a,b,c=rng.sample(names,3)
        item,other=rng.sample(items,2)
        q,t=rng.sample(range(130,230),2)
        rel,alt=rng.sample(['above','behind','before'],2)
        classification=rng.choice(['pilot','artist','teacher','baker'])
        stock=('@stock',a,item,q,True)
        edge=('@edge',a,rel,b,True)
        ident=('@identity',a,classification,True)
        family=FAMILIES[i%len(FAMILIES)]
        observation=[]
        result=[]
        choices={
            'entity':([stock],[('@stock',b,item,q,True)]),
            'quantity':([stock],[('@stock',a,item,t,True)]),
            'item':([stock],[('@stock',a,other,q,True)]),
            'negation':([(*stock[:-1],False)],[stock]),
            'identity':([ident],[('@identity',b,classification,True)]),
            'negative-identity':([(*ident[:-1],False)],[ident]),
            'direction':([edge],[('@edge',b,rel,a,True)]),
            'negative-edge':([(*edge[:-1],False)],[edge]),
            'relation-kind':([edge],[('@edge',a,alt,b,True)]),
            'argument-role':([edge],[('@edge',a,rel,c,True)]),
            'multiple':([stock,('@stock',b,item,t,True)],[stock,('@stock',b,item,q,True)]),
            'multiple-3':([edge,ident,stock],[edge,ident,(*stock[:-1],False)]),
            'query-with-observation':([('@count',a,item)],[('@count',b,item)]),
            'explicit-uncertainty':([('@unknown',)],[stock]),
        }
        graph,negative=choices[family]
        if family=='query-with-observation':
            observation=[stock]
            result=[('@value',a,item,q)]
        variant=(i//len(FAMILIES))%2
        text=fresh_text(graph,variant)
        paraphrase=fresh_text(graph,1-variant)
        distractor=fresh_text(negative,variant)
        if family=='explicit-uncertainty':
            case=f'For case {230+i//len(FAMILIES)} , '
            text=case+text[0].lower()+text[1:]
            paraphrase=case+paraphrase[0].lower()+paraphrase[1:]
        if text in seen:
            raise RuntimeError(f'Duplicate generated examination input {text!r}')
        seen.add(text)
        rows.append(dict(id=f'new-{i:04d}',family=family,form='R2-'+str(variant),graph=graph,negative=negative,
                         text=text,paraphrase=paraphrase,distractor=distractor,public=observation,result=result))
    return rows


def edition(cohort, independent=None):
    if cohort=='historical':
        return historical_edition()
    if cohort=='synthetic':
        return fresh_exam()
    if independent is None or not independent.is_file():
        raise ValueError('The human cohort requires an existing owner-supplied JSONL')
    rows=[row for row in historical_edition(independent) if row['id'].startswith('human-')]
    if not rows:
        raise ValueError('The independent exam has no human-authored rows')
    return rows


def dev_rows():
    rows=examples('dev',24)
    for row in rows:
        row['paraphrase']=render(row['graph'],2)
    return rows


def geometry_cases():
    cases=[]
    for i,(owner,target,other,item) in enumerate((
        ('Uma','Vera','Walt','folders'),('Xena','Yara','Zed','shells'),
        ('Walt','Uma','Yara','bolts'),('Vera','Xena','Zed','bags'),
    )):
        qty=66+i
        stock=('@stock',owner,item,qty,True)
        edge=('@edge',owner,'above',target,True)
        pairs={
            'identity':(stock,('@stock',other,item,qty,True)),
            'object':(stock,('@stock',owner,'pens',qty,True)),
            'quantity':(stock,('@stock',owner,item,qty+1,True)),
            'negation':(stock,(*stock[:-1],False)),
            'direction':(edge,('@edge',target,'above',owner,True)),
            'argument-role':(edge,('@edge',owner,'above',other,True)),
            'relation-kind':(edge,('@edge',owner,'behind',target,True)),
        }
        for axis,(positive,negative) in pairs.items():
            cases.append(dict(id=f'geometry-{i}-{axis}',axis=axis,graph=[positive],negative=[negative],
                              text=render([positive],0),paraphrase=render([positive],2),
                              distractor=render([negative],0)))
    return cases
