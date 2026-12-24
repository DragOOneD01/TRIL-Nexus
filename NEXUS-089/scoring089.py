"""Custodian metrics. This module does not construct an inference graph."""

from collections import defaultdict
from encoder089 import DIRECTED,graph_of


def rate(n,d):
    return n/d if d else 0.


def semantic_signature(graph,tokens):
    names=[token.casefold() for token in tokens]
    return (sorted((kind,names[p]) for p,kind in graph['nodes']),
            sorted((kind,names[a],names[b]) for kind,a,b in graph['edges']))


def f1(predicted,expected):
    tp=sum(len(p&t) for p,t in zip(predicted,expected,strict=True))
    count=sum(map(len,predicted))
    true=sum(map(len,expected))
    return dict(correct=tp,proposed=count,total=true,precision=rate(tp,count),recall=rate(tp,true),
                f1=rate(2*tp,count+true))


def cases(predictions,references):
    refs={row['id']:row for row in references}
    if len(predictions)!=len(refs) or {row['id'] for row in predictions}!=set(refs):
        raise ValueError('Prediction partition mismatch')
    for row in predictions:
        ref=refs[row['id']]
        if row['tokens']!=ref['tokens']:
            raise ValueError(f'Tokenization mismatch for {row["id"]}')
        actual,target=row['graph'],graph_of(ref)
        p=set(tuple(edge) for edge in actual['edges'])
        t=set(tuple(edge) for edge in target['edges'])
        pn=set(tuple(n) for n in actual['nodes'])
        tn=set(tuple(n) for n in target['nodes'])
        exact=p==t and pn==tn and not actual.get('rejected')
        yield dict(id=row['id'],p=p,t=t,pn=pn,tn=tn,exact=exact,stage=ref['stage'],domain=ref['domain'],axis=ref['axis'],
                   held=ref['held_structure'],form=ref['form'],meaning=ref['meaning'],group=ref['group'],
                   signature=semantic_signature(actual,row['tokens']))


def strata(rows):
    groups=defaultdict(list)
    for row in rows:
        for label in ('all',row['stage'],row['domain'],row['axis'],f"form-{row['form']}"):
            groups[label].append(row)
        if row['held']:
            groups['unseen'].append(row)
        if row['domain']=='route':
            groups['repeated-entity'].append(row)
    # Study has no held strata, but development/exam include it by construction.
    groups.setdefault('unseen',[])
    return groups


def measure(rows):
    p=[r['p'] for r in rows];t=[r['t'] for r in rows]
    pn=[r['pn'] for r in rows];tn=[r['tn'] for r in rows]
    attribute=f1([{e for e in part if e[0]=='attribute'} for part in p],
                 [{e for e in part if e[0]=='attribute'} for part in t])
    quantity=f1([{e for e in part if e[0]=='quantity'} for part in p],
                [{e for e in part if e[0]=='quantity'} for part in t])
    direction=f1([{e for e in part if e[0] in DIRECTED} for part in p],
                 [{e for e in part if e[0] in DIRECTED} for part in t])
    node_types={kind:f1([{x for x in part if x[1]==kind} for part in pn],
                      [{x for x in part if x[1]==kind} for part in tn])
                for kind in ('entity','item','attribute','quantity')}
    atomic=f1([part|{e for e in links if e[0] in ('attribute','quantity')} for part,links in zip(pn,p,strict=True)],
              [part|{e for e in links if e[0] in ('attribute','quantity')} for part,links in zip(tn,t,strict=True)])
    binding=f1([part|links for part,links in zip(pn,p,strict=True)],
               [part|links for part,links in zip(tn,t,strict=True)])
    eq=defaultdict(list)
    contrast=defaultdict(list)
    for row in rows:
        eq[row['group'],row['meaning']].append(row)
        contrast[row['group'],row['form']].append(row)
    equivalents=[tuple(a) for a in eq.values() if len(a)==2]
    foils=[tuple(a) for a in contrast.values() if len(a)==2]
    equivalent=sum(a['exact'] and b['exact'] and a['signature']==b['signature'] for a,b in equivalents)
    equivalent_raw=sum(a['signature']==b['signature'] for a,b in equivalents)
    distinguish=sum(a['exact'] and b['exact'] and a['signature']!=b['signature'] for a,b in foils)
    distinguish_raw=sum(a['signature']!=b['signature'] for a,b in foils)
    exact=sum(r['exact'] for r in rows)
    return dict(total=len(rows),exact_count=exact,exact=rate(exact,len(rows)),atomic_f1=atomic['f1'],
                binding_f1=binding['f1'],directed_f1=direction['f1'],nodes=node_types,
                atomic=atomic,attribute=attribute,quantity=quantity,directed=direction,
                equivalence_accuracy=rate(equivalent,len(equivalents)),equivalent=[equivalent,len(equivalents)],
                equivalent_raw=[equivalent_raw,len(equivalents)],contrast_accuracy=rate(distinguish,len(foils)),
                contrast=[distinguish,len(foils)],contrast_raw=[distinguish_raw,len(foils)])


def structural(predictions,references):
    return {name:measure(rows) for name,rows in strata(list(cases(predictions,references))).items()}
