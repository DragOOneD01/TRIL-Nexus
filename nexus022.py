"""Frozen Academy bidirectional retrieval + native HRL execution. Not a text generator."""
import argparse, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
import nexus021 as base
import nexus021r1 as composition
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-022-BIDIRECTIONAL-ACADEMY'
SEED=220022

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def sig(p):return digest({k:p[k] for k in ('rule_id','bindings')})
def canonical(p):return ' '.join([p['rule_id'].replace('_',' '),*(str(k).replace('_',' ')+' '+str(v).replace('_',' ') for k,v in sorted(p['bindings'].items()))])
def bank_for(rows,cues):
    bank={}
    for r in rows:
        p=r['public'];k=sig(p);e=bank.setdefault(k,dict(key=k,cue=cues[k]['train'],canonical=canonical(p),contracts={}))
        e['contracts'][r['recipe_id']]={x:p[x] for x in ('operation','rule_id','query_relation','bindings','subject_kind')}
    return [bank[k] for k in sorted(bank)]
def recover(e,context):
    # Only independently supplied subject/type; never gold rule or bindings.
    opts=[(rid,c) for rid,c in e['contracts'].items() if c['subject_kind']==context['subject_kind']]
    if len(opts)!=1:return None
    rid,c=opts[0];return rid,{**c,'subject':context['subject']}
def pick(scores):
    order=sorted(range(len(scores)),key=lambda i:(-scores[i],i));i=order[0];margin=scores[i]-scores[order[1]] if len(order)>1 else 2.
    return dict(index=i if margin>1e-6 else None,score=scores[i],margin=margin)
class Encoder:
    def __init__(self,model,r1,br3,torch,d,mem,batch):self.model,self.r1,self.br3,self.torch,self.d,self.mem,self.batch=model,r1,br3,torch,d,mem,batch
    def vectors(self,texts):
        out=[];t=self.torch
        with t.no_grad():
            for i in range(0,len(texts),self.batch):
                chunk=texts[i:i+self.batch];require(all(0<len(self.r1.tokenize(x))<=self.r1.TOKENS for x in chunk),'Academy input length unsupported')
                _,v=self.br3.vectors(self.model,self.br3.pack(self.r1,chunk,self.d,self.mem));out.append(t.nn.functional.normalize(v,dim=-1).cpu())
        return t.cat(out)
class Grounder:
    def __init__(self,enc,bank):
        require(len(bank)>=2,'insufficient distinct study signatures');self.enc=enc;self.bank=bank;self.keys=[x['key'] for x in bank];self.cues=enc.vectors([x['cue'] for x in bank]);self.native=enc.vectors([x['canonical'] for x in bank])
    def forward(self,texts,method):return [pick(v) for v in (self.enc.vectors(texts)@(self.cues if method=='study_cue' else self.native).T).tolist()]
    def exam(self,rows,cues,split):
        keys=sorted({sig(r['public']) for r in rows});texts=[cues[k][split] for k in keys];out={};study_texts={x['cue'].casefold().strip() for x in self.bank};novel=[t.casefold().strip() not in study_texts for t in texts]
        for method in ('study_cue','canonical'):
            pp=self.forward(texts,method);out[method]=dict(total=len(keys),covered=sum(k in self.keys for k in keys),correct=sum(x['index'] is not None and self.keys[x['index']]==k for k,x in zip(keys,pp)),novel_total=sum(novel),novel_correct=sum(n and x['index'] is not None and self.keys[x['index']]==k for k,x,n in zip(keys,pp,novel)),rows=[dict(expected=k,predicted=None if x['index'] is None else self.keys[x['index']],score=x['score'],margin=x['margin']) for k,x in zip(keys,pp)])
        return out
    def reverse_exam(self):
        pp=[pick(v) for v in (self.native@self.cues.T).tolist()];ii=[i for i,x in enumerate(pp) if x['index'] is not None];back=self.forward([self.bank[pp[i]['index']]['cue'] for i in ii],'canonical') if ii else []
        return dict(total=len(pp),correct=sum(x['index']==i for i,x in enumerate(pp)),roundtrip_correct=sum(pp[i]['index']==i and x['index']==i for i,x in zip(ii,back)),rows=[dict(expected=self.keys[i],retrieved=None if x['index'] is None else self.keys[x['index']],margin=x['margin']) for i,x in enumerate(pp)])
