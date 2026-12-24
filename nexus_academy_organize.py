"""NEXUS-015A: evidence-guided study organization, not an arithmetic tutor.
Uses the exact NEXUS-015 source snapshots and frozen validated TRIL checkpoints.
Domain adapter: CNXML -> resource cards and formative probes. Generic planner:
feedback -> goal -> neural evidence verification -> resource selection -> memory.
No exam answers, arithmetic solver, new parameters, or weight updates in planning.
Run from TRIL-Nexus with the same environment as NEXUS-015.
"""
import argparse, collections as C, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus_academy_math_baseline as b

SEED=150101
require,read,write,sha,digest=b.require,b.read,b.write,b.sha,b.digest

def study_tree(data):
    root=b.xml(data)
    for parent in list(root.iter()):
        for child in list(parent):
            if b.cls(child,'section-exercises'):
                parent.remove(child)
    return root

def load_snapshots(path):
    # Only source manifest/status are used by the organizer; historical exam details
    # are not passed to it. Exact snapshots, no live-source drift.
    old=read(path/'summary.json')
    require(old['stage']=='NEXUS-015-MATH-BASELINE' and old['status']=='BASELINE_COMPLETE' and old['protected_unchanged'],'invalid baseline')
    snapshots={};protected={str(path/'summary.json'):sha(path/'summary.json')}
    for meta in old['acquisition']:
        name=meta['source'];require(re.fullmatch(r'collection|m\d+',name),'unsafe source name')
        p=path/'acquired'/(name+'.snapshot');require(p.is_file() and sha(p)==meta['sha256'],'source snapshot mismatch '+name)
        snapshots[name]=p;protected[str(p)]=sha(p)
    require(set(snapshots)=={'collection',*[x['id'] for x in old['modules']]},'snapshot manifest mismatch')
    manifest={k:old[k] for k in ('modules','source_counts','exam_sample_counts','acquisition')}
    return snapshots,protected,manifest

def source_adapter(snapshots,manifest,per_skill=3):
    """The only math-specific adapter. No final exercise subtree is read here."""
    facts=[];rules=[];notes={};titles={m['id']:m['title'] for m in manifest['modules']}
    for mod in titles:
        f,r,e,_,n=b.source_material(study_tree(snapshots[mod].read_bytes()),mod)
        require(not e,'exam subtree survived stripping');facts.extend(f);rules.extend(r);notes[mod]=n
    facts=b.unique(facts,['expr','value']);rules=b.unique(rules,['lhs','rhs'])
    require(len(facts)==manifest['source_counts']['study_claims'] and len(rules)==manifest['source_counts']['source_rules'],'study extraction drift')
    skills=sorted({f['expr'][1] for f in facts}|{r['lhs'][1] for r in rules})
    # Hold out complete expression groups from worked material for formative feedback.
    # Never use the final textbook exam for choosing lessons or parameters.
    rng=random.Random(SEED);reserved=set();probes=[];groups=C.defaultdict(list)
    for f in facts:groups[tuple(f['expr'])].append(f)
    for skill in skills:
        keys=sorted(k for k,v in groups.items() if k[1]==skill and len({f['value'] for f in v})==1)
        rng.shuffle(keys);require(len(keys)>=3,'insufficient formative material '+skill)
        for key in keys[:min(per_skill,len(keys)-2)]:
            f=groups[key][0];reserved.add(key);probes.append(dict(id=digest(['formative',key]),skill=skill,expr=list(key),answer=f['value'],source=f['source']))
    pool=[f for f in facts if tuple(f['expr']) not in reserved];blocks={};cards=[]
    def add(skill,mod,kind,rr):
        rid=digest([skill,mod,kind,rr])[:20];require(rid not in blocks,'duplicate resource')
        title=titles[mod];blocks[rid]=dict(facts=rr if kind=='worked_examples' else [],rules=rr if kind=='symbolic_properties' else [],source=mod)
        # Catalog metadata is visible; actual equations and keys are not in cards.
        cards.append(dict(id=rid,skill=skill,title=title,kind=kind,source=mod,count=len(rr)))
    grouped=C.defaultdict(list)
    for f in pool:grouped[(f['expr'][1],f['source'].split(':')[0],'worked_examples')].append(f)
    for r in rules:grouped[(r['lhs'][1],r['source'].split(':')[0],'symbolic_properties')].append(r)
    for (skill,mod,kind),rr in sorted(grouped.items()):
        for i in range(0,len(rr),3):add(skill,mod,kind,rr[i:i+3])
    require(not any(tuple(f['expr']) in reserved for block in blocks.values() for f in block['facts']),'formative leakage')
    require(sum(len(x['facts']) for x in blocks.values())==len(pool) and sum(len(x['rules']) for x in blocks.values())==len(rules),'resource loss')
    return cards,blocks,probes,notes,skills

