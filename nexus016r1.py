"""NEXUS-016R1: alternative semantic hypotheses, bounded joint interpretation.
No training or checkpoint modifications. The old head proposes, never vetoes
independent routes. HLR-backed arithmetic evaluates conditional worlds; an
independent user witness can discriminate bindings using the original graph
solver and CR2. Structural consistency is NOT proof of linguistic meaning.
"""
import argparse, copy, json, math, time, traceback, zipfile
from pathlib import Path
from collections import Counter
import torch
import nexus016 as v

# Schema from the existing Ledger contract, not an English template lexicon.
SCHEMA={
 'declare':({'quantity','item'},{'owner','attribute'}),
 'gain':({'quantity'},{'owner','item','attribute'}),
 'consume':({'quantity'},{'owner','actor','item','attribute'}),
 'transfer':({'quantity','recipient'},{'owner','item','attribute'}),
 'total':(set(),{'owner','item'}),
 'attribute':({'attribute'},{'owner','item'}),
 'distribution':(set(),{'owner','item'}),
 'other':(set(),set())}
QUERY={'total','attribute','distribution'}

def framekey(f):return (f['kind'],tuple(sorted(f['roles'].items())))
def rank_frames(tokens,kl,tl,tok,per_kind=3,span_limit=4,beam=24):
    """K-best constrained span assignment. All kinds considered. The original
    logits determine proposal order; no confidence threshold or gold roles.
    Role schemas only express executable frame contracts; independent routes
    are unaffected if no candidate can be constructed."""
    klog=kl.log_softmax(-1).cpu();tlog=tl[:len(tokens)].log_softmax(-1).cpu()
    base=float(tlog[:,0].sum());out=[];n=len(tokens)
    spans={}
    for r in v.ROLES:
        opts=[];b=v.TAGS.index('B-'+r);ii=v.TAGS.index('I-'+r)
        for start in range(n):
            for end in range(start+1,min(n,start+span_limit)+1):
                words=tokens[start:end];text=' '.join(words)
                if any(not any(c.isalnum() for c in w) for w in words):continue
                num=v.number(text,tok)
                if r=='quantity':
                    if num is None or not 0<=num<=100:continue
                elif num is not None or any(w.isdigit() for w in words):continue
                delta=float(tlog[start,b]-tlog[start,0])+sum(float(tlog[x,ii]-tlog[x,0]) for x in range(start+1,end))
                opts.append((delta,start,end,text))
        spans[r]=sorted(opts,key=lambda x:(-x[0],x[1],x[2]))[:8]
    for ki,k in enumerate(v.KINDS):
        req,opt=SCHEMA[k];roles=sorted(req)+sorted(opt);states=[(0.,0,{},{})]
        for r in roles:
            cand=[]
            for score,mask,values,locations in states:
                if r in opt:cand.append((score,mask,values,locations))
                for delta,s,e,text in spans[r]:
                    bits=((1<<(e-s))-1)<<s
                    if bits&mask:continue
                    cand.append((score+delta,mask|bits,{**values,r:text},{**locations,r:[s,e]}))
            states=sorted(cand,key=lambda q:-q[0])[:beam]
            if not states:break
        for score,_,values,loc in states[:per_kind]:
            out.append(dict(kind=k,roles=values,spans=loc,score=float(klog[ki])+(base+score)/max(1,n),valid=True,source='neural_span_proposal'))
    return sorted(out,key=lambda x:-x['score'])

@torch.no_grad()
def propose(head,features,parts):
    z,m=features.batch(parts);dev=next(head.parameters()).device;head.eval();kl,tl=head(z.to(dev),m.to(dev));out=[]
    for text,k,t in zip(parts,kl.cpu(),tl.cpu()):
        raw=v.decode(text,features.sem.tokenize,k,t);opts=rank_frames(features.sem.tokenize(text),k,t,features.sem.tokenize)
        if raw['valid'] and framekey(raw) not in {framekey(f) for f in opts}:
            # Keep even an awkward top prediction as a proposal; Ledger checks
            # its contract. It cannot suppress the other hypotheses.
            raw.update(score=float(k.log_softmax(-1)[v.KINDS.index(raw['kind'])])+float(t[:len(raw['tags'])].log_softmax(-1).max(-1).values.mean()),source='original_top')
            opts.append(raw)
        out.append(sorted(opts,key=lambda f:-f['score']))
    return out

