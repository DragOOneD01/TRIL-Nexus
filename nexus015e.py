"""NEXUS-015E: hierarchical procedural acquisition on the validated 015D system.
Frozen HLR/verifier; symbolic host enumerates and composes candidates. Synthetic
teacher supplies only selected demonstrations; exam labels never enter learner.
Compares hierarchical reuse and flat search with identical worlds and budgets.
"""
import argparse, collections, itertools, math, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015c as c
import nexus015d as d0

SEED=150501
CHECK=c.require

# Memory entries reference previously acquired skills instead of storing an
# answer per world. Base/flat programs use existing primitive relation tokens.
def resolve(mem,key,active=()):
    if key in active or len(active)>=16: return None
    entry=mem.get(key)
    if not entry or entry.get('status')!='VERIFIED': return None
    if entry.get('kind')=='primitive':
        p=entry.get('program')
        return tuple(p) if isinstance(p,str) and 2<=len(p)<=32 and all(x in c.RELATIONS for x in p) else None
    if entry.get('kind')!='composition':return None
    refs=entry.get('refs',[])
    if len(refs)!=2:return None
    parts=[resolve(mem,k,active+(key,)) for k in refs]
    return parts[0]+parts[1] if all(parts) and sum(map(len,parts))<=32 else None

def hierarchical_candidates(mem,base,level1,level):
    pairs=itertools.product(base,base) if level==1 else itertools.chain(itertools.product(level1,base),itertools.product(base,level1))
    out={}
    for a,b in pairs:
        x,y=resolve(mem,a),resolve(mem,b)
        if x and y:out.setdefault(x+y,[]).append((a,b))
    return {p:tuple(sorted(set(refs))) for p,refs in out.items()}

def flat_candidates(level):
    return {p:() for k in (range(4,7) if level==1 else range(6,10)) for p in c.programs(k)}

def diversity(values):
    counts=collections.Counter(x for x in values if x is not None)
    n=sum(counts.values());return (n*n-sum(k*k for k in counts.values()))//2

def study(candidates,ps,tabs,teacher,budget):
    """Only a chosen demonstration is revealed; no feedback from exam.
    Equivalent expanded primitive strings are grouped before ranking.
    Unknown predictions do not eliminate candidates or count as support.
    """
    remain=list(sorted(candidates));unused=list(range(len(ps)));support=collections.Counter();trace=[];work=0
    # Cache only predictions of public worlds, never their hidden labels.
    preds=[]
    for p,t in zip(ps,tabs):
        preds.append({z:c.compose(t,z,p.query) for z in remain});work+=len(remain)
    for _ in range(budget):
        if not remain or not unused:break
        if len(remain)==1 and support[remain[0]]>=2:break
        i=max(unused,key=lambda j:(diversity(preds[j][z] for z in remain),-j));unused.remove(i)
        y=teacher(i);CHECK(y in ps[i].nodes,'invalid teacher observation')
        prior=len(remain);remain=[z for z in remain if preds[i][z] in (None,y)]
        for z in remain:
            if preds[i][z]==y:support[z]+=1
        trace.append(dict(world=ps[i].id,input=ps[i].query,observed=y,before=prior,after=len(remain),survivors=[''.join(z) for z in remain] if len(remain)<=16 else None,unknown=sum(preds[i][z] is None for z in remain)))
    selected=remain[0] if len(remain)==1 and support[remain[0]]>=2 else None
    entry=dict(status='VERIFIED' if selected else 'UNRESOLVED')
    if selected:
        refs=candidates[selected]
        if refs:entry.update(kind='composition',refs=list(refs[0]),equivalent_recipe_count=len(refs))
        else:entry.update(kind='primitive',program=''.join(selected))
    return entry,dict(initial_candidates=len(candidates),remaining=len(remain),observations=trace,public_program_predictions=work,selected_expansion=''.join(selected) if selected else None)

def answer(mem,keys,tab,x):
    parts=[resolve(mem,k) for k in keys]
    return c.compose(tab,tuple(itertools.chain.from_iterable(parts)),x) if parts and all(parts) else None

def teacher_defs(rng,base_truth,n1,n2):
    """Synthetic teacher, independent of learner memory and outcomes."""
    used=set(base_truth.values());truth=dict(base_truth);recipes={};base=sorted(base_truth);levels={}
    for level,count in ((1,n1),(2,n2)):
        choices=list(itertools.product(base,base)) if level==1 else list(itertools.chain(itertools.product(levels[1],base),itertools.product(base,levels[1])))
        rng.shuffle(choices);keys=[]
        for a,b in choices:
            z=truth[a]+truth[b]
            if z in used:continue
            k=f'LEVEL{level}-{len(keys):02}';truth[k]=z;recipes[k]=[a,b];used.add(z);keys.append(k)
            if len(keys)==count:break
        CHECK(len(keys)==count,'insufficient unique teacher procedures');levels[level]=keys
    return truth,recipes,levels

