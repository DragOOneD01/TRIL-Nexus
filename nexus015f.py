"""015F: prerequisite discovery from a frozen demonstration library.
No on-demand teacher; corpus is synthetic, fixed before learner inference.
Original HLR/verifier execute relations. Host handles finite search, catalog
matching and persistence. No neural or architecture changes.
"""
import argparse, collections, copy, itertools, math, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015c as c
import nexus015d as d0
import nexus015e as e

SEED=150601
CHECK=c.require

def unpack(x):
    return c.Public(x['id'],tuple(x['nodes']),tuple(tuple(z) for z in x['edges']),tuple(tuple(z) for z in x['demos']),x['query'],x['depth'])

def prior(previous):
    s=c.read(previous/'summary.json');f=previous/'hierarchical_memory.json'
    CHECK(s['status']=='SYSTEM_HIERARCHICAL_ACQUISITION_PASS' and all(s['gates'].values()) and s['protected_unchanged'],'015E not validated')
    CHECK(c.sha(f)==s['memory_sha256']['hierarchical'],'015E memory changed')
    m=c.read(f);CHECK(len(m)==16 and all(e.resolve(m,k) for k in m),'invalid 015E memory')
    return s,m

def publish(base,seed,seen,pool=12):
    """Publisher only. Learner receives records, never this truth dictionary."""
    rng=random.Random(seed);known={k:e.resolve(base,k) for k in base};used=set(known.values())
    absent=sorted(set(d0.HYPOTHESES)-used);CHECK(len(absent)>=4,'expected four missing short procedures')
    rng.shuffle(absent);absent=absent[:4]
    # Catalog also contains irrelevant lessons, with opaque shuffled IDs.
    programs=absent+list(sorted(used & set(d0.HYPOTHESES)))[:4];rng.shuffle(programs)
    pages={f'BOOK-{i:02}':z for i,z in enumerate(programs)}
    probes=[d0.world(rng,8,seen,f'catalog-{i}') for i in range(4)]
    worlds={p.id:c.asdict(p) for p in probes}
    catalog={};lessons={}
    for key,z in pages.items():
        catalog[key]={'samples':{p.id:{x:c.compose(c.teacher_map(p.edges),z,x) for x in p.nodes} for p in probes}}
        ps=[d0.world(rng,6 if i%2==0 else 8,seen,f'{key}-page-{i}') for i in range(pool)]
        worlds.update({p.id:c.asdict(p) for p in ps})
        lessons[key]=[dict(world=p.id,observed=d0.reveal(p,z)) for p in ps]
    goals={};truth={};recipe={};available=dict(known)
    anchors=sorted(k for k in known if k.startswith('LEVEL'))
    CHECK(bool(anchors),'no prior hierarchy')
    for i,z in enumerate(absent+[absent[0]]):
        key=f'GOAL-{i:02}'
        # Later goals depend on earlier acquired goal(s); last goal reuses a missing skill.
        options=(anchors if i<2 else [f'GOAL-{i-1:02}']+anchors)
        candidates=[]
        for anchor in options:
            a=available[anchor]
            for left,right in ((a,z),(z,a)):
                if len(left+right)<=32 and left+right not in available.values():candidates.append((anchor,left,right))
        CHECK(candidates,'cannot publish distinct goal')
        anchor,left,right=candidates[0] if i>=2 else rng.choice(candidates)
        rows=[]
        for p in probes:
            t=c.teacher_map(p.edges);mid=c.compose(t,left,p.query);out=c.compose(t,right,mid)
            rows.append(dict(world=p.id,start=p.query,middle=mid,end=out))
        ps=[d0.world(rng,8,seen,f'{key}-confirm-{j}') for j in range(3)]
        worlds.update({p.id:c.asdict(p) for p in ps})
        goals[key]={'traces':rows,'confirmation':[dict(world=p.id,observed=d0.reveal(p,left+right)) for p in ps]}
        truth[key]=left+right;recipe[key]={'anchor':anchor,'missing_program':''.join(z),'page':next(k for k,v in pages.items() if v==z)}
        available[key]=truth[key]
    return {'worlds':worlds,'catalog':catalog,'lessons':lessons,'goals':goals},truth,recipe,pages

def matches(program,observations,tables):
    outputs=[c.compose(tables[w],program,x) for w,x,y in observations]
    if any(v is not None and v!=o[2] for v,o in zip(outputs,observations)):return 'CONTRADICTED'
    return 'SUPPORTED' if all(v==o[2] for v,o in zip(outputs,observations)) else 'UNKNOWN'

def segments(goal):
    return [[(r['world'],r[a],r[b]) for r in goal['traces']] for a,b in (('start','middle'),('middle','end'))]