def brief(x):return {k:v for k,v in x.items() if k!='rows'}
def reverse_result(enc,bank,item,subject,w,cache):
    # Original Academy training pairs cue + Item context with candidate role text.
    # Start from the ACTUAL native winner, not the expected answer.
    key=tuple(subject)
    if key not in cache:
        texts=[b['cue']+' Item: '+' '.join(subject) for b in bank]
        idx=[i for i,t in enumerate(texts) if 0<len(enc.r1.tokenize(t))<=enc.r1.TOKENS]
        cache[key]=(idx,enc.vectors([texts[i] for i in idx]) if idx else None)
    idx,q=cache[key]
    if not idx:return dict(signature=None,roundtrip=False)
    v=enc.vectors(item['texts']);p=pick((v[w:w+1]@q.T)[0].tolist())
    if p['index'] is None:return dict(signature=None,roundtrip=False,margin=p['margin'])
    i=p['index'];back=pick((q[i:i+1]@v.T)[0].tolist())
    return dict(signature=bank[idx[i]]['key'],roundtrip=back['index']==w,margin=p['margin'])

def live_exam(rows,entries,ev,rt,parser,lang,m,dr,prev,learn,encoders,bank,report):
    native=[];retrieved=[];meta=[];caches={k:{} for k in encoders}
    for r,e in zip(rows,entries):
        p=r['public'];native.append(dict(id=r['id'],item=ev.build(p,r['recipe_id'])))
        ctx={k:p[k] for k in ('subject','subject_kind')};chosen=recover(e,ctx) if e else None
        retrieved.append(dict(id=r['id'],item=ev.build(chosen[1],chosen[0]) if chosen else None));meta.append(dict(id=r['id'],contract_exact=chosen is not None and chosen[0]==r['recipe_id'] and chosen[1]==p))
    for name,rr in [('native',native),('from_text',retrieved)]:
        results=[]
        for i in range(0,len(rr),16):
            chunk=rr[i:i+16];out=learn.infer(chunk,lang,parser,m,rt.models,rt.d,rt.a.batch,dr.cr1.neural_solve,prev.parse_graphs)
            for j,row in enumerate(chunk,i):
                x=out[row['id']];w=x['winner'];item=row['item'];answer=item['options'][w] if w is not None and item is not None else None
                rendered=item['texts'][w] if answer is not None else None
                reversals={}
                if answer is not None:
                    for k,enc in encoders.items():
                        z=reverse_result(enc,bank,item,rows[j]['public']['subject'],w,caches[k]);z['signature_exact']=z['signature']==sig(rows[j]['public']);reversals[k]=z
                results.append(dict(**meta[j],resolved=answer is not None,correct=answer is not None and answer in rows[j]['expected_any_of'],state=x['state'],pairs=x['pairs'],parser_ok=x['parser_ok'],answer_hash=digest(answer) if answer is not None else None,source_render_hash=digest(rendered) if rendered is not None else None,result_reverse=reversals))
                if answer is not None and name=='from_text' and j<3:
                    print('  LOCAL source-backed response fragment:',rendered,'(not generated)',flush=True)
            print('ACADEMY LIVE',name,min(i+16,len(rr)),'/',len(rr),'correct',sum(x['correct'] for x in results),flush=True)
        report[name]=dict(total=len(results),correct=sum(x['correct'] for x in results),joint_contract_and_answer=sum(x['correct'] and x['contract_exact'] for x in results) if name=='from_text' else sum(x['correct'] for x in results),resolved=sum(x['resolved'] for x in results),contract_exact=sum(x['contract_exact'] for x in results) if name=='from_text' else len(results),result_reverse={k:dict(total=len(results),resolved=sum(k in x['result_reverse'] for x in results),strict_signature=sum(x['result_reverse'].get(k,{}).get('signature_exact',False) and x['correct'] for x in results),roundtrip=sum(x['result_reverse'].get(k,{}).get('roundtrip',False) and x['correct'] for x in results)) for k in encoders},rows=results)
# NEW teacher-authored goal examples; not historic Academy lessons.
GOALS={
 'prefix':('Trace the initial sequence of links.','Find the first segment of the journey.'),
 'program':('Infer the operation sequence from demonstrations.','Discover the procedure illustrated by the examples.'),
 'endpoint':('Find the verified endpoint after applying the procedure.','Determine the destination of the demonstrated operations.'),
 'distance':('Calculate the number of links to the target.','Determine the length of the route.'),
 'cost':('Calculate the total travel expense using the rate.','Determine the amount paid for the journey.'),
 'formal_answer':('Evaluate the mathematical expression.','Compute the result of the arithmetic formula.')}