class StudyMemory:
    def __init__(self):self.facts=[];self.rules=[];self.selected=[]
    def reveal(self,rid,blocks):
        require(rid not in self.selected and rid in blocks,'invalid or duplicate acquisition')
        x=blocks[rid];self.facts=b.unique(self.facts+x['facts'],['expr','value']);self.rules=b.unique(self.rules+x['rules'],['lhs','rhs']);self.selected.append(rid)
    def serial(self):return dict(selected=list(self.selected),facts=self.facts,rules=self.rules)

def priority(feedback,available,attempts):
    """Generic transparent scheduler: unresolved formative evidence, then fairness.
    Does not contain arithmetic, subject names, or a prescribed lesson order."""
    eligible=sorted({x['skill'] for x in available})
    if not eligible:return None
    # Normalize by probe count; prefer less-visited goals at equal deficit.
    # A mastered formative slice is not certification of the whole subject.
    return max(eligible,key=lambda k:(1-feedback[k]['verified']/max(1,feedback[k]['total']),1-feedback[k]['correct']/max(1,feedback[k]['total']),-attempts.get(k,0),-eligible.index(k)))

def shortlist(cards,skill,seed):
    rng=random.Random(seed);relevant=[c for c in cards if c['skill']==skill];other=[c for c in cards if c['skill']!=skill]
    rng.shuffle(relevant);rng.shuffle(other)
    # Retrieval only. Include relevant and irrelevant choices; no answer keys.
    # At most five candidates matches the validated HLR graph interface.
    picked=relevant[:3]+other[:2];rest=[c for c in relevant[3:]+other[2:] if c not in picked];picked+=rest[:5-len(picked)];rng.shuffle(picked)
    return picked

def plan_item(skill,cards,seed):
    if not cards:return None
    options=[c['id'] for c in cards];q=[skill,'study_resource','available']
    graphs=[b.graph(q,dict(expr=[c['skill'],'study_resource','available'],value=c['id'],source=c['source']+':'+c['id']),options,seed+i) for i,c in enumerate(cards)]
    title=next((c['title'] for c in cards if c['skill']==skill),skill)
    return dict(graphs=graphs,options=options,query='I need to study '+title+' '+skill,texts=[c['title']+' '+c['kind'].replace('_',' ')+' '+c['skill'] for c in cards])

def neural_choice(item,decision,semantic_scores,experience=None):
    """HLR decides which resource metadata supports the current goal.
    Semantic ranking breaks ties between multiple supported resources.
    No deterministic reachability or perfect-parse gate in live selection."""
    pairs=decision['pairs'];n=len(item['options']);require(len(semantic_scores)==n,'semantic output mismatch')
    known=bool(pairs) and all(len(branch)==n and all(len(v)==3 and all(t in (2,16) for t in v) for v in branch) for branch in pairs)
    supported=[i for i in range(n) if any(all(v==2 for v in branch[i]) for branch in pairs)] if known else []
    semantic=max(range(n),key=lambda i:semantic_scores[i]);experience=[0.0]*n if experience is None else list(experience);require(len(experience)==n,'experience size')
    # Empirical gain learned from earlier formative feedback. It may change
    # the ranking, but cannot turn an unsupported resource into a verified one.
    choice=max(supported,key=lambda i:semantic_scores[i]+experience[i]) if supported else None
    return dict(selected=item['options'][choice] if choice is not None else None,supported=[item['options'][i] for i in supported],semantic_only=item['options'][semantic],state='VERIFIED_RESOURCE' if choice is not None else 'NEED_EVIDENCE',parser_ok=decision.get('parser_ok'),pairs=pairs,semantic_scores=list(map(float,semantic_scores)),experience_bonus=experience)