class Arithmetic:
    def __init__(self,execute):self.execute=execute;self.cache={};self.calls=0
    def __call__(self,name,args):
        k=(name,tuple(args))
        if k not in self.cache:
            self.calls+=1
            try:self.cache[k]=self.execute(name,args)
            except Exception as exc:self.cache[k]={'answer':None,'error':str(exc)}
        return self.cache[k]

def clone_ledger(l):
    # Clone data, never copy neural modules or the shared execution cache.
    z=v.Ledger(l.execute,l.tokenize)
    for name in ('worlds','assumptions','trace','queries','query_columns','unknown_receivers','cache'):
        setattr(z,name,copy.deepcopy(getattr(l,name)))
    return z

def resultkey(r):
    return json.dumps([r['queries'],r['joint_possible']],sort_keys=True)

def search(options,execute,tok,width=16):
    """Joint beam with actual acquired arithmetic on each surviving hypothesis.
    No reference arithmetic in production. No label/witness derived from gold.
    A beam is incomplete; consensus is explicitly conditional, not certified.
    """
    arithmetic=Arithmetic(execute);states=[(0.,[],v.Ledger(arithmetic,tok))];rejected=Counter();counts=[];pruned=0
    for pos,opts in enumerate(options):
        nxt=[]
        for score,frames,ledger in states:
            for f in opts:
                if f['kind']=='other':rejected['unmodeled clause']+=1;continue
                if not frames and f['kind']!='declare':rejected['initial state absent']+=1;continue
                # The finite inventory model cannot consume a question as an
                # event once a query has been made; Ledger also enforces this.
                q=clone_ledger(ledger)
                try:q.step(f)
                except (v.WorldError,ValueError,TypeError) as exc:rejected[str(exc)]+=1;continue
                # Owner/item/attributes and quantities remain in the state;
                # prefer explicit anchors to gratuitous implicit assumptions.
                cost=.08*max(0,len(q.assumptions)-len(ledger.assumptions))
                nxt.append((score+f['score']-cost,frames+[f],q))
        nxt.sort(key=lambda t:-t[0]);pruned+=max(0,len(nxt)-width);states=nxt[:width];counts.append(len(states))
        if not states:break
    candidates=[];seen=set()
    if len(counts)==len(options):
        for score,frames,l in states:
            if not l.queries:continue
            # Ledger.run is deliberately used again to reproduce exactly its
            # existing assumptions and joint result. Arithmetic is cached.
            r=v.Ledger(arithmetic,tok).run(frames)
            if r['status']!='WORLD_CONDITIONAL':continue
            key=tuple(framekey(f) for f in frames)
            if key in seen:continue
            seen.add(key);candidates.append(dict(score=score,frames=frames,result=r))
    return dict(candidates=candidates,beam_counts=counts,pruned=pruned,rejected=dict(rejected),arithmetic_calls=arithmetic.calls,arithmetic_failures=sum(z.get('answer') is None for z in arithmetic.cache.values()),proposal_counts=[len(z) for z in options])

def decide(trace):
    cand=trace['candidates'];groups={}
    for row in cand:groups.setdefault(resultkey(row['result']),[]).append(row)
    trace['distinct_results']=len(groups)
    if not cand:return dict(status='WORLD_UNRESOLVED',reason='No executable complete hypothesis in the bounded search.',search=trace)
    if len(groups)>1:return dict(status='WORLD_AMBIGUOUS',reason='Surviving interpretations imply different answers.',search=trace)
    # A conditional result, not a proof of semantic correctness. In particular
    # the beam may have missed valid alternatives or a clause outside the model.
    out=dict(cand[0]['result']);out.update(search=trace,semantic_certified=False,frames=cand[0]['frames']);return out

def interpret(head,features,text,execute,width=16):
    if text.lstrip().startswith(('graph ','english ','plan ','world ')):return dict(status='WORLD_UNRESOLVED',reason='Independent evidence route')
    try:
        parts=v.segments(text);tok=features.sem.tokenize
        if not parts or len(parts)>12 or any(not 0<len(tok(p))<=v.LIMIT for p in parts):return dict(status='WORLD_UNRESOLVED',reason='Input exceeds semantic window')
        opts=propose(head,features,parts);out=decide(search(opts,execute,tok,width));out['parts']=parts
        # Keep raw proposal keys for diagnostic coverage only. No gold enters
        # candidate construction, arithmetic, pruning, or selection.
        out['proposal_frames']=[[dict(kind=f['kind'],roles=f['roles']) for f in clause] for clause in opts]
        return out
    except Exception as exc:return dict(status='WORLD_UNRESOLVED',reason='Semantic proposal or search failed: '+str(exc))

