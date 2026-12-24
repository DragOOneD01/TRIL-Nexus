"""NEXUS-015D: persistent procedural acquisition, system-level assessment.
Requires nexus015c.py and the original local checkpoints. No model mutations.
Teacher oracle is synthetic and used only to reveal selected study examples and
privately grade the held-out exam. HLR/verifier infer all learner transitions.
Host code enumerates/composes finite programs and persists discovered programs.
"""
import argparse, itertools, json, math, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
import nexus015c as c

SEED=150401
HYPOTHESES=tuple(c.programs(2)+c.programs(3))

def check(ok,msg): c.require(ok,msg)
def world(rng,n,seen,id):
    for _ in range(10000):
        nodes=tuple(sorted(rng.sample(c.SYMBOLS,n)))
        perms=[rng.sample(nodes,n) for _ in c.RELATIONS]
        if any(x==y for p in perms for x,y in zip(nodes,p)) or perms[0]==perms[1]:continue
        edges=[(r,x,y) for r,p in zip(c.RELATIONS,perms) for x,y in zip(nodes,p)]
        h=c.digest(sorted(edges))
        if h in seen:continue
        seen.add(h);rng.shuffle(edges)
        # depth is a compatibility field for the original primitive binding API,
        # NOT the length of the hidden program. No demonstrations enter HLR here.
        return c.Public(id,nodes,tuple(edges),(),rng.choice(nodes),2)
    raise RuntimeError('world generation exhausted')

def reveal(p,program):
    # Teacher only, never called by infer(), observe() or the exam learner.
    return c.compose(c.teacher_map(p.edges),program,p.query)

def outputs(programs,table,x):return [c.compose(table,z,x) for z in programs]

def observe(programs,table,x,y):
    # Unknown predictions do not falsify a candidate or certify a match.
    return tuple(z for z in programs if c.compose(table,z,x) in (None,y))

def infer(programs,table,x):
    ys=outputs(programs,table,x)
    return ys[0] if ys and None not in ys and len(set(ys))==1 else None

def rank(programs,p,table):
    ys=outputs(programs,table,p.query)
    # Number of distinguishable hypothesis pairs, no private label used.
    return sum(a is not None and b is not None and a!=b for i,a in enumerate(ys) for b in ys[i+1:])

def learn(public_worlds,tables,reveal_study,budget,proposal=None):
    hypotheses=HYPOTHESES;remaining=list(range(len(public_worlds)));trace=[]
    positive={z:0 for z in hypotheses};chosen=None
    for _ in range(budget):
        if not remaining:break
        if len(hypotheses)==1 and positive[hypotheses[0]]>=2:
            chosen=hypotheses[0];break
        i=max(remaining,key=lambda j:(rank(hypotheses,public_worlds[j],tables[j]),-j));remaining.remove(i)
        p=public_worlds[i];table=tables[i];y=reveal_study(i)
        check(y in p.nodes,'invalid demonstration answer')
        old=hypotheses;hypotheses=observe(old,table,p.query,y)
        for z in hypotheses:
            if c.compose(table,z,p.query)==y:positive[z]+=1
        trace.append(dict(world=p.id,query=p.query,observed=y,prior=[''.join(z) for z in old],survivors=[''.join(z) for z in hypotheses],unknown=sum(c.compose(table,z,p.query) is None for z in old),proposal_invalidated=proposal in old and proposal not in hypotheses))
        if not hypotheses:break
    if len(hypotheses)==1 and positive[hypotheses[0]]>=2:chosen=hypotheses[0]
    return dict(program=''.join(chosen) if chosen else None,observations=trace,remaining=[''.join(z) for z in hypotheses],status='VERIFIED' if chosen else 'UNRESOLVED')

def memory_program(memory,key):
    p=memory.get(key,{}).get('program')
    return (tuple(p),) if p is not None and tuple(p) in HYPOTHESES else ()

def ask(memory,keys,table,x):
    # Composition of already acquired procedures, not teacher algorithms.
    groups=[memory_program(memory,k) for k in keys]
    if not groups or any(not g for g in groups):return None
    candidates=[tuple(itertools.chain.from_iterable(q)) for q in itertools.product(*groups)]
    return infer(candidates,table,x)

def summarize(rows,field):
    return dict(total=len(rows),correct=sum(r[field]==r['expected'] for r in rows),wrong=sum(r[field] is not None and r[field]!=r['expected'] for r in rows),abstain=sum(r[field] is None for r in rows))

