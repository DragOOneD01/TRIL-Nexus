"""Training and evaluation data. Do not import from the candidate runtime."""
import json
from pathlib import Path
import random

import decoder as d
import nexus075r3_semantics as semantics

ROOT=Path(__file__).resolve().parents[1]
HISTORICAL=ROOT/'NEXUS-080-C-R1/exam_080c_v1.jsonl'
LEX={
    'train': ('mara iri theo lara mia orla finn lia ben rui nora ana','red blue yellow green amber white',
              'beads coins pens cups shells apples'),
    'dev': ('kira noel mira sam','teal ivory navy','tiles books peaches'),
    'exam': ('radu zora oren vera niko sven','silver bronze purple black','stamps plums marbles flags'),
}
COMBINATION={'train':(2,10),'dev':(11,14),'exam':(15,24)}


def group(entity,attribute,item,quantity,multiplicity=1):
    return dict(entity=entity,attribute=attribute,item=item,quantity=quantity,multiplicity=multiplicity)


def event(op,target,quantity,previous=None,**kwargs):
    return dict(op=op,target=target,quantity=quantity,after=[] if previous is None else [previous],**kwargs)


def case(groups,events,targets,after=None):
    if after is None:
        after=len(events)
    return dict(groups=groups,events=events,query=dict(targets=targets,after=after))