def witness_menu(candidates,graph_solver,cap=6):
    """Reuse HLR+Frontier as a conditional binding predictor. A graph is a
    projection of a hypothesis, NOT independent evidence. The human supplies
    the independent observation. CR2 selects a discriminating observation.
    Unknown neural predictions are not treated as false."""
    cand=candidates[:cap];n=len(cand);menu=[]
    if n<2:return cand,menu
    for pos in range(min(len(c['frames']) for c in cand)):
        for role in v.ROLES:
            vals=[c['frames'][pos]['roles'].get(role) for c in cand]
            if len(set(vals))<2:continue
            for value in sorted({s for s in vals if s is not None}):
                pred=[]
                for val in vals:
                    # Generic typed projection: role -> binding -> value.
                    # Goal is a separate node when the candidate binds another
                    # value. No truth label or observed answer enters graph.
                    graph={'edges':[['role','binding'],['binding','target' if val==value else 'other']],'start':'role','goal':'target'}
                    if val is None:graph['edges']=[['isolated_a','isolated_b']]
                    try:d=graph_solver(graph).get('distance');pred.append(d if d in (2,16) else -1)
                    except Exception:pred.append(-1)
                if -1 not in pred and len(set(pred))>1:menu.append(dict(clause=pos,role=role,value=value,predictions=pred))
                if len(menu)>=6:return cand,menu
    return cand,menu

def human_witness(out,graph_solver,adjudicate,ask=input):
    cand,menu=witness_menu(out['search']['candidates'],graph_solver)
    if not menu:return out
    def reveal(k):
        q=menu[k];clause=out['parts'][q['clause']];raw=ask('TRIL asks: In "'+clause+'", does '+repr(q['value'])+' fill the role '+q['role']+'? [yes/no/?] ').strip().lower()
        if raw not in ('yes','no','y','n'):raise ValueError('No independent witness')
        return 2 if raw in ('yes','y') else 16
    try:verdict=adjudicate([m['predictions'] for m in menu],reveal,2,len(cand),initial=0)
    except Exception as exc:out['witness']={'menu':menu,'error':str(exc)};return out
    out['witness']={'menu':menu,'verdict':verdict,'scope':'bounded candidate set; human observation'}
    if verdict['selected'] is not None:
        row=cand[verdict['selected']];r=dict(row['result']);r.update(search=out['search'],frames=row['frames'],witness=out['witness'],semantic_certified=False,parts=out['parts']);return r
    return out

def realize(out):
    if out['status']=='WORLD_CONDITIONAL':return v.realize(out)+' The linguistic interpretation is not independently certified.'
    if out['status']=='WORLD_AMBIGUOUS':
        c=out['search']['candidates'];examples=[];seen=set()
        for row in c:
            key=resultkey(row['result'])
            if key not in seen:examples.append(v.realize(row['result']));seen.add(key)
            if len(examples)==2:break
        return 'I found competing interpretations, so I cannot select a definite answer. '+ ' Alternative: '.join(examples)
    return 'I could not ground this problem. '+out.get('reason','')

def exam_scores(pred,rows):
    # Candidate recall is diagnostic only. Never select by comparison to gold.
    sc=v.score_world(pred,rows);sc['candidate_answer_recall']=sum(any(v.score_world([c['result']],[g])['correct'] for c in p.get('search',{}).get('candidates',[])) for p,g in zip(pred,rows));sc['ambiguous']=sum(p['status']=='WORLD_AMBIGUOUS' for p in pred)
    hits=total=complete=0
    for p,g in zip(pred,rows):
        clauses=p.get('proposal_frames',[]);gold=g['gold'];total+=len(gold)
        # If surface segmentation differs, do not claim aligned coverage.
        if len(clauses)!=len(gold):continue
        covered=[framekey(t) in {framekey(f) for f in opts} for t,opts in zip(gold,clauses)];hits+=sum(covered);complete+=all(covered)
    sc.update(proposal_exact_frames=hits,proposal_gold_frames=total,all_gold_frames_proposed=complete);return sc