def load_base(previous):
    summary=c.read(previous/'summary.json');path=previous/'procedural_memory.json'
    CHECK(summary['status']=='SYSTEM_PROCEDURAL_ACQUISITION_PASS' and all(summary['gates'].values()) and summary['protected_unchanged'],'015D not validated')
    CHECK(c.sha(path)==summary['memory_sha256'],'015D memory hash mismatch')
    src=c.read(path);CHECK(len(src)==8,'expected eight 015D base skills')
    mem={k:dict(status=v['status'],kind='primitive',program=v['program']) for k,v in src.items()}
    CHECK(all(resolve(mem,k) in d0.HYPOTHESES for k in mem),'unresolved or invalid base memory')
    return summary,mem

def summary(rows,field):return d0.summarize(rows,field)

def self_test():
    base={f'B{i}':dict(status='VERIFIED',kind='primitive',program=''.join(z)) for i,z in enumerate(d0.HYPOTHESES[:8])}
    truth={k:resolve(base,k) for k in base};truth,recipes,levels=teacher_defs(random.Random(SEED),truth,4,4)
    rng=random.Random(SEED+1);seen=set();mem=dict(base);tests=0
    for level,keys in levels.items():
        for k in keys:
            cand=hierarchical_candidates(mem,sorted(base),levels[1],level)
            CHECK(truth[k] in cand,'missing target hypothesis');tests+=1
            ps=[d0.world(rng,8,seen,f'test-{k}-{i}') for i in range(24)];tabs=[c.teacher_map(p.edges) for p in ps]
            ent,log=study(cand,ps,tabs,lambda i:d0.reveal(ps[i],truth[k]),24);mem[k]=ent
            CHECK(resolve(mem,k)==truth[k],'hierarchical discovery');tests+=1
            p=d0.world(rng,8,seen,'test-exam-'+k);t=c.teacher_map(p.edges)
            CHECK(answer(mem,[k],t,p.query)==d0.reveal(p,truth[k]),'transfer');tests+=1
            CHECK(answer({x:v for x,v in mem.items() if x not in base},[k],t,p.query) is None,'base dependency');tests+=1
            CHECK(answer(mem,[k],{},p.query) is None,'HLR removal');tests+=1
            # Equivalent recipes collapse, and unresolved neural tables cannot verify a program.
            CHECK(all(len(z)==len(set(z)) for z in cand.values()),'duplicate recipe');tests+=1
            empty,_=study(cand,ps,[{}]*len(ps),lambda i:d0.reveal(ps[i],truth[k]),4)
            CHECK(empty['status']=='UNRESOLVED','unknown accepted');tests+=1
    cycle={'X':dict(status='VERIFIED',kind='composition',refs=['X','X'])};CHECK(resolve(cycle,'X') is None,'cycle accepted');tests+=1
    CHECK(len(flat_candidates(1))==112 and len(flat_candidates(2))==960,'flat count');tests+=1
    CHECK(diversity(['A','B','B',None])==2,'ranking');tests+=1
    # Contradictory observation must reject known wrong hypothesis.
    p=d0.world(rng,8,seen,'contradiction');t=c.teacher_map(p.edges);z=('R','R');wrong=next(x for x in p.nodes if x!=c.compose(t,z,p.query))
    e,_=study({z:()},[p],[t],lambda i:wrong,1);CHECK(e['status']=='UNRESOLVED','contradiction accepted');tests+=1
    print('SELF-TEST',tests,'PASS (exact symbolic fixtures, not trained HLR)',flush=True);return tests

