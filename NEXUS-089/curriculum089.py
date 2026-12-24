"""Reproducible, educational-only construction and occurrence annotation generator."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from collections import Counter


WORDS = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|-?\d+(?:\.\d+)?%?|[.,?!:;()\-/]")
MARKED = re.compile(r"\{([a-z0-9]+)\|([^}]+)\}|"+WORDS.pattern)
COLORS = ('red','green','gold','purple','blue','white','gray','orange')
ITEMS = ('boxes','lamps','books','bottles','stones','cups','rings','bags')
NAMES = (('Bram','Cora','Darin','Enid','Faron','Galen','Hollis','Ivor','Jessa','Kelan','Lina','Maren'),
         ('Nella','Orin','Pavel','Quin','Rhea','Soren','Talia','Ulric'),
         ('Vera','Wren','Xenia','Yara','Zora','Ashby','Bex','Cleo','Dover','Elara'))
COUNTS = ((32,48,48),(8,12,12),(8,12,12))
SPLITS = ('study','dev','exam')


def canonical_json(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'))


def annotate(text,types):
    tokens,nodes=[],[]
    for m in MARKED.finditer(text):
        if m[1]:
            value=m[2]
            nodes.append(dict(id=m[1],position=len(tokens),kind=types[m[1]]))
            if WORDS.findall(value)!=[value]:
                raise ValueError(f'Expected an atomic token: {value}')
        else:
            value=m[0]
        tokens.append(value)
    raw=re.sub(r'\{[a-z0-9]+\|([^}]+)\}',r'\1',text)
    if WORDS.findall(raw)!=tokens or len(tokens)>40 or len({n['id'] for n in nodes})!=len(nodes):
        raise ValueError(f'Occurrence annotation mismatch: {raw}')
    return raw,tokens,nodes


def marker(key,value):
    return '{'+key+'|'+str(value)+'}'


def realize_item(form,lane,values,permutation):
    object_word=values[lane]
    color_id,quantity_id=permutation[lane]
    obj,num,color=marker(lane,object_word),marker(quantity_id,values[quantity_id]),marker(color_id,values[color_id])
    return (f'{num} {color} {obj}',f'{num} {obj} that are {color}',f'{color} {obj}, {num} in count')[form]


def scene(split,stage,group,rng):
    domain=('atomic' if stage=='A' else
            ('route' if group%2==0 else 'inventory') if stage=='B' else
            ('transfer' if group%4==0 else 'route' if group%4==1 else 'inventory'))
    axis='study' if split==0 else 'development-crossed'
    if split==2:
        axes=('unseen-entities','unseen-attribute-object','unseen-quantities','unseen-combination')
        axis=axes[group%4]
        if domain=='route' and axis not in ('unseen-entities','unseen-combination'):
            axis='unseen-entities' if group%3 else 'unseen-combination'
    names=NAMES[split if split<2 or axis=='unseen-entities' else 0]
    people=rng.sample(names,3)
    item=rng.randrange(8)
    band=split if split<2 or axis=='unseen-attribute-object' else 0
    offset=rng.choice(((0,1,2,3),(4,5),(6,7))[band])
    second=item if group%2 or group%4==0 else (item+4)%8
    color=(item+offset)%8
    allowed=((0,1,2,3),(4,5),(6,7))[band]
    other_color=rng.choice([(second+k)%8 for k in allowed if (second+k)%8!=color])
    lo=(2,35,69)[split if split<2 or axis=='unseen-quantities' else 0]
    n,m=rng.sample(range(lo,lo+28),2)
    values=dict(e0=people[0],e1=people[1],e2=people[2],e3=people[1],
                i0=ITEMS[item],i1=ITEMS[second],a0=COLORS[color],a1=COLORS[other_color],n0=n,n1=m)
    types={k:{'e':'entity','i':'item','a':'attribute','n':'quantity'}[k[0]] for k in values}
    relation='owns' if group%4<2 else 'contains'
    return dict(values=values,types=types,domain=domain,relation=relation,group=group,split=split,axis=axis)


def render(spec,form,contrast):
    v=spec['values']; domain=spec['domain']; group=spec['group']; split=spec['split']
    ent=lambda lane:marker(lane,v[lane])
    # Each semantic scene and foil uses both forms. The held partition
    # recombines realization order and item modifier order.
    recombined=spec['axis'] in ('development-crossed','unseen-combination')
    inner=1-form if recombined else (2 if group%3==0 else form)
    swapped= [('a0','n1'),('a1','n0')] if contrast else [('a0','n0'),('a1','n1')]
    if contrast and group%2:
        swapped=[('a1','n0'),('a0','n1')]
    permutation=dict(zip(('i0','i1'),swapped))
    edges=[(kind,source,dest) for dest in permutation for kind,source in
           zip(('attribute','quantity'),permutation[dest])]
    order=('i0','i1') if form%2==0 else ('i1','i0')
    phrase=lambda key:realize_item(inner,key,v,permutation)
    if domain=='atomic':
        return f"For {ent('e0')}: {phrase(order[0])} and {phrase(order[1])}.",edges
    if domain=='route':
        pairs=[('e0','e1'),('e3','e2')]
        if contrast:
            pairs=[(b,a) for a,b in pairs]
        arranged=list(reversed(pairs)) if bool(form%2)!=recombined else pairs
        if form%2:
            text=' '.join(f'{ent(b)} is supplied by {ent(a)}.' for a,b in arranged)
        else:
            text=' '.join(f'{ent(a)} leads to {ent(b)}.' for a,b in arranged)
        return text,[('route',a,b) for a,b in pairs]
    if domain=='transfer':
        a,b=('e1','e0') if contrast else ('e0','e1')
        # A transfer alone has no starting inventory. Ground the event, then abstain on execution.
        item=realize_item(inner,'i0',v,{'i0':('a0','n0')})
        text=f'{ent(a)} gives {ent(b)} {item}.' if form%2==0 else f'{ent(b)} receives {item} from {ent(a)}.'
        return text,[('attribute','a0','i0'),('quantity','n0','i0'),
                     ('transfer_source',a,'i0'),('transfer_destination',b,'i0')]
    relation=spec['relation']
    owners={'i0':'e0','i1':'e1'} if not (contrast and group%2) else {'i0':'e1','i1':'e0'}
    lines=[]
    for obj in order:
        owner=ent(owners[obj]); blob=phrase(obj)
        if relation=='owns':
            lines.append(f'{owner} owns {blob}.' if form%2==0 else f'{blob} belong to {owner}.')
        else:
            lines.append(f'{owner} contains {blob}.' if form%2==0 else f'There are {blob} in {owner}.')
    return ' '.join(lines),edges+[(relation,owners[obj],obj) for obj in order]


def reference_behavior(spec,edges):
    v=spec['values'];domain=spec['domain']
    if domain=='route':
        pairs={(v[a].casefold(),v[b].casefold()) for _,a,b in edges}
        names=sorted({n for pair in pairs for n in pair})
        requested=((names[0],names[-1]),(names[-1],names[0]))
        output=[]
        for a,b in requested:
            d=1 if (a,b) in pairs else 2 if any((a,m) in pairs and (m,b) in pairs for m in names) else None
            output.append(dict(source=a,destination=b,status='ANSWER' if d else 'UNREACHABLE',distance=d))
        return dict(kind='route',results=output)
    if domain!='inventory':
        return None
    attributes={b:v[a] for kind,a,b in edges if kind=='attribute'}
    amounts={b:v[a] for kind,a,b in edges if kind=='quantity'}
    inventory=sorted([v[a].casefold(),attributes[b],v[b],amounts[b]]
                     for kind,a,b in edges if kind in ('owns','contains'))
    return dict(kind='inventory',inventory=inventory,total=sum(x[-1] for x in inventory))


def partition(split,blocked=()):
    rng=random.Random(89013+split*101)
    result,seen=[],set(blocked)
    for stage,count in zip('ABC',COUNTS[split]):
        for group in range(count):
            name=f'{SPLITS[split]}-{stage}-{group:03}'
            forms=(0,1) if group%2==0 else (1,0)
            for attempt in range(120):
                spec=scene(split,stage,group,rng)
                quartet=[]
                for contrast in (0,1):
                    for version,form in enumerate(forms):
                        marked,links=render(spec,form,contrast)
                        text,tokens,nodes=annotate(marked,spec['types'])
                        active={n['id'] for n in nodes}
                        if any(a not in active or b not in active for _,a,b in links):
                            raise ValueError('Edge lost its occurrence')
                        quartet.append(dict(id=f'{name}-{contrast}{version}',text=text,tokens=tokens,stage=stage,
                                            group=name,meaning=contrast,form=form,domain=spec['domain'],
                                            axis=spec['axis'],held_structure=spec['axis'] in (
                                                'development-crossed','unseen-combination'),
                                            nodes=nodes,edges=[list(x) for x in links],
                                            native=reference_behavior(spec,links)))
                texts={r['text'] for r in quartet}
                if len(texts)==4 and texts.isdisjoint(seen):
                    seen.update(texts)
                    result.extend(quartet)
                    break
            else:
                raise ValueError(f'Could not allocate distinct quartet {name}')
    return result


def generate(destination):
    destination.mkdir(parents=True,exist_ok=False)
    saved={}
    partitions={}
    previous=set()
    for i,name in enumerate(SPLITS):
        partitions[name]=partition(i,previous)
        previous.update(r['text'] for r in partitions[name])
    for name,data in partitions.items():
        if len({r['id'] for r in data})!=len(data):
            raise ValueError(f'Duplicate identifiers: {name}')
        pub=[dict(id=r['id'],text=r['text']) for r in data]
        refs=[{k:v for k,v in r.items() if k!='text'} for r in data]
        for relative,items in ((f'public/{name}.jsonl',pub),(f'custodian/{name}.jsonl',refs)):
            path=destination/relative
            path.parent.mkdir(exist_ok=True)
            payload=''.join(canonical_json(r)+'\n' for r in items).encode()
            with path.open('xb') as f:f.write(payload)
            saved[relative]=sha256(payload).hexdigest()
    def items(data,kind):
        return {r['tokens'][n['position']].casefold() for r in data for n in r['nodes'] if n['kind']==kind}

    def pairs(data):
        found=set()
        for row in data:
            chars={n['id']:row['tokens'][n['position']].casefold() for n in row['nodes']}
            found.update((chars[a],chars[b]) for kind,a,b in row['edges'] if kind=='attribute')
        return found

    dev=partitions['dev']
    study=partitions['study']
    exam=partitions['exam']
    axes={k:[r for r in exam if r['axis']==k] for k in {r['axis'] for r in exam}}
    if items(study,'entity') & (items(dev,'entity') | items(axes['unseen-entities'],'entity')):
        raise ValueError('Unseen entity leakage')
    if items(study,'quantity') & (items(dev,'quantity') | items(axes['unseen-quantities'],'quantity')):
        raise ValueError('Unseen quantity leakage')
    if pairs(study) & (pairs(dev) | pairs(axes['unseen-attribute-object'])):
        raise ValueError('Unseen attribute/object leakage')
    forms={name:{'/'.join(map(str,k)):v for k,v in Counter(
                          (r['stage'],r['domain'],r['form'],r['meaning']) for r in data).items()}
           for name,data in partitions.items()}
    overlap={name:len(pairs(study)&pairs(data)) for name,data in axes.items()}
    public_text=[{r['text'] for r in data} for data in partitions.values()]
    if any(public_text[i]&public_text[j] for i in range(3) for j in range(i)):
        raise ValueError('Exact raw text leakage')
    with (destination/'manifest.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(dict(sha256=saved,counts={name:len(data) for name,data in partitions.items()},
                       crossed_strata=forms,exam_axes={name:len(data) for name,data in axes.items()},
                       study_attribute_object_pair_overlaps=overlap),f,indent=2)
        f.write('\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    generate(parser.parse_args().destination)