def self_test():
    tests=[];tok=v.local_tokenize
    def ck(name,ok):v.req(ok,name);tests.append(name)
    def f(k,s=0,**roles):return dict(kind=k,roles=roles,score=s)
    a=f('declare',owner='i',item='tiles',attribute='matte',quantity='5');b=f('declare',owner='i',item='tiles',attribute='glossy',quantity='4');q=f('total',owner='i',item='tiles');wrong=f('transfer',1,owner='i',item='tiles',quantity='2');right=f('consume',0,owner='i',item='tiles',quantity='2')
    o=decide(search([[a],[b],[wrong,right],[q]],v.reference,tok));ck('recover invalid top interpretation',o['status']=='WORLD_CONDITIONAL' and o['queries'][0]['possible']==[7]);ck('arithmetic used in hypotheses',o['search']['arithmetic_calls']>0)
    alt=f('consume',1,owner='i',item='tiles',quantity='3');o=decide(search([[a],[b],[alt,right],[q]],v.reference,tok));ck('different results abstain',o['status']=='WORLD_AMBIGUOUS');ck('both hypotheses survive',len(o['search']['candidates'])==2)
    o['parts']=['initial a','initial b','event','question'];cand,menu=witness_menu(o['search']['candidates'],lambda g:{'distance':2 if ['binding','target'] in g['edges'] else 16});ck('independent discriminating witness menu',bool(menu))
    def adj(pred,reveal,budget,n,initial=None):
        value=reveal(0);alive=[i for i,x in enumerate(pred[0]) if x==value];return {'selected':alive[0] if len(alive)==1 else None}
    out=human_witness(o,lambda g:{'distance':2 if ['binding','target'] in g['edges'] else 16},adj,lambda _: 'yes');ck('witness selects conditional hypothesis',out['status']=='WORLD_CONDITIONAL' and not out['semantic_certified']);ck('unknown neural witness cannot exclude',not witness_menu(cand,lambda g:{'distance':None})[1])
    ck('no arithmetic answer no invented result',decide(search([[a],[b],[right],[q]],lambda *_:{'answer':None},tok))['status']=='WORLD_UNRESOLVED')
    ck('unmodeled clause not skipped',decide(search([[a],[f('other')],[q]],v.reference,tok))['status']=='WORLD_UNRESOLVED')
    tokens=tok('i own 5 matte tiles');kl=torch.zeros(len(v.KINDS));tl=torch.zeros(len(tokens),len(v.TAGS));kl[v.KINDS.index('declare')]=4
    for n,r in [(0,'owner'),(2,'quantity'),(3,'attribute'),(4,'item')]:tl[n,v.TAGS.index('B-'+r)]=5
    opts=rank_frames(tokens,kl,tl,tok);ck('constrained decoder recovers typed spans',any(framekey(x)==framekey(a) for x in opts));ck('multiple kinds proposed',len({x['kind'] for x in opts})>1)
    ck('parser exception leaves independent route available',interpret(None,None,'an unseen sentence',v.reference)['status']=='WORLD_UNRESOLVED')
    ck('explicit graph bypasses unavailable parser',interpret(None,None,'graph {}',v.reference)['reason']=='Independent evidence route')
    print('SELF TEST',len(tests),'PASS',flush=True);return tests

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name,default in [('run','runs/NEXUS-016R1-JOINT-SEMANTIC'),('semantic-run','runs/NEXUS-016-SEMANTIC-WORLD'),('previous','runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'),('global-run','runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'),('checkpoints','runs')]:p.add_argument('--'+name,type=Path,default=Path(default))
    p.add_argument('--r2-report',type=Path);p.add_argument('--dialog-memory',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4)
    for name,default in [('eval-batch',12),('history-cases',8),('steps',4000000),('query-limit',6),('doc-limit',6),('session-limit',32),('beam',16)]:p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--request-interval',type=float,default=2.0)
    for flag in ('offline','self-test','no-console','witness'):p.add_argument('--'+flag,action='store_true')
    a=p.parse_args();torch.set_num_threads(a.threads);tests=self_test()
    if a.self_test:return
    v.req(4<=a.beam<=64 and 1<=a.history_cases<=64 and 2<=a.query_limit<=8 and 3<=a.doc_limit<=12 and 1<=a.session_limit<=100 and a.request_interval>=1 and a.seconds_per_item>0 and a.steps>0,'Invalid budgets')
    a.run.mkdir(parents=True,exist_ok=False)
    import nexus015l as l
    jr2=l.jr2;j=l.j;ir3=l.ir3;c=l.c;t=time.monotonic();r=dict(stage='NEXUS-016R1',status='ERROR',self_tests=tests,core_weight_updates=0,new_parameters=0,turns=[],limitations=['Bounded candidate search, conditional structural consistency is not semantic proof.','HLR-backed arithmetic, not a general linguistic HLR classifier.','Optional independent human witness; HLR graph projection is conditional, not independent evidence.','No training or automatic promotion.'])
    net=jr2.GuardedNetwork(j.Network(a.run/'documents',a.session_limit),a.session_limit,a.request_interval)
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');v.req(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';v.req(c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'global journal changed')
        root=a.semantic_run;summary=c.read(root/'summary.json');cp=root/'semantic_head.pt';v.req(summary['protected_unchanged'] and c.sha(cp)==summary['head_sha256'],'016 head integrity mismatch')
        v.req(summary['gates']['core_frozen'] and summary['gates']['encoder_frozen'] and summary['gates']['retention'],'016 original core or retention not verified')
        protect=[journal,a.global_run/'summary.json',root/'summary.json',cp,Path(v.__file__),Path(l.__file__),Path(jr2.__file__),Path(j.__file__),Path(jr2.jr.__file__),Path(ir3.__file__)]
        if a.dialog_memory:protect.append(a.dialog_memory)
        for path in protect:
            h=c.sha(path);v.req(str(path) not in r['protected_before'] or r['protected_before'][str(path)]==h,'Protected artifact changed: '+str(path));r['protected_before'][str(path)]=h
        mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=j.Semantic(a,x,r);features=v.Features(sem);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=False)
        d=jr2.Dialogue(x.mod,a.dialog_memory);old=l.Session(x,sem,net,policy,mem,d,a);core_hash=c.tensor_hash(x.models['core']);encoder_hash=c.tensor_hash(sem.model)
        state=torch.load(cp,map_location='cpu',weights_only=True);v.req(state['kind']==v.KINDS and state['tags']==v.TAGS and state['encoder_sha256']==encoder_hash,'016 head incompatible with original encoder/schema');head=v.Head().to(x.device);head.load_state_dict(state['model']);head.eval().requires_grad_(False);head_hash=c.tensor_hash(head)
        r['original_head_threshold']=state['threshold'];r['original_head_status']=summary['status'];r['original_integrated_exam']=summary['integrated_exam'];r['original_uncalibrated']=summary['uncalibrated_diagnostic']
        # Same held-out exam for paired comparison; independent seed for an
        # additional holdout. Expected fields are passed ONLY to the scorer.
        cached=Arithmetic(old.execute)
        paired=v.world_exam('test',48,sem.tokenize,v.SEED+19);seen={z['text'] for z in paired};fresh=[z for z in v.world_exam('test',48,sem.tokenize,v.SEED+731) if z['text'] not in seen][:24];v.req(len(fresh)==24,'Fresh exam unavailable')
        for key,exam in [('paired',paired),('fresh',fresh)]:
            gold=[v.Ledger(cached,sem.tokenize).run(z['gold']) for z in exam];pred=[];top=[]
            for k,z in enumerate(exam):
                top.append(v.interpret(head,features,0.,z['text'],cached));pred.append(interpret(head,features,z['text'],cached,a.beam))
                if (k+1)%8==0 or k+1==len(exam):print(key.upper(),k+1,'/',len(exam),flush=True)
            r[key]=dict(structured=v.score_world(gold,exam),top=v.score_world(top,exam),joint=exam_scores(pred,exam),mean_survivors=sum(len(z.get('search',{}).get('candidates',[])) for z in pred)/len(exam))
            v.write(a.run/(key+'_exam.json'),dict(cases=exam,structured=gold,top=top,predictions=pred));print(key.upper(),r[key],flush=True)
        negatives=v.negative_exam(sem.tokenize);npred=[interpret(head,features,z['text'],cached,a.beam) for z in negatives];r['negative_exam']=dict(total=len(negatives),unsupported_complete=sum(z['status']=='WORLD_CONDITIONAL' for z in npred));v.write(a.run/'negative_exam.json',dict(cases=negatives,predictions=npred));print('NEGATIVE',r['negative_exam'],flush=True)
        r['grounding_smoke']=jr2.jr.integrated_smoke(x,sem,a);r['dialogue_smoke']=jr2.dialogue_smoke(x,sem,policy,a);r['causal_smoke']=l.integrated_smoke(x,sem,policy,a);rr={};r['retention_pass']=ir3.retention(a,x,rr);r['retention']=rr;print('RETENTION','PASS' if r['retention_pass'] else 'FAIL',flush=True)
        r['gates']=dict(retention=r['retention_pass'],old_grounding=r['grounding_smoke']['grounded_correct']==r['grounding_smoke']['cases'],old_dialogue=r['dialogue_smoke']['passed']==r['dialogue_smoke']['total'],old_causal=r['causal_smoke']['structural_correct']==r['causal_smoke']['total'],structured=all(r[k]['structured']['correct']==r[k]['structured']['total'] for k in ('paired','fresh')),integrated=all(r[k]['joint']['correct']>=math.ceil(.8*r[k]['joint']['total']) and r[k]['joint']['wrong']==0 for k in ('paired','fresh')),negative=r['negative_exam']['unsupported_complete']==0,core_frozen=core_hash==c.tensor_hash(x.models['core']),encoder_frozen=encoder_hash==c.tensor_hash(sem.model),head_frozen=head_hash==c.tensor_hash(head))
        r['status']='SYSTEM_JOINT_SEMANTIC_PASS' if all(r['gates'].values()) else 'EXPERIMENTAL_LIMITATIONS';print('GATES',r['gates'],flush=True)
        if not a.no_console:
            import nexus014cr2 as cr2
            print('TRIL / English. Multiple semantic hypotheses, conditional answers. Independent original routes always available. quit to exit.',flush=True)
            start=max([int(k.split('/')[-1]) for k in d.keys('turn/')]+[-1])+1
            for idx in range(start,start+100):
                try:q=input('You > ').strip()
                except (EOFError,KeyboardInterrupt):break
                if q.casefold() in ('quit','exit'):break
                if not q:continue
                if len(q)>4000:print('TRIL > Please use a shorter message.',flush=True);continue
                q,_=jr2.split_turn(q)
                if q.startswith('world '):
                    # User-supplied independent evidence, not inferred by a parser.
                    try:
                        frames=json.loads(q[6:]);v.req(isinstance(frames,list) and 1<=len(frames)<=12 and all(isinstance(z,dict) and z.get('kind') in SCHEMA and isinstance(z.get('roles'),dict) and all(isinstance(k,str) and isinstance(w,str) for k,w in z['roles'].items()) for z in frames),'Invalid independent world evidence');w=v.Ledger(old.execute,sem.tokenize).run(frames);w['source']='human supplied frames';row=dict(input=q,output=w,english_realization=realize(w),turn=idx)
                    except Exception as exc:row=dict(input=q,output=dict(status='WORLD_UNRESOLVED',reason=str(exc)),english_realization='Independent world evidence could not be evaluated: '+str(exc),turn=idx)
                else:
                    w=interpret(head,features,q,old.execute,a.beam)
                    if w['status']=='WORLD_AMBIGUOUS' and a.witness:
                        graph_cache={}
                        def solve(graph):
                            key=json.dumps(graph,sort_keys=True)
                            if key not in graph_cache:graph_cache[key]=ir3.graph_command(key,x,a)
                            return graph_cache[key]
                        try:w=human_witness(w,solve,cr2.adjudicate)
                        except (Exception,KeyboardInterrupt) as exc:w['witness_error']=str(exc)
                    if w['status']=='WORLD_CONDITIONAL':row=dict(input=q,output=w,english_realization=realize(w),turn=idx)
                    else:
                        # Failure/exception/ambiguity cannot suppress the pre-existing routes.
                        row=old.turn(q,idx);row['semantic_world_attempt']=w
                        if w['status']=='WORLD_AMBIGUOUS':row['english_realization']+='\n'+realize(w)
                d.put('turn/'+str(idx).zfill(8),row);d.put('last_turn',row);r['turns'].append(row);print('TRIL > '+row['english_realization'],flush=True);v.write(a.run/'human_session.json',r['turns']);d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
        d.save(a.run/'dialogue_memory.jsonl');mem.save(a.run/'epistemic_memory.jsonl')
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['seconds']=time.monotonic()-t;r['network']=dict(calls=net.calls,events=net.events,blocked=net.blocked)
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_after']==r['protected_before']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        v.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,f.relative_to(a.run))
            z.write(Path(__file__),'source/nexus016r1.py')
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)

if __name__=='__main__':main()