EXAM={
 'prefix':('Which places are visited in the opening section?','List the early transitions in order.'),
 'program':('What sequence of instructions explains these demonstrations?','Work out the underlying transformation.'),
 'endpoint':('Where do the inferred operations ultimately take me?','Give the checked final state of the procedure.'),
 'distance':('How many connections must be traversed to reach the goal?','What is the shortest travel length?'),
 'cost':('How much will I have to pay for the entire route?','Give the overall charge.'),
 'formal_answer':('What is the value of the supplied calculation?','Solve the arithmetic problem in the context.')}
class GoalGrounder:
    def __init__(self,e):self.e=e;self.keys=list(GOALS);self.v=e.vectors([t for k in self.keys for t in GOALS[k]])
    def predict(self,texts):
        x=self.e.vectors(texts);pp=(x@self.v.T).reshape(len(texts),len(self.keys),2).amax(-1);out=[]
        for row in pp.tolist():
            z=pick(row);out.append(dict(**z,goal=None if z['index'] is None else self.keys[z['index']]))
        return out

def goal_transfer(rt,enc,a,report):
    rows=base.cases(rt.c,rt.r9,12,SEED+104);rt.store(rows);composer=composition.Composer(rt);tests=[(k,t) for k,ts in EXAM.items() for t in ts];report['retrieval']={}
    for name,e in enc.items():
        pp=GoalGrounder(e).predict([t for k,t in tests]);report['retrieval'][name]=dict(total=len(tests),correct=sum(x['goal']==k for (k,t),x in zip(tests,pp)),rows=[dict(prompt=t,expected=k,**x) for (k,t),x in zip(tests,pp)])
    results=[]
    for i,(r,q) in enumerate(zip(rows,report['retrieval']['academy']['rows'])):
        p=r['public'];g=r['gold'];goal=q['expected'];pred=q['goal'];expr='2*3' if a.smoke or i%2 else '2+3*4';expected={'prefix':g['prefix'],'program':g['program'],'endpoint':g['typed_end'],'distance':g['distance'],'cost':{'state':'unreachable' if g['cost'] is None else 'value','answer':g['cost']},'formal_answer':6 if expr=='2*3' else 14}[goal]
        native=composer.run(p,goal,expr,False,'neural',SEED+i);z=composer.run(p,pred,expr,False,'neural',SEED+i) if pred else None
        good=native['status']=='resolved' and native['result']==expected;ok=pred==goal and z is not None and z['status']=='resolved' and z['result']==expected
        results.append(dict(**q,expression=expr,native_correct=good,end_to_end_correct=ok,native=native,actual=z));print('GOAL',q['prompt'],'->',pred,'result',None if z is None else z['result'],'correct',ok,flush=True)
    report.update(total=len(results),native_correct=sum(x['native_correct'] for x in results),end_to_end_correct=sum(x['end_to_end_correct'] for x in results),rows=results)
    if a.console:
        p=rows[0]['public'];g=GoalGrounder(enc['academy']);expr='2*3' if a.smoke else '2+3*4';report['console']=[]
        print('Structured world preloaded. Ask for one of the catalog goals; no arbitrary expression extraction. Type quit.\nContext:',json.dumps(p),'expression:',expr,flush=True)
        while True:
            try:t=input('goal> ').strip()
            except (EOFError,KeyboardInterrupt):break
            if t.lower() in ('quit','exit'):break
            if not t:continue
            try:
                x=g.predict([t])[0];pred=x['goal'];z=composer.run(p,pred,expr,False,'neural',SEED+100) if pred else None
                print('Candidate objective:',pred,'cosine',round(x['score'],4),'margin',round(x['margin'],4),'(forced catalog retrieval, not calibrated)',flush=True)
                if z:print('Native result:',z['result'],'status:',z['status'],'actions:',[e['selected'] for e in z['events']],flush=True)
                report['console'].append(dict(prompt=t,retrieval=x,actual=z))
            except (ValueError,RuntimeError) as e:print('Input not processed:',e,flush=True)

def smoke_bank():
    rows=[];cues={}
    for i in range(3):
        p=dict(rule_id='rule_'+str(i),bindings={'role':i},operation='apply_rule_to_studied_concept',query_relation='form',subject=['a'],subject_kind='word');k=sig(p);rows.append(dict(public=p,recipe_id='recipe'+str(i),id=str(i)));cues[k]={'train':f'Learn role number {i}.','dev_candidate':f'Practice role number {i}.','exam_candidate':f'Apply role number {i}.'}
    return {k:rows for k in ('train','dev_candidate','exam_candidate')},cues