class Runtime:
    def __init__(self,a,report):
        import torch, nexus011 as lang, nexus012r6 as m, nexus014a as academy, nexus014dr2 as dr
        import nexus014academy_dr2r1a as prev_impl, nexus_academy_learn as learn
        from nexus.learning import setup,device_for
        from nexus.checkpoint import load
        self.torch,self.lang,self.m,self.academy,self.dr,self.impl,self.learn=torch,lang,m,academy,dr,prev_impl,learn
        self.br3=prev_impl.base.br3;self.d=device_for(a.device);self.a=a;setup(SEED,self.d,threads=2)
        prev=read(a.dr2/'summary.json');cp=a.dr2/'selected.pt';parent=read(a.parent/'summary.json');sp=a.parent/'selected_available_a1.pt'
        require(prev['stage']=='NEXUS-014DR2' and prev['global_promotion'] and all(prev['gates'].values()) and prev['protected_unchanged'],'DR2 not promoted');require(parent['stage']=='NEXUS-014-ACADEMY-A1' and parent['status']=='AVAILABLE_CURRICULUM_PASS' and parent['protected_unchanged'],'A1 parent invalid');require(sha(cp)==prev['candidate_sha256'] and sha(sp)==parent['selected_sha256'],'parent hash mismatch')
        protected=report['protected_before'];protected.update(prev['protected_after']);protected.update(parent['protected_after']);protected.update({str(cp):sha(cp),str(sp):sha(sp),str(a.parent/'summary.json'):sha(a.parent/'summary.json'),str(a.dr2/'summary.json'):sha(a.dr2/'summary.json')})
        require(all(Path(p).is_file() and sha(p)==h for p,h in protected.items()),'protected state mismatch')
        self.parser=dr.load_candidate(cp,self.d);self.parser.eval().requires_grad_(False);self.models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),self.d)
        for v in self.models.values():v.eval().requires_grad_(False)
        r2=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);protected.update(r2.inputs);require(all(Path(p).is_file() and sha(p)==h for p,h in protected.items()),'R2 provenance mismatch');self.mem=r2.obj('anchor_labels.json')['words'];self.model=academy.cart.encode_model(r2.checkpoint('direct_candidate.pt')['state'],self.d);state=load(sp);require(state['parser_parent_sha256']==sha(cp),'parser parent mismatch');self.model.load_state_dict(state['model'],strict=True);self.model.eval().requires_grad_(False)
        old_train,old_dev,old_exam=dr.c.old_rows(lang);control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
        for li,(l,ss) in enumerate(control.items()):
            s,_,_=dr.evaluate_system(lang,m,self.models,self.parser,ss['exam'],self.d,a.eval_batch,90000+li*10000);controlled[l]=learn.compact(s)
        doc=dr.document_exam(lang,m,self.models,self.parser,control,self.d,a.eval_batch,24);report['dr2_regression']={'correct':sum(v['correct'] for v in controlled.values()),'documents':doc['hybrid_exact']};require(all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact'],'DR2 regression');print('DR2 REGRESSION',report['dr2_regression'],flush=True)
    def infer(self,rows):
        with self.torch.no_grad():return self.learn.infer(rows,self.lang,self.parser,self.m,self.models,self.d,self.a.eval_batch,self.dr.cr1.neural_solve,self.impl.parse_graphs)
    def choose(self,skill,cards,step,experience):
        item=plan_item(skill,cards,SEED+step*17);q=dict(id=digest(['plan',step,skill,[c['id'] for c in cards]]),recipe='organization',item=item)
        dec=self.infer([q])[q['id']]
        with self.torch.no_grad():scores=self.learn.logits(self.model,self.academy.r1,[q],self.d,self.torch,self.mem,self.br3)[0].cpu().tolist()
        return neural_choice(item,dec,scores,experience)
    def evaluate(self,items,memory,label):
        public=[dict(id=e['id'] if label=='formative' else digest([label,i,e['expr'],e['source']]),expr=e['expr']) for i,e in enumerate(items)]
        rows=[dict(id=p['id'],recipe=e['expr'][1],group=p['id'],item=b.build(p,memory.facts,memory.rules),expr=e['expr'],source=e['source']) for p,e in zip(public,items)]
        dec=self.infer(rows)
        # Grading labels attached only after graph construction and neural routing.
        graded=[dict(r,expected=[e['answer']]) for r,e in zip(rows,items)]
        ans=self.learn.assess(self.model,self.academy.r1,graded,dec,self.d,self.torch,self.mem,self.br3,self.a.batch)
        return b.score(graded,ans,dec)

def feedback_from(result,skills):
    # Return only aggregate formative feedback, not solutions or exam keys.
    out={k:dict(total=0,correct=0,unknown=0,verified=0) for k in skills}
    for r in result['details']:
        c=out[r['expr'][1]];c['total']+=1;c['correct']+=int(r['correct']);c['unknown']+=int(r['hlr'] is None);c['verified']+=int(r['hlr_correct'])
    return out

class ResourceExperience:
    """Subject-independent, external empirical policy memory; no neural weights."""
    def __init__(self):self.stats=C.defaultdict(lambda:[0,0.0])
    def bonus(self,card):
        n,total=self.stats[card['kind']];return 2.0*total/(n+1)
    def observe(self,kind,before,after):
        gain=(after['verified']-before['verified'])/max(1,after['total']);n,total=self.stats[kind];self.stats[kind]=[n+1,total+gain];return gain
    def serial(self):return {k:dict(trials=n,total_verified_gain=v,smoothed_utility=v/(n+1)) for k,(n,v) in self.stats.items()}

def organize(runtime,cards,blocks,probes,skills,budget):
    memory=StudyMemory();experience=ResourceExperience();attempts=C.Counter();trace=[];available=list(cards);byid={c['id']:c for c in cards}
    before=runtime.evaluate(probes,memory,'formative');fb=feedback_from(before,skills);initial=copy.deepcopy(fb)
    for step in range(budget):
        skill=priority(fb,available,attempts)
        if skill is None:break
        options=shortlist(available,skill,SEED+step);attempts[skill]+=1
        decision=runtime.choose(skill,options,step,[experience.bonus(c) for c in options]);rid=decision['selected'];rec=dict(step=step,goal=skill,feedback_before=copy.deepcopy(fb),candidates=[c['id'] for c in options],decision=decision)
        if rid is not None:
            require(rid in {c['id'] for c in options},'noncandidate selection');rec['relevant']=byid[rid]['skill']==skill;memory.reveal(rid,blocks);available=[c for c in available if c['id']!=rid]
            result=runtime.evaluate(probes,memory,'formative');new=feedback_from(result,skills);rec['observed_verified_gain']=experience.observe(byid[rid]['kind'],fb[skill],new[skill]);fb=new
        else:rec['relevant']=None
        rec['experience_after']=experience.serial();rec['feedback_after']=copy.deepcopy(fb);rec['facts']=len(memory.facts);rec['rules']=len(memory.rules);trace.append(rec)
        print('STUDY',step+1,'goal',skill,'selection',rid,'feedback',fb[skill],flush=True)
    after=runtime.evaluate(probes,memory,'formative');return memory,trace,initial,feedback_from(after,skills),experience.serial()

def final_exam(snapshots,manifest):
    """Called only after the plan and all control memories have been frozen."""
    facts=[];exam=[]
    for mod in [m['id'] for m in manifest['modules']]:
        f,_,e,_,_=b.source_material(b.xml(snapshots[mod].read_bytes()),mod);facts+=f;exam+=e
    facts=b.unique(facts,['expr','value']);exam=b.unique(exam,['expr','answer']);keys=C.defaultdict(set)
    for e in exam:keys[tuple(e['expr'])].add(e['answer'])
    known={tuple(f['expr']) for f in facts};held=[e for e in exam if len(keys[tuple(e['expr'])])==1 and tuple(e['expr']) not in known]
    sample=[];rng=random.Random(b.SEED)
    for op in '+-*/':
        pool=[e for e in held if e['expr'][1]==op];rng.shuffle(pool);sample+=pool[:manifest['exam_sample_counts'].get(op,0)]
        # Baseline consumes RNG for the recall sample after each operation.
        fpool=[f for f in facts if f['expr'][1]==op];rng.shuffle(fpool)
    require(len(sample)==sum(manifest['exam_sample_counts'].values()),'exam sample mismatch');return sample

def run(a,report):
    snapshots,protected,manifest=load_snapshots(a.baseline);report['protected_before']=protected
    cards,blocks,probes,notes,skills=source_adapter(snapshots,manifest,a.probes_per_skill)
    report['inventory']={'resources':len(cards),'skills':skills,'formative_probes':len(probes),'study_facts':sum(len(v['facts']) for v in blocks.values()),'study_rules':sum(len(v['rules']) for v in blocks.values()),'source_paragraphs':sum(map(len,notes.values())),'source_notes_parsed_as_rules':0}
    write(a.run/'catalog.json',cards);print('INVENTORY',report['inventory'],flush=True)
    runtime=Runtime(a,report);memory,trace,initial,after,experience=organize(runtime,cards,blocks,probes,skills,a.budget)
    write(a.run/'study_memory.json',dict(memory.serial(),organization_experience=experience));write(a.run/'organization_trace.json',trace)
    report['organization']={'attempts':len(trace),'acquired':len(memory.selected),'relevant_selections':sum(t['relevant'] is True for t in trace),'abstentions':sum(t['decision']['selected'] is None for t in trace),'semantic_only_relevant':sum(next(c['skill'] for c in cards if c['id']==t['decision']['semantic_only'])==t['goal'] for t in trace),'hlr_changed_semantic':sum(t['decision']['selected'] is not None and t['decision']['selected']!=t['decision']['semantic_only'] for t in trace),'initial_feedback':initial,'final_feedback':after,'organization_experience':experience,'trace':trace,'facts_acquired':len(memory.facts),'rules_acquired':len(memory.rules)}
    # Same resource budget controls, selected without final exam labels.
    n=len(memory.selected);fixed=StudyMemory();random_memory=StudyMemory()
    for c in cards[:n]:fixed.reveal(c['id'],blocks)
    shuffled=list(cards);random.Random(SEED+999).shuffle(shuffled)
    for c in shuffled[:n]:random_memory.reveal(c['id'],blocks)
    frozen={k:v.serial() for k,v in [('organized',memory),('fixed_order',fixed),('random_order',random_memory)]};write(a.run/'frozen_plans.json',frozen);report['plan_sha256']=sha(a.run/'frozen_plans.json')
    exam=final_exam(snapshots,manifest)
    # Verify exact historical question set after the plans have been frozen.
    old=read(a.baseline/'summary.json')['heldout_exam'];require([(e['expr'],e['source'],e['answer']) for e in exam]==[(e['expr'],e['source'],e['expected']) for e in old['details']],'historical exam mismatch')
    report['baseline_exam']={'correct':old['correct'],'total':old['total'],'candidate_contains_answer':old['candidate_contains_answer']};report['exams']={}
    for label,mem in [('organized',memory),('fixed_order',fixed),('random_order',random_memory)]:
        # Use the same ID generation/seed as baseline for all arms.
        result=runtime.evaluate(exam,mem,'heldout_exam');report['exams'][label]=result;print('EXAM',label,result['correct'],'/',result['total'],'candidate coverage',result['candidate_contains_answer'],flush=True)
    require(sha(a.run/'frozen_plans.json')==report['plan_sha256'],'plan altered during exam');report['status']='ORGANIZATION_EVALUATED'

def self_test():
    cards=[dict(id='one',skill='a',title='Topic A',kind='worked_examples',source='s1',count=1),dict(id='two',skill='b',title='Topic B',kind='symbolic_properties',source='s2',count=1)]
    fb={'a':dict(total=3,correct=1,unknown=2,verified=1),'b':dict(total=3,correct=3,unknown=0,verified=3)}
    assert priority(fb,cards,{})=='a';assert priority(fb,[cards[1]],{})=='b';assert priority(fb,[],{}) is None
    item=plan_item('a',cards,SEED)
    def reach(es,start,goal):
        pending=[start];seen=set()
        while pending:
            u=pending.pop()
            if u==goal:return True
            if u in seen:continue
            seen.add(u);pending.extend(y for x,y in es if x==u and y not in seen)
        return False
    pairs=[[[2 if reach(g['edges'],c,t) else 16 for t in g['goals']] for c in g['candidates']] for g in item['graphs']]
    dec={'pairs':pairs,'parser_ok':False};out=neural_choice(item,dec,[0.,1.]);assert out['selected']=='one' and out['semantic_only']=='two'
    assert neural_choice(item,{'pairs':[],'parser_ok':False},[0.,1.])['selected'] is None
    assert neural_choice(item,{'pairs':[[[99]*3,[99]*3]]},[0.,1.])['selected'] is None
    # Counterfactual of neural output: no hidden graph oracle may overwrite it.
    assert neural_choice(item,{'pairs':[[[16]*3,[2]*3]]},[0.,1.])['selected']=='two'
    blocks={'one':dict(facts=[dict(expr=['2','+','3'],value='5')],rules=[]),'two':dict(facts=[],rules=[dict(lhs=['a','+','0'],rhs=['a'])])};m=StudyMemory();m.reveal('one',blocks);assert len(m.facts)==1 and not m.rules
    try:m.reveal('one',blocks);raise AssertionError('duplicate resource accepted')
    except ValueError:pass
    root=study_tree(b'<document><para>study</para><section class="section-exercises"><para>secret</para></section></document>');assert 'secret' not in b.text(root)
    assert len(shortlist(cards,'a',SEED))==2
    ex=ResourceExperience();assert ex.bonus(cards[0])==0;assert ex.observe(cards[0]['kind'],fb['a'],dict(total=3,verified=3))>0;assert ex.bonus(cards[0])>0;assert neural_choice(item,dec,[0.,1.],[0.,100.])['selected']=='one'
    print('SELF-TEST PASS: scheduling, resource graph, HLR ablation/counterfactual, parser failure, memory, exam isolation',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015A-ORGANIZE'));p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-015-MATH-BASELINE'));p.add_argument('--dr2',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--parent',type=Path,default=Path('runs/NEXUS-014-ACADEMY-A1'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--budget',type=int,default=12);p.add_argument('--probes-per-skill',type=int,default=3);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--self-test',action='store_true');a=p.parse_args();self_test()
    if a.self_test:return
    require(1<=a.budget<=64 and 1<=a.probes_per_skill<=5 and 1<=a.batch<=32 and 1<=a.eval_batch<=64,'invalid budgets');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-015A-ORGANIZE',status='BLOCKED',new_parameters=0,weight_updates=0,limits=['Frozen model: learning here means acquisition and organization in external study memory, including empirical resource-type utility estimated from formative feedback, not neural plasticity.','Human-selected initial subject and textbook; source adapter and goal scheduler deterministic. HLR verifies catalog relations; semantic encoder selects among supported resources. Not unrestricted autonomous planning.','All resource metadata derives from study-only XML; final textbook exam excluded until plans are frozen. Formative probes are reserved worked examples, not independent generalization evidence.','No arithmetic algorithm added; baseline answer shortlist limitation remains. Source prose is retained in original snapshots but not interpreted as executable rules.','Random and fixed-order controls acquire the same number of resource blocks (not necessarily identical fact counts); historical baseline used all study facts, so it is a reference, not a budget-matched control.','Resource relevance is measured against the same source metadata used to build the graph, not an independent semantic interpretation test.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);zpath=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            if (a.run/'organization_trace.json').is_file():z.write(a.run/'organization_trace.json','organization_trace.json')
            if (a.run/'catalog.json').is_file():z.write(a.run/'catalog.json','catalog.json')
        print(report['status'],'REPORT',zpath,flush=True)
    if report['status']!='ORGANIZATION_EVALUATED':raise SystemExit(1)
if __name__=='__main__':main()