def historical():
    rows=[json.loads(line) for line in HISTORICAL.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    g,e,c=group,event,case
    fixtures=[
      c([g('shop','red','notebooks',8),g('shop','blue','notebooks',6)],[e('sub',0,3),e('add',1,4,0)],[0,1]),
      c([g('mara','red','beads',9),g('mara','green','beads',7)],[e('sub',1,2),e('add',0,3,0),e('sub',0,4,1)],[0,1]),
      c([g('north','','pears',12),g('south','','pears',7)],[e('move',0,4,destination=1)],[1]),
      c([g('iris','','shells',15),g('tudor','','shells',8)],[e('move',0,5,destination=1),e('sub',1,3,0)],[1]),
      c([g('shelf','small blue','boxes',6),g('shelf','large blue','boxes',5),g('shelf','small yellow','boxes',4)],
        [e('sub',1,2),e('sub',2,1,0)],[0,1]),
      c([g('ada','','cards',14)],[e('sub',0,4),e('add',0,7,0)],[0],1),
      c([g('inventory','','counters',18)],[e('add',0,4),e('sub',0,5,0)],[0]),
      c([g('score','','points',5)],[e('add',0,3),e('mul',0,2,0)],[0]),
      c([g('score','','points',5)],[e('mul',0,2),e('add',0,3,0)],[0]),
      c([g('stack','','blocks',4)],[e('add',0,2),e('mul',0,3,0),e('sub',0,5,1)],[0]),
      c([g('tin','','buttons',13)],[e('add',0,4,guard=dict(left=0,op='>=',threshold=15)),e('sub',0,2,0)],[0]),
      c([g('bin','','markers',16)],[e('add',0,5,guard=dict(left=0,op='>',threshold=14)),e('sub',0,3,0)],[0]),
      c([g('envelope','','tickets',8)],[e('add',0,4),e('sub',0,3,0,guard=dict(left=0,op='>=',threshold=10))],[0]),
      c([g('radu','','marbles',6),g('lina','','marbles',11)],
        [e('move',1,2,destination=0,guard=dict(left=0,op='<',right_slot=1))],[1]),
      c([g('sealed','boxed','pieces',4,3),g('loose','','pieces',2)],[],[0,1]),
      c([g('class','','oranges',6,3)],[e('sub',0,2,multiplicity=3)],[0]),
      c([g('first','','nuts',21)],[e('div',0,3),e('sub',0,2,0)],[0]),
      c([g('first','red','flags',9),g('first','white','flags',11),g('second','white','flags',0)],
        [e('move',1,6,destination=2),e('add',0,3,0)],[0,1]),
      c([g('nora','','tokens',13),g('doru','','tokens',9)],[e('move',1,4,destination=0),e('sub',0,6,0)],[0]),
      c([g('left','copper','coins',8),g('right','silver','coins',12)],[e('sub',1,3)],[0,1]),
      c([g('greenhouse','oak','trees',10),g('greenhouse','ash','trees',6)],
        [e('sub',0,4),e('add',1,3,0)],[0,1]),
      c([g('score','','points',20)],[e('mul',0,2),e('sub',0,6,0),e('add',0,2,1)],[0]),
      c([g('basket','ripe','plums',7),g('basket','unripe','plums',5)],
        [e('sub',0,3),e('add',1,2,0,guard=dict(left=0,op='<',threshold=6))],[0,1]),
      c([g('sorin','red','pencils',12),g('sorin','black','pencils',8)],
        [e('div',1,2),e('sub',0,3,0)],[0,1]),
    ]
    if len(rows)!=len(fixtures):
        raise ValueError('Historical diagnostic length changed')
    return [dict(id=f'historical-{i+1:02}',text=row['question'],plan=plan,
                 expected=row['expected_integer'],family='historical-diagnostic') for i,(row,plan) in enumerate(zip(rows,fixtures))]


class Author:
    """Track training pointer spans at generation, never parse a question."""
    def __init__(self):
        self.parts=[]
        self.pointers={}
        self.size=0

    def add(self,text):
        self.parts.append(text)
        self.size+=len(semantics.words(text))
        return self

    def mark(self,key,value):
        self.pointers[key]=self.size
        return self.add(str(value))

    def text(self):
        return ' '.join(self.parts)


def make(split,stage,idx,axis=None):
    rng=random.Random({'train':823001,'dev':823002,'exam':823003}[split]+stage*100003+idx*17)
    lexical=list(LEX[split])
    if axis in ('entity','attribute','quantity','reversed'):
        lexical=list(LEX['train'])
        if axis=='entity':
            lexical[0]=LEX['exam'][0]
        if axis=='attribute':
            lexical[1]=LEX['exam'][1]
    names,attrs,items=[pool.split() for pool in lexical]
    item=rng.choice(items)
    lo,hi=COMBINATION[split]
    if axis in ('entity','attribute','reversed'):
        lo,hi=COMBINATION['train']
    n=2 if stage>=2 else 1
    used_names=rng.sample(names,n)
    if n==2 and stage>=3 and rng.randrange(2):
        used_names[1]=used_names[0]
    attributes=rng.sample(attrs,n) if stage>=3 else ['']*n
    quantities=[rng.randint(lo,hi) for _ in range(n)]
    groups=[group(used_names[i],attributes[i],item,quantities[i]) for i in range(n)]
    author=Author()
    for i,rec in enumerate(groups):
        if split=='exam':
            author.add('The').mark((i,'item'),item).add('belong to').mark((i,'who'),rec['entity']).add('. Count')
            author.mark((i,'qty'),rec['quantity'])
            if rec['attribute']:
                author.mark((i,'attr'),rec['attribute'])
            author.add(item+'.')
        elif split=='dev':
            author.add('For').mark((i,'who'),rec['entity']).add('the ledger lists').mark((i,'qty'),rec['quantity'])
            if rec['attribute']:
                author.mark((i,'attr'),rec['attribute'])
            author.mark((i,'item'),item).add('.')
        else:
            author.mark((i,'who'),rec['entity']).add(rng.choice(('has','owns','holds'))).mark((i,'qty'),rec['quantity'])
            if rec['attribute']:
                author.mark((i,'attr'),rec['attribute'])
            author.mark((i,'item'),item).add('.')
    events=[]
    count=0 if stage<5 else 1 if stage==5 else 2
    for j in range(count):
        target=rng.randrange(n)
        op=rng.choice(('add','sub'))
        value=rng.randint(1, max(1,min(4,lo//2)))
        events.append(event(op,target,value,j-1 if j else None))
    for j in (reversed(range(count)) if axis=='reversed' else range(count)):
        target,op,value=(events[j][k] for k in ('target','op','quantity'))
        rec=groups[target]
        def object_words():
            return (rec['attribute']+' ' if rec['attribute'] else '')+item
        if axis=='reversed':
            author.add(('The first change was' if j==0 else 'The second change was')+
                       (' a delivery of' if op=='add' else ' a removal of')).mark(('event',j),value)
            author.add(object_words()+' for '+rec['entity']+'.')
        elif split=='exam':
            author.add('The stock of '+object_words()+' for '+rec['entity']+
                       (' grows by' if op=='add' else ' shrinks by')).mark(('event',j),value).add('.')
        elif split=='dev':
            author.add('Record '+('a delivery of' if op=='add' else 'a removal of')).mark(('event',j),value)
            author.add(object_words()+(' for ' if op=='add' else ' from ')+rec['entity']+'.')
        else:
            author.add(rec['entity']+(' receives' if op=='add' else ' loses')).mark(('event',j),value)
            author.add(object_words()+'.')
    target=rng.randrange(n)
    total=stage<7 or rng.randrange(2)==0
    if total:
        author.add({'train':'How many altogether now?', 'dev':'What is the combined count?',
                    'exam':'Give the final stock count across those groups.'}[split])
    else:
        rec=groups[target]
        author.add({'train':'How many remain for ', 'dev':'Report the remaining holding of ',
                    'exam':'Give the balance associated with '}[split]+
                   rec['entity']+' '+rec['attribute']+' '+item+'?')
    encoded=[]
    for i in range(n):
        encoded += [d.G,d.OFFSET+author.pointers[i,'who'],
                    d.OFFSET+author.pointers[i,'attr'] if attributes[i] else d.NONE,
                    d.OFFSET+author.pointers[i,'item'],d.OFFSET+author.pointers[i,'qty']]
    for j,rec in enumerate(events):
        encoded += [d.E,d.ADD if rec['op']=='add' else d.SUB,d.R0+rec['target'],d.OFFSET+author.pointers['event',j]]
    encoded += [d.Q,d.ALL if total else d.R0+target,d.END]
    return dict(id=f'{split}-{axis or "joint"}-{stage}-{idx}',text=author.text(),plan=case(groups,events,list(range(n)) if total else [target]),
                code=encoded,family=axis or split+'-joint-structure-'+str(stage))


def split(which,stage,size):
    return [make(which,stage,i) for i in range(size)]


def held_out():
    cases=split('exam',8,20)
    cases.extend(make('exam',8,60+i,axis) for axis in ('entity','attribute','quantity','reversed') for i in range(8))
    for i,name in enumerate(('sena','cora','davi','lumi')):
        cases.append(dict(id=f'uncertainty-{i}',text=f'{name} has some reeds. She takes one away. How many are left?',
                          expected=None,family='insufficient'))
        cases.append(dict(id=f'contradiction-{i}',text=f'{name} has 16 ochre rings and has exactly 19 ochre rings at the same instant. How many does {name} have?',
                          expected=None,family='contradiction'))
    return cases

