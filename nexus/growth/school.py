"""Successive new relation lessons; disjoint validation/exam tuples and wording."""
import random,itertools
from nexus.curriculum import build,Example,SYMBOLS
from nexus.config import digest
from dataclasses import asdict

def lessons(seed):
    stages=[build(seed)]
    for stage in range(1,4):
        rng=random.Random(seed+100*stage); n=3 if stage<3 else 4
        tuples=list(itertools.combinations(SYMBOLS,n)); rng.shuffle(tuples)
        def rows(group,templates):
            result=[]
            for tup in group:
                ordered=list(tup); random.Random(str(seed)+str(stage)+str(tup)).shuffle(ordered)
                for order in (ordered,ordered[::-1]):
                    for q in range(2):
                        if stage==1: index=(0,2)[q]; word=('first','last')[q]; anchor=''
                        elif stage==2: index=(0,2)[q]; word=('before','after')[q]; anchor=order[1]
                        else: index=(1,2)[q]; word=('second','third')[q]; anchor=''
                        for t in templates:
                            prompt=t.format(s=','.join(order),q=word,a=anchor)
                            result.append(Example(prompt,order[index],f'relation_{stage}',','.join(order)+':'+word))
            return result
        templates={1:('Triple [{s}]. Return {q}:','Three items {s}; select {q}:','List {s}. Find the {q} symbol:'),
                   2:('Neighbors [{s}]. What is {q} {a}?','Order {s}; item {q} {a}:','In {s}, choose the symbol {q} {a}:'),
                   3:('Four items [{s}]. Select {q}:','Array {s}; return {q}:','Sequence {s}. Which is {q}?')}[stage]
        dev,exam={1:('Symbols ({s}); identify {q}:','Among {s}, output the {q} entry:'),
                  2:('Sequence ({s}); neighbor {q} {a}:','From {s}, give the entry immediately {q} {a}:'),
                  3:('Tuple ({s}); identify its {q} entry:','Among {s}, output position {q}:')}[stage]
        tr=tuples[:100]; dv=tuples[100:112]; ex=tuples[112:124]
        stages.append({'train':rows(tr,templates),'dev_pairs':rows(dv,templates[:1]),'dev_form':rows(tr[:12],(dev,)),
                       'exam_pairs':rows(ex,templates[:1]),'exam_form':rows(tr[12:24],(exam,)),'exam_both':rows(ex,(exam,))})
    seen=set()
    for s in stages:
        for k,rs in s.items():
            p={r.prompt for r in rs}
            if len(p)!=len(rs) or seen&p: raise RuntimeError('Curriculum overlap')
            seen|=p
    return stages

def fingerprint(stages): return digest([{k:[asdict(r) for r in v] for k,v in s.items()} for s in stages])

def sample(stages,index,rng,batch):
    from nexus.learning import sample_rows
    def one(j,n):
        rows=stages[j]['train']
        if j==0: return sample_rows(([r for r in rows if r.family=='copy'],[r for r in rows if r.family=='position']),rng,n)
        return rng.choices(rows,k=n)
    if index==0: return one(0,batch)
    new=(batch+1)//2; out=one(index,new)
    for i in range(batch-new): out+=one(rng.randrange(index),1)
    rng.shuffle(out); return out
