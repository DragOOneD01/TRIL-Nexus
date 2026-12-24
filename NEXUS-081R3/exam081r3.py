"""Independent synthetic cohort authoring and reader for pre-sealed exams."""
import hashlib
import json
from pathlib import Path
import random

from curriculum081r2 import edition as previous_edition

HERE=Path(__file__).resolve().parent
SURFACES={
    'stock_pos': ('{2} {1} are accounted for in {0} stock','Consider {0} stock of {1} : its count is {2}'),
    'stock_neg': ('{2} is an incorrect count for {0} stock of {1}','The stock of {1} held by {0} is a quantity other than {2}'),
    'edge_pos': ('The location {1} {2} is occupied by {0}','On the diagram you find {0} {1} {2}'),
    'edge_neg': ('You will not find {0} {1} {2}','The diagram rules out a position {1} {2} for {0}'),
    'identity_pos': ('In the register , {0} entry reads {1}','The register identifies {0} as {1}'),
    'identity_neg': ('The register excludes {1} as a classification for {0}','According to the register , {0} is outside class {1}'),
    'count': ('Report the size of {0} stock of {1}','What count belongs in the {1} inventory entry for {0}'),
    'unknown': ('This question remains open on the information at hand','The available facts are inconclusive'),
}


def realize(graph, variant):
    pieces=[]
    for frame in graph:
        tag=frame[0][1:]
        polarized=tag in ('stock','edge','identity')
        key=tag+('_pos' if frame[-1] else '_neg') if polarized else tag
        values=frame[1:-1] if polarized else frame[1:]
        pieces.append(SURFACES[key][variant].format(*values)+(' ?' if tag=='count' else ' .'))
    return ' '.join(pieces)


def fresh():
    rng=random.Random(813030)
    names='Zafira Edrin Arwen Perin Sylva Omero Tanis Neris Talya Irwin Rowen Mabyn'.split()
    items='hinges wicks tiles kettles nails brushes gauges whistles rectangles staples globes'.split()
    axes=('entity','quantity','item','negation','identity','negative-identity','direction','negative-edge',
          'relation-kind','argument-role','multiple','multiple-3','query-with-observation','explicit-uncertainty')
    rows=[]
    for i in range(84):
        a,b,c=rng.sample(names,3)
        item,j=rng.sample(items,2)
        qty,other=rng.sample(range(176,249),2)
        rel,alt=rng.sample(['above','behind','before'],2)
        kind=rng.choice(['pilot','artist','teacher','baker'])
        stock=('@stock',a,item,qty,True)
        edge=('@edge',a,rel,b,True)
        ident=('@identity',a,kind,True)
        twin=('@stock',b,item,qty,True)
        graph,negative= {
            'entity':([stock],[twin]), 'quantity':([stock],[('@stock',a,item,other,True)]),
            'item':([stock],[('@stock',a,j,qty,True)]), 'negation':([(*stock[:-1],False)],[stock]),
            'identity':([ident],[('@identity',b,kind,True)]), 'negative-identity':([(*ident[:-1],False)],[ident]),
            'direction':([edge],[('@edge',b,rel,a,True)]), 'negative-edge':([(*edge[:-1],False)],[edge]),
            'relation-kind':([edge],[('@edge',a,alt,b,True)]), 'argument-role':([edge],[('@edge',a,rel,c,True)]),
            'multiple':([stock,twin],[stock,('@stock',b,item,other,True)]),
            'multiple-3':([edge,('@edge',b,alt,c,True),ident],[edge,('@edge',c,alt,b,True),ident]),
            'query-with-observation':([('@count',a,item)],[('@count',b,item)]),
            'explicit-uncertainty':([('@unknown',)],[stock]),
        }[family:=axes[i%len(axes)]]
        variant=(i//len(axes))%2
        text,para,wrong=realize(graph,variant),realize(graph,1-variant),realize(negative,variant)
        if family=='explicit-uncertainty':
            label=f'Case {i+300} : '
            text,para=label+text,label+para
        given=[stock] if family=='query-with-observation' else []
        result=[('@value',a,item,qty)] if given else []
        rows.append(dict(id=f'r3-{i:04d}',family=family,form='R3-'+str(variant),graph=graph,negative=negative,
                         text=text,paraphrase=para,distractor=wrong,public=given,result=result))
    first=('@stock','Zafira','tiles',191,True)
    second=('@stock','Zafira','tiles',205,True)
    rows.extend((
        dict(id='r3-ambiguous', family='ambiguous', form='R3-unsupported',
             text='Neris saw Talya holding the gauge with one lens.',
             paraphrase='It is unclear who used the lens.',
             distractor='Neris can confirm that Talya owns a gauge.',
             graph=[('@unknown',)],public=[],result=[]),
        dict(id='r3-conflict', family='contradictory', form='R3-unsupported',
             text='Two reports give Zafira tile totals of 191 and 205 . How many tiles does Zafira have ?',
             paraphrase='One report says 191 tiles for Zafira . Another says 205 . Give the count .',
             distractor='Both reports give Zafira a total of 191 tiles .',
             graph=[first,second,('@count','Zafira','tiles')],public=[first,second],result=[]),
    ))
    return rows


def edition(cohort, independent=None):
    if cohort!='synthetic':
        return previous_edition(cohort,independent)
    artifact=HERE/'sealed_synthetic.json'
    manifest=json.loads((HERE/'independent_exam_manifest.json').read_bytes())
    blob=artifact.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=manifest['synthetic_sha256']:
        raise ValueError('Synthetic exam seal does not match')
    return json.loads(blob)