def self_test():
    rng=random.Random(SEED);seen=set();checks=0
    for actual in HYPOTHESES:
        ps=[world(rng,6,seen,f'test-{checks}-{i}') for i in range(32)]
        tabs=[c.teacher_map(p.edges) for p in ps] # exact symbolic fixture ONLY
        z=learn(ps,tabs,lambda i:reveal(ps[i],actual),32)
        check(z['program']==''.join(actual),'fixture discovery failed');checks+=1
        m={'A':z};p=world(rng,8,seen,f'test-exam-{checks}');table=c.teacher_map(p.edges)
        check(ask(m,['A'],table,p.query)==reveal(p,actual),'fixture transfer failed');checks+=1
        check(ask({},['A'],table,p.query) is None and ask(m,['A'],{},p.query) is None,'control failed');checks+=1
        check(ask(m,['A','A'],table,p.query)==reveal(p,actual+actual),'composition failed');checks+=1
        empty=learn(ps,[{} for _ in ps],lambda i:reveal(ps[i],actual),4)
        check(empty['program'] is None,'unknown evidence accepted');checks+=1
    print('SELF-TEST',checks,'PASS (exact symbolic fixtures, not trained HLR)',flush=True)
    return checks

def run(a,r):
    import nexus012r6 as m, nexus011 as lang, nexus014dr2 as dr
    from nexus.learning import setup,device_for
    d=device_for(a.device);setup(SEED,d,threads=a.threads)
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json')
    check(dr2['global_promotion'] and dr2['protected_unchanged'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 not promoted or changed')
    last=c.read(a.checkpoints/'NEXUS-015C-PROCEDURAL-LEARNING'/'summary.json')
    check(last['protected_unchanged'] and last['original_core_unchanged'],'015C integrity failed')
    protected=dict(last['protected_after']);protected[str(cp)]=c.sha(cp);r['protected_before']=protected
    check(all(Path(p).is_file() and c.sha(p)==h for p,h in protected.items()),'protected state changed')
    r9=m.r.r9;models,hashes,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    original=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,d);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v]);
    r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,d);h=c.history_probe(a,m,models,d);r['history_before']={k:h[k] for k in ('total','matches')}
    check(r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23 and h['matches']==h['total'],'historical baseline mismatch')
    print('HISTORICAL BASELINE PASS',flush=True)
    # Teacher chooses anonymous skill definitions, independent of world generation.
    tr=random.Random(a.seed+10);defs=tr.sample(list(c.programs(2)),4)+tr.sample(list(c.programs(3)),4);tr.shuffle(defs)
    keys=[f'SKILL-{i:02}' for i in range(8)];private=dict(zip(keys,defs));rng=random.Random(a.seed+20);seen=set();memory={};study={}
    for key in keys:
        ps=[world(rng,6,seen,f'{key}-study-{i}') for i in range(a.pool)]
        tabs,_=c.neural_tables(r9,models,ps,d,a.eval_batch)
        # One demonstration is revealed per chosen world. No answer from
        # unselected worlds or exam enters learn(). A wrong proposal is just
        # a diagnostic prior, not an exclusion of other hypotheses.
        proposal=tr.choice([z for z in HYPOTHESES if z!=private[key]])
        selected=set()
        def teacher(i):
            check(i not in selected,'duplicate lesson');selected.add(i)
            return reveal(ps[i],private[key])
        z=learn(ps,tabs,teacher,a.budget,proposal);memory[key]=z;study[key]=dict(result=z,forced_wrong_proposal=''.join(proposal),proposal_corrected=z['program'] is not None and z['program']!=''.join(proposal),public_study_worlds=[c.asdict(ps[i]) for i in sorted(selected)])
        print(key,z['status'],'observations',len(z['observations']),flush=True)
    # Freeze acquired memory before constructing exam. Do not select or update
    # any program using exam feedback. Reload from disk to prove persistence.
    c.write(a.run/'procedural_memory.json',memory);memhash=c.sha(a.run/'procedural_memory.json');memory=c.read(a.run/'procedural_memory.json');r['study']=study;r['memory_sha256']=memhash
    # Exam world RNG does not depend on selected procedure or study decisions.
    er=random.Random(a.seed+30);jobs=[];spec=[]
    for key in keys:
        for n in (6,8):
            for i in range(a.exam_per_size):
                jobs.append(world(er,n,seen,f'exam-{key}-{n}-{i}'));spec.append(('transfer',[key]))
    for i in range(a.composition):
        pair=tr.sample(keys,2);jobs.append(world(er,8,seen,f'composition-{i}'));spec.append(('composition',pair))
    tabs,logs=c.neural_tables(r9,models,jobs,d,a.eval_batch)
    shuffled={key:memory[keys[(i+1)%len(keys)]] for i,key in enumerate(keys)}
    rows=[]
    # First compute every prediction without teacher labels; then grade.
    for p,t,log,(kind,ks) in zip(jobs,tabs,logs,spec):
        before=infer([tuple(itertools.chain.from_iterable(z)) for z in itertools.product(HYPOTHESES,repeat=len(ks))],t,p.query)
        rows.append(dict(kind=kind,skills=ks,public=c.asdict(p),before=before,after=ask(memory,ks,t,p.query),memory_removed=ask({},ks,t,p.query),memory_shuffled=ask(shuffled,ks,t,p.query),hlr_removed=ask(memory,ks,{},p.query),neural_transitions=log))
    for row,p in zip(rows,jobs):row['expected']=reveal(p,tuple(itertools.chain.from_iterable(private[k] for k in row['skills'])))
    r['exam']={k:{field:summarize([x for x in rows if k=='all' or x['kind']==k],field) for field in ('before','after','memory_removed','memory_shuffled','hlr_removed')} for k in ('transfer','composition','all')};r['details']=rows
    r['study_grade']={k:dict(correct=memory[k]['program']==''.join(private[k]),learned=memory[k]['program'] is not None,observations=len(memory[k]['observations'])) for k in keys}
    r['teacher_definitions_after_exam']={k:''.join(v) for k,v in private.items()}
    r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,d);h=c.history_probe(a,m,models,d);r['history_after']={k:h[k] for k in ('total','matches')}
    r['core_unchanged']=c.tensor_hash(models['core'])==original
    total=r['exam']['all'];r['gates']={
      'integrated_transfer':r['exam']['transfer']['after']['correct']>=math.ceil(.90*r['exam']['transfer']['after']['total']),
      'integrated_composition':r['exam']['composition']['after']['correct']>=math.ceil(.90*r['exam']['composition']['after']['total']),
      'integrated_gain':total['after']['correct']>total['before']['correct'],
      'memory_dependence':total['after']['correct']>total['memory_removed']['correct'] and total['after']['correct']>total['memory_shuffled']['correct'],
      'hlr_dependence':total['hlr_removed']['correct']==0 and total['after']['correct']>0,
      'retention':r['dr2_before']==r['dr2_after'] and r['history_before']==r['history_after'] and r['core_unchanged'],
      'memory_frozen_during_exam':c.sha(a.run/'procedural_memory.json')==memhash}
    r['status']='SYSTEM_PROCEDURAL_ACQUISITION_PASS' if all(r['gates'].values()) else 'SYSTEM_PROCEDURAL_ACQUISITION_NOT_DEMONSTRATED'
    print('EXAM',total,'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015D-PROCEDURAL-ACQUISITION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--pool',type=int,default=12);p.add_argument('--budget',type=int,default=8);p.add_argument('--exam-per-size',type=int,default=8);p.add_argument('--composition',type=int,default=48);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--threads',type=int,default=4);p.add_argument('--self-test',action='store_true');a=p.parse_args();n=self_test()
    if a.self_test:return
    check(2<=a.budget<=a.pool<=64 and 2<=a.exam_per_size<=64 and 8<=a.composition<=256 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1<=a.threads<=16,'invalid limits')
    a.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();r=dict(stage='NEXUS-015D',status='BLOCKED',self_tests=n,weight_updates=0,new_parameters=0,production_promotion=False,limits=['Synthetic procedural acquisition; not arithmetic or internet learning.','Finite host enumeration of 12 candidate procedures of unknown length 2 or 3; host composes neural primitive transitions.','HLR and original verifier infer transitions; parser not required on explicit structured input. Frontier/controller retained and tested in DR2; not used in procedural search.','Learning persists in external procedural memory, not new neural weights. No isolated component mastery gate.','Evidence acquisition is a simulated teacher interaction; host selects demonstrations by predicted hypothesis discrimination.','No exam labels enter learner; same held-out worlds for controls.'])
    try:run(a,r)
    except Exception as e:r.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-start;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            if (a.run/'procedural_memory.json').is_file():z.write(a.run/'procedural_memory.json','procedural_memory.json')
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