def main():
    pa=argparse.ArgumentParser(description=__doc__);pa.add_argument('--device',choices=('cpu','cuda','auto'),default='cuda');pa.add_argument('--checkpoints',type=Path,default=ROOT/'runs');pa.add_argument('--reports',type=Path,default=ROOT/'runs');pa.add_argument('--formal-memory',type=Path);pa.add_argument('--r2-report',type=Path);pa.add_argument('--batch',type=int,default=8);pa.add_argument('--max-live',type=int,default=150);pa.add_argument('--console',action='store_true');pa.add_argument('--smoke',action='store_true');a=pa.parse_args();a.seed=SEED
    require(1<=a.batch<=16 and 1<=a.max_live<=1000,'bad budget');a.checkpoints=a.checkpoints.resolve();a.reports=a.reports.resolve();tag=time.time_ns();a.run=ROOT/'runs'/f'{NAME}-{tag}';a.run.mkdir(parents=True,exist_ok=False)
    report=dict(stage=NAME,status='ERROR',smoke=a.smoke,new_parameters=0,weight_updates=0,limits=['Academy cue-to-contract retrieval, not arbitrary parsing. Subject identity/type supplied separately.','Reverse retrieves studied expressions, not open text generation. Canonical text is original rule/binding serialization, not 1024D core activation. Result-to-cue retrieval is potentially ambiguous when different cues produce the same candidate; exact signature and functional candidate roundtrip reported separately.','Goal transfer uses newly authored study examples and fixed catalog; world preloaded.','Original Academy candidate exam is historical, not newly independent of checkpoint selection.','Academy study text and answer values excluded from report.']);start=time.monotonic()
    try:
        import torch
        from nexus.checkpoint import load
        rt=base.Runtime(a,report);mem={}
        if a.smoke:
            import nexus013dar1 as r1
            from types import SimpleNamespace
            # The original BR3 pack/vectors functions need no external state.
            # Execute only those exact functions for the offline smoke path,
            # avoiding unrelated reference JSON imports unavailable in the test fixture.
            import ast
            tree=ast.parse((ROOT/'nexus014br3.py').read_text(encoding='utf-8-sig'));nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('pack','vectors')];require(len(nodes)==2,'BR3 API missing');ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'nexus014br3.py','exec'),ns);br3=SimpleNamespace(pack=ns['pack'],vectors=ns['vectors'])
            original=r1.ConceptEncoder(True).to(rt.d).eval();educated=r1.ConceptEncoder(True).to(rt.d).eval();educated.load_state_dict(original.state_dict());data,cues=smoke_bank()
        else:
            import nexus014a as academy,nexus_academy_learn as learn,nexus014academy_dr2r1a as prev,nexus014dr2 as dr,nexus011 as lang,nexus012r6 as m
            r1=academy.r1;br3=prev.base.br3
            a.curriculum=a.checkpoints/'NEXUS-014-ACADEMY-CURRICULUM';a.composition=a.checkpoints/'NEXUS-014-ACADEMY-COMPOSITION';a.rules=ROOT/'academy_english_a1_rules.json';a.config=ROOT/'academy_english_a1_composition.json';a.cues=ROOT/'academy_english_a1_learning_cues.json'
            data,ev=learn.load_inputs(a,report);rt.paths.update(report['curriculum_inputs']);cuepack=read(a.cues);cues={sig(t):t for t in cuepack['templates']};require(len(cues)==len(cuepack['templates']),'duplicate cue signatures');require(all(sig(r['public']) in cues for rr in data.values() for r in rr),'missing original study cues')
            parent=a.checkpoints/'NEXUS-014-ACADEMY-LEARN';pc=parent/'selected_structured.pt';ps=read(parent/'summary.json');require(ps['status']=='STRUCTURED_CURRICULUM_PASS' and ps['protected_unchanged'] and base.sha(pc)==ps['selected_sha256'],'Academy checkpoint not validated')
            require({str(Path(k).resolve()):v for k,v in ps['curriculum_inputs'].items()}=={str(Path(k).resolve()):v for k,v in report['curriculum_inputs'].items()},'historical curriculum hashes differ')
            rt.paths[str(pc)]=base.sha(pc);rt.paths[str(parent/'summary.json')]=base.sha(parent/'summary.json')
            ar=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);mem=ar.obj('anchor_labels.json')['words'];original=academy.cart.encode_model(ar.checkpoint('direct_candidate.pt')['state'],rt.d);rt.paths.update(ar.inputs)
            st=load(pc);cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';require(st['parser_parent_sha256']==base.sha(cp),'Academy parser parent mismatch');rt.paths[str(cp)]=base.sha(cp);educated=r1.ConceptEncoder(True).to(rt.d);educated.load_state_dict(st['model'],strict=True);parser=dr.load_candidate(cp,rt.d);parser.eval().requires_grad_(False);report['academy_checkpoint']=str(pc)
        models={'before':original,'academy':educated};before={k:base.modelhash(v) for k,v in models.items()}
        for v in models.values():v.eval().requires_grad_(False)
        enc={k:Encoder(v,r1,br3,torch,rt.d,mem,a.batch) for k,v in models.items()};bank=bank_for(data['train'],cues);report['study_bank']={'uniform_chance':1/len(bank) if bank else None,'signatures':len(bank),'unique_cues':len({x['cue'] for x in bank}),'unique_canonical':len({x['canonical'] for x in bank}),'train_rows':len(data['train'])}
        report['retrieval']={};grounders={k:Grounder(e,bank) for k,e in enc.items()}
        for k,g in grounders.items():
            dev=g.exam(data['dev_candidate'],cues,'dev_candidate');exam=g.exam(data['exam_candidate'],cues,'exam_candidate');rev=g.reverse_exam();report['retrieval'][k]=dict(dev=dev,exam=exam,reverse=rev)
            print('RETRIEVAL',k,'DEV',{x:brief(y) for x,y in dev.items()},'EXAM',{x:brief(y) for x,y in exam.items()},'REVERSE',brief(rev),flush=True)
        method=max(('study_cue','canonical'),key=lambda k:(report['retrieval']['academy']['dev'][k]['correct'],k=='canonical'));report['selected_method_dev_only']=method
        if not a.smoke:
            rows=list(data['exam_candidate']);random.Random(SEED).shuffle(rows);rows=rows[:a.max_live];pred=grounders['academy'].forward([cues[sig(r['public'])]['exam_candidate'] for r in rows],method);entries=[bank[x['index']] if x['index'] is not None else None for x in pred];report['live_academy']={};live_exam(rows,entries,ev,rt,parser,lang,m,dr,prev,learn,enc,bank,report['live_academy'])
        if a.smoke:
            report['synthetic_result_reverse']=reverse_result(enc['academy'],bank,{'texts':['role zero','role one','role two']},['a'],1,{})
        report['goal_transfer']={};goal_transfer(rt,enc,a,report['goal_transfer']);rt.finish();report['semantic_weights_unchanged']={k:base.modelhash(v)==before[k] for k,v in models.items()};report['status']='SMOKE_ONLY' if a.smoke else 'BIDIRECTIONAL_AUDIT_COMPLETE'
        if not a.smoke:
            f=report['retrieval']['academy']['exam'][method];r=report['retrieval']['academy']['reverse'];live=report['live_academy'];gt=report['goal_transfer'];ref=report['retrieval']['before']['exam'][method]
            report['gates']=dict(forward_80=f['novel_total']>0 and f['novel_correct']/f['novel_total']>=.8,reverse_80=r['total']>0 and r['correct']/r['total']>=.8,roundtrip_80=r['total']>0 and r['roundtrip_correct']/r['total']>=.8,academy_improvement=f['correct']>ref['correct'],live_native_90=live['native']['correct']>=.9*live['native']['total']>0,live_text_80=live['from_text']['joint_contract_and_answer']>=.8*live['from_text']['total']>0,goal_transfer_80=gt['end_to_end_correct']>=.8*gt['total']>0,frozen=all(report['weights_unchanged'].values()) and all(report['semantic_weights_unchanged'].values()))
            report['status']='BOUNDED_BIDIRECTIONAL_GROUNDING_PASS' if all(report['gates'].values()) else 'PARTIAL_OR_NO_BIDIRECTIONAL_TRANSFER'
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['protected_after']={k:base.sha(Path(k)) if Path(k).is_file() else None for k in report.get('protected_before',{})};report['protected_unchanged']=report['protected_after']==report.get('protected_before',{});report['seconds']=time.monotonic()-start
        if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        base.write(a.run/'summary.json',report);out=a.run.parent/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/nexus022.py')
        print(report['status'],'REPORT',out,flush=True)
    return int(report['status'] in ('ERROR','INTEGRITY_FAILURE'))
if __name__=='__main__':raise SystemExit(main())