def run(a,r):
    import nexus012r6 as m, nexus011 as lang, nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(SEED,device,threads=a.threads)
    prev,base=load_base(a.previous);base_keys=sorted(base)
    protected=dict(prev['protected_after'])
    for f in (a.previous/'summary.json',a.previous/'procedural_memory.json',Path(d0.__file__),Path(c.__file__)):
        if str(f) in protected:CHECK(c.sha(f)==protected[str(f)],'dependency changed')
        protected[str(f)]=c.sha(f)
    r['protected_before']=protected
    CHECK(all(Path(p).is_file() and c.sha(p)==h for p,h in protected.items()),'protected files changed')
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json')
    CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 checkpoint not promoted')
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device)
    original=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,device)
    old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v])
    def history():
        h=c.history_probe(a,m,models,device);return {k:h[k] for k in ('total','matches')}
    r['history_before']=history();r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    CHECK(r['history_before']['total']==r['history_before']['matches'] and r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23,'historical baseline mismatch')
    print('HISTORICAL BASELINE PASS',flush=True)
    # Teacher truth comes only from the private 015D grading record; never from
    # a proposed learner hypothesis. Passed into learner only as observations.
    truth,recipes,levels=teacher_defs(random.Random(a.seed+10),{k:tuple(v) for k,v in prev['teacher_definitions_after_exam'].items()},a.skills,a.skills)
    CHECK(set(base)==set(prev['teacher_definitions_after_exam']),'base ID mismatch')
    rng=random.Random(a.seed+20);seen={c.digest(sorted(tuple(e) for e in row['public']['edges'])) for row in prev['details']}
    for s in prev['study'].values():
        for p in s['public_study_worlds']:seen.add(c.digest(sorted(tuple(e) for e in p['edges'])))
    hm=dict(base);fm=dict(base);r['study']={}
    for level,keys in levels.items():
        for k in keys:
            ps=[d0.world(rng,6 if i%2==0 else 8,seen,f'{k}-study-{i}') for i in range(a.pool)]
            tabs,_=c.neural_tables(r9,models,ps,device,a.eval_batch)
            hcan=hierarchical_candidates(hm,base_keys,levels[1],level);fcan=flat_candidates(level)
            record={}
            for name,mem,can in (('hierarchical',hm,hcan),('flat',fm,fcan)):
                observed=set()
                def reveal(i):
                    CHECK(i not in observed,'duplicate study observation');observed.add(i);return d0.reveal(ps[i],truth[k])
                e,log=study(can,ps,tabs,reveal,a.budget);mem[k]=e;record[name]=log
                record[name]['status']=e['status'];record[name]['selected_public_worlds']=[c.asdict(ps[i]) for i in sorted(observed)]
            r['study'][k]=record
            print(k,'H',record['hierarchical']['status'],len(record['hierarchical']['observations']),'F',record['flat']['status'],len(record['flat']['observations']),flush=True)
    # Freeze and reload; all exam worlds are generated after study with independent RNG.
    files={'hierarchical':a.run/'hierarchical_memory.json','flat':a.run/'flat_memory.json'}
    c.write(files['hierarchical'],hm);c.write(files['flat'],fm);hashes={k:c.sha(v) for k,v in files.items()};r['memory_sha256']=hashes
    hm=c.read(files['hierarchical']);fm=c.read(files['flat']);er=random.Random(a.seed+30);jobs=[];spec=[]
    for level,keys in levels.items():
        for k in keys:
            for n in (6,8):
                for i in range(a.exam_per_size):
                    jobs.append(d0.world(er,n,seen,f'exam-{k}-{n}-{i}'));spec.append((f'level{level}',[k]))
    for i in range(a.composition):
        ks=[er.choice(levels[2]),er.choice(levels[1])];er.shuffle(ks)
        jobs.append(d0.world(er,8,seen,f'composition-{i}'));spec.append(('composition',ks))
    tabs,logs=c.neural_tables(r9,models,jobs,device,a.eval_batch)
    no_base={k:v for k,v in hm.items() if k not in base};no_l1={k:v for k,v in hm.items() if k not in levels[1]}
    shuffled=dict(hm)
    for keys in levels.values():
        for i,k in enumerate(keys):shuffled[k]=hm[keys[(i+1)%len(keys)]]
    rows=[]
    for p,t,log,(kind,ks) in zip(jobs,tabs,logs,spec):
        rows.append(dict(kind=kind,skills=ks,public=c.asdict(p),before=answer(base,ks,t,p.query),hierarchical=answer(hm,ks,t,p.query),flat=answer(fm,ks,t,p.query),base_removed=answer(no_base,ks,t,p.query),level1_removed=answer(no_l1,ks,t,p.query),memory_shuffled=answer(shuffled,ks,t,p.query),hlr_removed=answer(hm,ks,{},p.query),neural_transitions=log))
    # Grade only after all predictions/ablations are complete.
    for row,p in zip(rows,jobs):row['expected']=d0.reveal(p,tuple(itertools.chain.from_iterable(truth[k] for k in row['skills'])))
    fields=('before','hierarchical','flat','base_removed','level1_removed','memory_shuffled','hlr_removed')
    r['exam']={k:{f:summary([x for x in rows if k=='all' or x['kind']==k],f) for f in fields} for k in ('all','level1','level2','composition')};r['details']=rows
    # Re-run all 015D exam predictions using current neural inference, saved base memory.
    old_rows=prev['details'];old_ps=[c.Public(id=x['public']['id'],nodes=tuple(x['public']['nodes']),edges=tuple(tuple(e) for e in x['public']['edges']),demos=tuple(tuple(d) for d in x['public']['demos']),query=x['public']['query'],depth=x['public']['depth']) for x in old_rows]
    old_tabs,_=c.neural_tables(r9,models,old_ps,device,a.eval_batch)
    old_out=[answer(base,row['skills'],t,p.query) for p,t,row in zip(old_ps,old_tabs,old_rows)]
    r['015d_retention']=dict(total=len(old_rows),matches=sum(y==x['after'] for y,x in zip(old_out,old_rows)),correct=sum(y==x['expected'] for y,x in zip(old_out,old_rows)))
    r['study_grade']={k:{name:dict(correct=resolve(mem,k)==truth[k],learned=resolve(mem,k) is not None) for name,mem in (('hierarchical',hm),('flat',fm))} for keys in levels.values() for k in keys}
    r['teacher_after_exam']={k:dict(expansion=''.join(truth[k]),recipe=recipes[k]) for k in recipes}
    r['efficiency']={name:dict(skills_verified=sum(x[name]['status']=='VERIFIED' for x in r['study'].values()),demonstrations=sum(len(x[name]['observations']) for x in r['study'].values()),candidate_programs=sum(x[name]['initial_candidates'] for x in r['study'].values()),public_program_predictions=sum(x[name]['public_program_predictions'] for x in r['study'].values())) for name in ('hierarchical','flat')}
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device);r['core_unchanged']=c.tensor_hash(models['core'])==original
    total=r['exam']['all'];r['gates']={
      'integrated_level1':r['exam']['level1']['hierarchical']['correct']>=math.ceil(.9*r['exam']['level1']['hierarchical']['total']),
      'integrated_level2':r['exam']['level2']['hierarchical']['correct']>=math.ceil(.9*r['exam']['level2']['hierarchical']['total']),
      'integrated_composition':r['exam']['composition']['hierarchical']['correct']>=math.ceil(.9*r['exam']['composition']['hierarchical']['total']),
      'integrated_gain':total['hierarchical']['correct']>total['before']['correct'],
      'base_and_hlr_dependence':total['base_removed']['correct']==0 and total['hlr_removed']['correct']==0 and total['hierarchical']['correct']>0,
      'level1_dependence':r['exam']['level2']['level1_removed']['correct']==0 and r['exam']['level2']['hierarchical']['correct']>0,
      'retention':r['dr2_before']==r['dr2_after'] and r['history_before']==r['history_after'] and r['core_unchanged'] and r['015d_retention']['matches']==r['015d_retention']['total'],
      'frozen_exam_memory':hashes=={k:c.sha(v) for k,v in files.items()}}
    r['status']='SYSTEM_HIERARCHICAL_ACQUISITION_PASS' if all(r['gates'].values()) else 'SYSTEM_HIERARCHICAL_ACQUISITION_NOT_DEMONSTRATED'
    he,fe=r['efficiency']['hierarchical'],r['efficiency']['flat'];hs,fs=total['hierarchical']['correct'],total['flat']['correct']
    r['hierarchical_advantage']=dict(score_delta=hs-fs,demonstration_delta=he['demonstrations']-fe['demonstrations'],candidate_reduction=fe['candidate_programs']-he['candidate_programs'],same_or_better_score_with_fewer_demos=hs>=fs and he['demonstrations']<fe['demonstrations'],better_score_at_equal_or_lower_budget=hs>fs and he['demonstrations']<=fe['demonstrations'])
    print('EXAM',total,'EFFICIENCY',r['efficiency'],'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015E-HIERARCHICAL-LEARNING'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015D-PROCEDURAL-ACQUISITION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'))
    p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--skills',type=int,default=4);p.add_argument('--pool',type=int,default=12);p.add_argument('--budget',type=int,default=4);p.add_argument('--exam-per-size',type=int,default=8);p.add_argument('--composition',type=int,default=32);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--threads',type=int,default=4);p.add_argument('--self-test',action='store_true');a=p.parse_args();n=self_test()
    if a.self_test:return
    CHECK(2<=a.skills<=8 and 2<=a.budget<=a.pool<=64 and 2<=a.exam_per_size<=32 and 8<=a.composition<=128 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1<=a.threads<=16,'invalid limits')
    a.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();r=dict(stage='NEXUS-015E',status='BLOCKED',self_tests=n,weight_updates=0,new_parameters=0,production_promotion=False,configuration=dict(seed=a.seed,skills_per_level=a.skills,pool=a.pool,budget=a.budget,exam_per_size=a.exam_per_size,composition=a.composition),limits=['Synthetic teacher, not internet or arithmetic learning.','Finite host search and composition; original HLR and verifier predict primitive transitions.','Hierarchical and flat arms use identical public study pools, per-skill budgets, and exam worlds, but can select different demonstrations.','Equivalence of flattened programs cannot identify the original teacher recipe uniquely.','Procedural memory is external and persistent; no weight updates or isolated component promotion gate.','Only HLR/verifier used in procedural search; DR2 full system replayed for retention.'])
    try:run(a,r)
    except Exception as e:r.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-start;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for name in ('hierarchical_memory.json','flat_memory.json'):
                if (a.run/name).is_file():z.write(a.run/name,name)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