def matching_skills(mem,obs,tables):
    support={};unknown=[]
    for k in sorted(mem):
        p=e.resolve(mem,k)
        if not p:continue
        status=matches(p,obs,tables)
        if status=='SUPPORTED':support.setdefault(p,k)
        elif status=='UNKNOWN':unknown.append(k)
    return support,unknown

def catalog_hits(catalog,obs):
    return sorted(k for k,v in catalog.items() if all(v['samples'].get(w,{}).get(x)==y for w,x,y in obs))

def learn_page(key,library,tables,budget):
    records=library['lessons'][key];ps=[unpack(library['worlds'][x['world']]) for x in records]
    return e.study({z:() for z in d0.HYPOTHESES},ps,[tables[p.id] for p in ps],lambda i:records[i]['observed'],budget)

def organize(base,library,tables,strategy,budget=6,max_pages=4):
    """No hidden recipe, program, answer key or teacher function in this API."""
    mem=copy.deepcopy(base);log={};opened=set();count=0
    for key,goal in library['goals'].items():
        obs=segments(goal);record={'strategy':strategy,'attempts':[],'pages':[],'status':'UNRESOLVED'}
        def diagnose():
            results=[matching_skills(mem,o,tables) for o in obs]
            record['attempts'].append([dict(supported=list(s.values()),unknown=u) for s,u in results]);return results
        results=diagnose()
        for _ in range(2):
            missing=[i for i,(s,u) in enumerate(results) if not s and not u]
            if not missing or strategy=='no_acquisition' or count>=max_pages:break
            i=missing[0];hits=catalog_hits(library['catalog'],obs[i]);record.setdefault('catalog_queries',[]).append(dict(segment=i,matching_pages=hits))
            choices=[k for k in (hits if strategy=='adaptive' else sorted(library['catalog'])) if k not in opened]
            if not choices or (strategy=='adaptive' and len(choices)!=1):break
            page=choices[0];opened.add(page);count+=1
            ent,detail=learn_page(page,library,tables,budget);record['pages'].append(dict(page=page,result=ent,study=detail))
            if ent['status']=='VERIFIED':mem[page]=ent
            results=diagnose()
            # Equal cap of one new page per goal in both study arms.
            break
        if all(len(s)==1 and not u for s,u in results):
            refs=[next(iter(s.values())) for s,u in results];prog=tuple(itertools.chain.from_iterable(e.resolve(mem,k) for k in refs))
            confirmation=[(row['world'],library['worlds'][row['world']]['query'],row['observed']) for row in goal['confirmation']]
            status=matches(prog,confirmation,tables);record['confirmation']=status
            if status=='SUPPORTED' and len(prog)<=32:
                mem[key]={'status':'VERIFIED','kind':'composition','refs':refs,'equivalent_recipe_count':1};record.update(status='VERIFIED',refs=refs)
        log[key]=record
    return mem,log,dict(pages_opened=count,demonstrations=sum(len(p['study']['observations']) for v in log.values() for p in v['pages']),goals_verified=sum(v['status']=='VERIFIED' for v in log.values()))

def self_test(base):
    lib,truth,recipe,pages=publish(base,SEED+2,set());tabs={k:c.teacher_map(unpack(v).edges) for k,v in lib['worlds'].items()}
    m,log,stats=organize(base,lib,tabs,'adaptive');n=0
    for k,z in truth.items():
        CHECK(e.resolve(m,k)==z,'fixture goal failed '+k);n+=1
        p=d0.world(random.Random(SEED+len(z)),8,set(),'fixture');t=c.teacher_map(p.edges)
        CHECK(e.answer(m,[k],t,p.query)==d0.reveal(p,z),'fixture transfer');n+=1
        CHECK(e.answer(m,[k],{},p.query) is None,'HLR removal');n+=1
    CHECK(stats['pages_opened']==4 and not log['GOAL-04']['pages'],'reuse without new study');n+=1
    for k in list(truth)[:4]:
        CHECK(log[k]['pages'][0]['page']==recipe[k]['page'],'wrong prerequisite');n+=1
    empty,_,_=organize(base,lib,{k:{} for k in tabs},'adaptive');CHECK(not any(k in empty for k in truth),'no HLR control');n+=1
    passive,_,_=organize(base,lib,tabs,'no_acquisition');CHECK(not any(k in passive for k in truth),'no study control');n+=1
    CHECK(all('program' not in x for x in lib['catalog'].values()),'catalog exposes program');n+=1
    CHECK(set(lib['goals']).isdisjoint(lib['catalog']),'goal leaks page ID');n+=1
    print('SELF-TEST',n,'PASS (exact symbolic fixtures)',flush=True);return n

def replay(rows,r9,models,device,batch,mem,field):
    ps=[unpack(x['public']) for x in rows];tabs,_=c.neural_tables(r9,models,ps,device,batch)
    out=[e.answer(mem,x['skills'],t,p.query) for x,t,p in zip(rows,tabs,ps)]
    return dict(total=len(rows),matches=sum(y==x[field] for y,x in zip(out,rows)),correct=sum(y==x['expected'] for y,x in zip(out,rows)))

def run(a,r):
    import nexus012r6 as m,nexus011 as lang,nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(SEED,device,threads=a.threads)
    prev,base=prior(a.previous);r['self_tests']=self_test(base)
    protected=dict(prev['protected_after'])
    for f in (a.previous/'summary.json',a.previous/'hierarchical_memory.json',Path(e.__file__),Path(d0.__file__),Path(c.__file__)):
        if str(f) in protected:CHECK(c.sha(f)==protected[str(f)],'dependency changed')
        protected[str(f)]=c.sha(f)
    r['protected_before']=protected;CHECK(all(Path(p).is_file() and c.sha(p)==h for p,h in protected.items()),'protected files changed')
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json');CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 checkpoint not promoted')
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device)
    original=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,device);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v])
    def history():
        h=c.history_probe(a,m,models,device);return {k:h[k] for k in ('total','matches')}
    r['history_before']=history();r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    CHECK(r['history_before']['total']==r['history_before']['matches'] and r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23,'historical baseline mismatch')
    # Build and freeze publication before any study. Do not construct exam until after study.
    seen={c.digest(sorted(tuple(z) for z in x['public']['edges'])) for x in prev['details']}
    old_d=c.read(a.checkpoints/'NEXUS-015D-PROCEDURAL-ACQUISITION'/'summary.json')
    seen.update(c.digest(sorted(tuple(z) for z in x['public']['edges'])) for x in old_d['details'])
    for v in prev['study'].values():
        for arm in v.values():
            seen.update(c.digest(sorted(tuple(z) for z in x['edges'])) for x in arm['selected_public_worlds'])
    for v in old_d['study'].values():
        seen.update(c.digest(sorted(tuple(z) for z in x['edges'])) for x in v['public_study_worlds'])
    lib,truth,recipes,pages=publish(base,a.seed+2,seen,a.pool)
    f=a.run/'study_library.json';c.write(f,lib);library_hash=c.sha(f);lib=c.read(f)
    r['library_sha256']=library_hash;r['library_counts']=dict(pages=len(lib['lessons']),goal_cards=len(lib['goals']),public_worlds=len(lib['worlds']),catalog_sample_pairs=sum(len(m) for v in lib['catalog'].values() for m in v['samples'].values()),goal_trace_count=sum(len(v['traces']) for v in lib['goals'].values()),goal_confirmation_count=sum(len(v['confirmation']) for v in lib['goals'].values()))
    ids=list(lib['worlds']);ps=[unpack(lib['worlds'][k]) for k in ids];ts,_=c.neural_tables(r9,models,ps,device,a.eval_batch);tabs=dict(zip(ids,ts))
    arms={};r['study']={};r['efficiency']={};hashes={}
    for name in ('adaptive','fixed','no_acquisition'):
        mem,log,stats=organize(base,lib,tabs,name,a.budget,a.max_pages);r['study'][name]=log;r['efficiency'][name]=stats
        path=a.run/(name+'_memory.json');c.write(path,mem);hashes[name]=c.sha(path);arms[name]=c.read(path)
        print(name,stats,flush=True)
    r['memory_sha256']=hashes
    er=random.Random(a.seed+30);jobs=[];spec=[];keys=list(truth)
    for k in keys:
        for n in (6,8):
            for j in range(a.exam_per_size):jobs.append(d0.world(er,n,seen,f'exam-{k}-{n}-{j}'));spec.append(('transfer',[k]))
    for j in range(a.composition):
        ks=[er.choice(keys),er.choice(sorted(base))];er.shuffle(ks);jobs.append(d0.world(er,8,seen,f'compose-{j}'));spec.append(('composition',ks))
    ts,logs=c.neural_tables(r9,models,jobs,device,a.eval_batch);rows=[];adaptive=arms['adaptive'];no_pages={k:v for k,v in adaptive.items() if k not in lib['catalog']}
    for p,t,trace,(kind,ks) in zip(jobs,ts,logs,spec):
        rows.append(dict(kind=kind,skills=ks,public=c.asdict(p),before=e.answer(base,ks,t,p.query),**{name:e.answer(mem,ks,t,p.query) for name,mem in arms.items()},prerequisites_removed=e.answer(no_pages,ks,t,p.query),hlr_removed=e.answer(adaptive,ks,{},p.query),neural_transitions=trace))
    full={k:e.resolve(base,k) for k in base};full.update(truth)
    for x,p in zip(rows,jobs):x['expected']=d0.reveal(p,tuple(itertools.chain.from_iterable(full[k] for k in x['skills'])))
    r['details']=rows;fields=('before','adaptive','fixed','no_acquisition','prerequisites_removed','hlr_removed');r['exam']={k:{f:d0.summarize([x for x in rows if k=='all' or x['kind']==k],f) for f in fields} for k in ('all','transfer','composition')}
    r['publisher_after_exam']={k:dict(program=''.join(v),**recipes[k]) for k,v in truth.items()};r['discovery_grade']={k:dict(correct=e.resolve(adaptive,k)==v,selected_pages=[p['page'] for p in r['study']['adaptive'][k]['pages']],expected_page=recipes[k]['page']) for k,v in truth.items()}
    r['015e_retention']=replay(prev['details'],r9,models,device,a.eval_batch,adaptive,'hierarchical');r['015d_retention']=replay(old_d['details'],r9,models,device,a.eval_batch,adaptive,'after')
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device);r['core_unchanged']=c.tensor_hash(models['core'])==original
    total=r['exam']['all'];r['gates']={
      'integrated_transfer':r['exam']['transfer']['adaptive']['correct']>=math.ceil(.9*r['exam']['transfer']['adaptive']['total']),
      'integrated_composition':r['exam']['composition']['adaptive']['correct']>=math.ceil(.9*r['exam']['composition']['adaptive']['total']),
      'discovery_gain':total['adaptive']['correct']>total['no_acquisition']['correct'] and total['adaptive']['correct']>total['before']['correct'],
      'prerequisite_and_hlr_dependence':total['adaptive']['correct']>total['prerequisites_removed']['correct'] and total['hlr_removed']['correct']==0,
      'reused_without_new_page':r['study']['adaptive']['GOAL-04']['status']=='VERIFIED' and not r['study']['adaptive']['GOAL-04']['pages'],
      'retention':r['history_before']==r['history_after'] and r['dr2_before']==r['dr2_after'] and r['core_unchanged'] and all(r[k]['matches']==r[k]['total'] for k in ('015d_retention','015e_retention')),
      'frozen_publication_and_exam_memory':c.sha(f)==library_hash and all(c.sha(a.run/(k+'_memory.json'))==v for k,v in hashes.items())}
    r['status']='SYSTEM_PREREQUISITE_DISCOVERY_PASS' if all(r['gates'].values()) else 'SYSTEM_PREREQUISITE_DISCOVERY_NOT_DEMONSTRATED'
    print('EXAM',total,'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015F-PREREQUISITE-DISCOVERY'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015E-HIERARCHICAL-LEARNING'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--pool',type=int,default=12);p.add_argument('--budget',type=int,default=6);p.add_argument('--max-pages',type=int,default=4);p.add_argument('--exam-per-size',type=int,default=8);p.add_argument('--composition',type=int,default=32);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--threads',type=int,default=4);p.add_argument('--self-test',action='store_true');a=p.parse_args()
    CHECK(2<=a.budget<=a.pool<=32 and 1<=a.max_pages<=8 and 2<=a.exam_per_size<=32 and 8<=a.composition<=128 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1<=a.threads<=16,'invalid limits')
    if a.self_test:self_test(prior(a.previous)[1]);return
    a.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();r=dict(stage='NEXUS-015F',status='BLOCKED',weight_updates=0,new_parameters=0,production_promotion=False,configuration=vars(a)|{'run':str(a.run),'previous':str(a.previous),'checkpoints':str(a.checkpoints)},limits=['Fixed synthetic library, not live internet or human-authored teaching. Publisher generates all demonstrations before study; no interactive oracle.','Goal cards expose intermediate trace states but not the missing skill identity, procedure, or lesson ID. Catalog matching and hypothesis enumeration are deterministic host infrastructure.','Catalog previews are shared public observation tables; count their evidence separately from selected lesson demonstrations. All arms use the same material and page cap; fixed can spend less.','HLR and verifier predict primitive transitions; no natural language parser gate. DR2 retained and retested.','All published worlds are evaluated by HLR upfront; this measures acquisition quality, not compute savings.','Exam contains no demonstrations; labels computed only after predictions. No individual component promotion gate.'])
    try:run(a,r)
    except Exception as ex:r.update(status='ERROR',error=str(ex),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-start;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for f in ('study_library.json','adaptive_memory.json','fixed_memory.json','no_acquisition_memory.json'):
                if (a.run/f).is_file():z.write(a.run/f,f)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
