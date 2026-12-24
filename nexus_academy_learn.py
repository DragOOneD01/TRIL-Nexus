"""Academy: train on reviewed compositions, live DR2 reasoning, no new neural modules.
A partial structured curriculum experiment, not full A1 certification.
"""
import argparse, collections as C, copy, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus_academy_rules as rc
import nexus_academy_compose as comp
SEED=141970

def require(ok,msg):
    if not ok: raise ValueError(msg)

def mapping_key(m): return rc.digest(m)

class Evidence:
    def __init__(self,plan,pack,config):
        self.rules={r['id']:r for r in pack['rules']};self.recipes={r['id']:r for r in config['recipes']}
        self.facts=C.defaultdict(lambda:C.defaultdict(list));self.units=set()
        for u in plan['units']:
            self.units.add(u['id'])
            for row in u['study']:
                for f in row['facts']:
                    if f['status']=='SOURCE_CLAIM':
                        require(f['source_id']==row['source_id'] and f['unit_id']==u['id'],'bad fact provenance')
                        self.facts[(f['kind'],tuple(f['subject']))][f['relation']].append(f)
    def build(self,p,recipe_id):
        # Public question and independently studied facts only. No expected fields.
        require(set(p)=={'operation','rule_id','query_relation','bindings','subject','subject_kind'},'unexpected public fields')
        require(p['operation']=='apply_rule_to_studied_concept','unsupported operation')
        recipe=self.recipes[recipe_id];rule=self.rules[p['rule_id']];kind=p['subject_kind'];sub=tuple(p['subject']);facts=self.facts[(kind,sub)]
        require(recipe['rule_id']==rule['id'] and recipe['query_relation']==p['query_relation'],'recipe mismatch')
        require(set(p['bindings'])==set(rule['domains']) and all(v in rule['domains'][k] for k,v in p['bindings'].items()),'unknown binding')
        mappings={mapping_key(v):v for r in self.recipes.values() if r['selector']['kind']==kind and r['query_relation']==p['query_relation'] for v in r['outputs'].values()}
        # Build every available candidate from source facts (not just the matching branch).
        values=C.defaultdict(set);sources=C.defaultdict(set);descs={}
        for k,m in mappings.items():
            if m['type']=='subject_field':
                ix=m['index'];vv=[sub[ix]] if 0<=ix<len(sub) else [];ss=[f['source_id'] for rr in facts.values() for f in rr];desc='base subject field '+str(ix)
            elif m['type']=='fact_relation':
                ff=facts.get(m['relation'],[]);vv=[f['object'] for f in ff];ss=[f['source_id'] for f in ff];desc=m['relation'].replace(':',' ').replace('_',' ')
            else: raise ValueError('unsupported mapping')
            if not ss:continue
            descs[k]=desc
            for v in vv:values[str(v)].add(k);sources[str(v)].update(ss)
        opts=sorted(values);random.Random(SEED+int(rc.digest(p)[:12],16)).shuffle(opts)
        if not (2<=len(opts)<=5):return None
        # All branches, not just the applicable one, become independent worlds.
        # Candidate -> branch -> binding is a two-hop relation. The solver must
        # establish every observed binding in the SAME branch (conjunction).
        # Python does not select the applicable branch or precompute its answer.
        graphs=[]
        for bi,b in enumerate(rule['branches']):
            if b['then'] not in recipe['outputs']:continue
            mk=mapping_key(recipe['outputs'][b['then']])
            if mk not in descs:continue
            tokens=sorted({(k,rc.digest(v)) for k,v in p['bindings'].items()}|{(k,rc.digest(v)) for k,v in b['when'].items()})
            require(len(opts)+2+len(tokens)<=16,'graph capacity; narrower rule required')
            syms=list('ABCDEFGHIJKLMNOP');random.Random(SEED+int(rc.digest(p)[12:24],16)+bi).shuffle(syms)
            cs=syms[:len(opts)];root,branch=syms[len(opts):len(opts)+2];nodes=dict(zip(tokens,syms[len(opts)+2:]));edges={(root,x) for x in [*cs,branch,*nodes.values()]}
            # Pad only from the root (never reachable from a candidate) to a supported graph size.
            used=len(opts)+2+len(tokens);target=next(n for n in (6,8,12,16) if n>=used);edges.update((root,v) for v in syms[used:target])
            meaning={root:'candidate set',branch:{'rule_branch':bi,'source_ids':[r['source_id'] for r in rule['source_refs']]}}
            for c,v in zip(cs,opts):
                meaning[c]={'value':v,'sources':sorted(sources[v])}
                if mk in values[v]:edges.add((c,branch))
            # Unconstrained variables are explicit wildcards, not inferred facts.
            for k,v in p['bindings'].items():
                cond=b['when'].get(k,v);edges.add((branch,nodes[(k,rc.digest(cond))]))
            goals=[nodes[(k,rc.digest(v))] for k,v in sorted(p['bindings'].items())]
            for token,node in nodes.items():meaning[node]={'binding_key':token[0],'value_hash':token[1]}
            graphs.append(dict(edges=tuple(sorted(edges)),candidates=cs,goals=goals,meaning=meaning))
        if not graphs:return None
        # Encoder sees the public context and all candidate role descriptions.
        # It never sees the applicable rule branch or the reference answer.
        query=' '.join([p['rule_id'].replace('_',' '),*(str(k).replace('_',' ')+' '+str(v).replace('_',' ') for k,v in sorted(p['bindings'].items())), 'subject',*sub])
        texts=[v+' '+ ' '.join(sorted(descs[k] for k in values[v])) for v in opts]
        return dict(graphs=graphs,options=opts,query=query,texts=texts)

def prepare(rows,ev,cues=None,split=None):
    out=[]
    for r in rows:
        require(r['id']==rc.digest(r['public']),'composition id mismatch')
        x=ev.build(r['public'],r['recipe_id']);
        if cues is not None and x is not None:
            key=rc.digest({'rule_id':r['public']['rule_id'],'bindings':r['public']['bindings']});require(key in cues,'missing learning cue')
            x['query']=cues[key][split]+' Item: '+' '.join(r['public']['subject'])
        out.append(dict(id=r['id'],recipe=r['recipe_id'],group=r['group'],expected=r['expected_any_of'],item=x))
    return out

def infer(rows,lang,parser,m,models,d,bs,solve,parse):
    graphs={r['id']+':'+str(i):g for r in rows if r['item'] is not None for i,g in enumerate(r['item']['graphs'])};decoded={};error=None
    try: decoded,_=parse(lang,parser,graphs,d)
    except Exception as e: error=type(e).__name__+': '+str(e)
    jobs=[];meta=[];out={}
    for r in rows:
        q=r['id'];x=r['item'];out[q]=dict(winner=None,parser_ok=None,state='NO_EVIDENCE',pairs=[])
        if x is None:continue
        oks=[]
        for i,g in enumerate(x['graphs']):
            gid=q+':'+str(i);pr=decoded.get(gid,{}) if isinstance(decoded,dict) else {};ok=isinstance(pr,dict) and pr.get('parser_ok') is True and pr.get('edges')==g['edges'];oks.append(ok)
            ed=g['edges'] # independent rule/fact graph, never a parser veto
            start=len(jobs);size=len({v for e in ed for v in e})
            for c in g['candidates']:
                for goal in g['goals']:jobs.append(m.r.r7.Input(gid,ed,c,goal,'epistemic',size,'base'))
            meta.append((q,start,len(g['candidates']),len(g['goals'])))
        out[q]['parser_ok']=all(oks);out[q]['parser_error']=None if all(oks) else error or 'uncertain or missing parse'
    pred=[]
    for i in range(0,len(jobs),64):pred.extend(solve(m,models,jobs[i:i+64],d,bs))
    require(len(pred)==len(jobs),'HLR output mismatch')
    for q,start,n,g in meta:out[q]['pairs'].append([tuple(pred[start+i*g:start+(i+1)*g]) for i in range(n)])
    for q,x in out.items():
        if not x['pairs']:continue
        pp=x['pairs'];known=all(v in (2,16) for branch in pp for candidate in branch for v in candidate)
        winners=[i for i in range(len(pp[0])) if any(all(v==2 for v in branch[i]) for branch in pp)]
        w=winners[0] if known and len(winners)==1 else None
        x.update(winner=w,state='HLR_VERIFIED' if w is not None else 'HLR_ABSTAIN')
    return out

def logits(model,r1,rows,d,torch,mem,br3):
    # Native 96D semantic head, unchanged. No new classifier or embeddings.
    texts=[];lens=[]
    for r in rows:
        x=r['item'];texts.extend([x['query'],*x['texts']]);lens.append(len(x['texts']))
    for t in texts:require(0<len(r1.tokenize(t))<=r1.TOKENS,'encoder length unsupported')
    _,v=br3.vectors(model,br3.pack(r1,texts,d,mem));v=torch.nn.functional.normalize(v,dim=-1);out=[];i=0
    for n in lens:out.append(10*(v[i:i+1]*v[i+1:i+n+1]).sum(-1));i+=n+1
    return out

def assess(model,r1,rows,dec,d,torch,mem,br3,batch):
    model.eval();pred={}
    with torch.no_grad():
        eligible=[r for r in rows if r['item'] is not None]
        for j in range(0,len(eligible),batch):
            chunk=eligible[j:j+batch];pred.update({r['id']:int(z.argmax()) for r,z in zip(chunk,logits(model,r1,chunk,d,torch,mem,br3))})
    res=[]
    for r in rows:
        q=r['id'];x=r['item'];e=dec[q];s=pred.get(q);w=e['winner'];opts=x['options'] if x else [];direct=opts[s] if s is not None else None;hlr=opts[w] if w is not None else None
        # When rule evidence is not decisive, do not claim a verified decision.
        final=hlr if hlr is not None else direct
        res.append(dict(id=q,recipe=r['recipe'],semantic=direct,hlr=hlr,final=final,correct=final is not None and final in r['expected'],semantic_correct=direct is not None and direct in r['expected'],hlr_correct=hlr is not None and hlr in r['expected'],parser_ok=e['parser_ok'],state=e['state'],pairs=e['pairs']))
    return dict(total=len(res),correct=sum(x['correct'] for x in res),semantic_correct=sum(x['semantic_correct'] for x in res),hlr_correct=sum(x['hlr_correct'] for x in res),hlr_decisive=sum(x['hlr'] is not None for x in res),hlr_wrong=sum(x['hlr'] is not None and not x['hlr_correct'] for x in res),hlr_recovered=sum(x['hlr_correct'] and not x['semantic_correct'] for x in res),parser_failures=sum(x['parser_ok'] is False for x in res),details=res)

def compact(s):return {k:v for k,v in s.items() if k!='details'}

def load_inputs(a,report):
    plan,scope,units,attrib,hashes=rc.load_curriculum(a.curriculum);pack=rc.read(a.rules);cfg=rc.read(a.config);saved=rc.read(a.composition/'summary.json');require(saved['rule_conflicts']==0,'conflicting rules')
    data,rejected=comp.compose(plan,pack,cfg);require(data['train']==rc.read(a.composition/'composed_study_local.json'),'composition train mismatch')
    private=rc.read(a.composition/'composed_assessment_private.json');require(all(data[k]==private[k] for k in private) and set(private)=={'dev_candidate','exam_candidate'},'composition assessment mismatch')
    require(all(len(v)==saved['composition_counts'][k] for k,v in data.items()),'composition count mismatch')
    groups={k:{r['group'] for r in v} for k,v in data.items()};require(all(not groups[k]&groups[l] for k in groups for l in groups if k!=l),'group leakage')
    paths=[a.rules,a.config,*[a.curriculum/n for n in hashes],*[a.composition/n for n in ('summary.json','composed_study_local.json','composed_assessment_private.json')]]
    paths.append(a.cues);report['curriculum_inputs']={str(p):rc.sha(p) for p in paths};report['composition_counts']={k:len(v) for k,v in data.items()};report['legacy']=plan['legacy'];report['scope_unlinked']=saved['scope_unlinked'];return data,Evidence(plan,pack,cfg)


def run(a,report):
    import torch, nexus011 as lang, nexus012r6 as m, nexus014a as academy, nexus014dr2 as dr
    import nexus014academy_dr2r1a as prev_impl
    from nexus.learning import setup,device_for
    from nexus.checkpoint import save
    F=torch.nn.functional;br3=prev_impl.base.br3;d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1
    data,ev=load_inputs(a,report);prev=rc.read(a.previous/'summary.json');cp=a.previous/'selected.pt'
    require(prev['stage']=='NEXUS-014DR2' and prev['global_promotion'] and all(prev['gates'].values()) and prev['protected_unchanged'],'DR2 parent not promoted')
    require(rc.sha(cp)==prev['candidate_sha256'],'DR2 hash mismatch');protected={**prev['protected_after'],str(cp):prev['candidate_sha256'],**report['curriculum_inputs']};report['protected_before']=protected
    require(all(Path(p).is_file() and rc.sha(p)==h for p,h in protected.items()),'protected hash mismatch')
    old_train,old_dev,old_exam=dr.c.old_rows(lang);parser=dr.load_candidate(cp,d);models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24)
    require(all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact'],'DR2 regression')
    report['dr2_regression']={'correct':sum(v['correct'] for v in controlled.values()),'documents':doc['hybrid_exact']};print('DR2 REGRESSION',report['dr2_regression'],flush=True)
    ar1=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);ar2=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);protected.update(ar1.inputs);protected.update(ar2.inputs)
    f=ar1.obj('curriculum.json');natural=ar2.obj('curriculum.json');mem=ar2.obj('anchor_labels.json')['words'];teacher=academy.cart.encode_model(ar2.checkpoint('direct_candidate.pt')['state'],d);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher).requires_grad_(True)
    hist={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')};hist['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    db=br3.history_eval(teacher,r1,hist['dev'],d);eb=br3.history_eval(teacher,r1,hist['exam'],d)
    cuepack=rc.read(a.cues);require(cuepack['schema_version']==1 and cuepack['subject']==rc.read(a.rules)['subject'],'cue pack mismatch');cues={}
    for t in cuepack['templates']:
        key=rc.digest({'rule_id':t['rule_id'],'bindings':t['bindings']});require(key not in cues,'duplicate cue');require(all(isinstance(t[k],str) and t[k].count('[blank]')==1 for k in data) and len({t[k] for k in data})==len(data),'invalid split-specific cues');cues[key]=t
    rows={k:prepare(v,ev,cues,k) for k,v in data.items()};train=rows['train'];dev=rows['dev_candidate'];report['graph_coverage']={k:sum(r['item'] is not None for r in v) for k,v in rows.items()}
    def live(rr):return infer(rr,lang,parser,m,models,d,a.eval_batch,dr.cr1.neural_solve,prev_impl.parse_graphs)
    def assess_(rr,dd,mm=None):return assess(model if mm is None else mm,r1,rr,dd,d,torch,mem,br3,a.batch)
    def safe():return br3.history_compare(hist['dev'],db,br3.history_eval(model,r1,hist['dev'],d))
    td=live(train);dd=live(dev);report['dev_initial']=compact(assess_(dev,dd));print('INITIAL DEV',report['dev_initial'],flush=True)
    # Fresh compositions per step, no repeated new examples; 25% consolidation
    # from previously accepted lessons, plus historical semantic replay.
    rng=random.Random(SEED);completed=[];prior=[];floors={};updates=0;report['lessons']=[];params=list(model.parameters());best=br3.snapshot(model)
    # Use reviewed recipe order, not alphabetical order or hard-coded subject logic.
    for recipe in ev.recipes:
        tr=[r for r in train if r['recipe']==recipe];dv=[r for r in dev if r['recipe']==recipe];require(tr and dv,'missing recipe split')
        rec={'recipe':recipe,'train':len(tr),'dev':len(dv),'history':[]};report['lessons'].append(rec);start=br3.snapshot(model);initial=assess_(dv,dd);rec['initial']=compact(initial)
        verified=[r for r in tr if r['item'] is not None and td[r['id']]['winner'] is not None and r['item']['options'][td[r['id']]['winner']] in r['expected']];rec['teacher_verified']=len(verified)
        rng.shuffle(verified);best_state=start;best_rank=(initial['correct'], -initial['hlr_wrong'],initial['semantic_correct']);best_result=initial;lr=a.lr;seen=set();accepted=0
        for i in range(0,len(verified),a.batch):
            chunk=verified[i:i+a.batch];require(not seen&{r['id'] for r in chunk},'repeated new composition');seen.update(r['id'] for r in chunk)
            # Train only verified interpretations, never the dev/exam labels.
            replay=rng.sample(prior,min(len(prior),max(1,len(chunk)//3)));batch=chunk+replay
            model.train();opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False);opt.zero_grad(set_to_none=True)
            zz=logits(model,r1,batch,d,torch,mem,br3);loss=torch.stack([F.cross_entropy(z[None,:],torch.tensor([td[r['id']]['winner']],device=d)) for z,r in zip(zz,batch)]).mean()
            key=list(hist['train'])[updates%len(hist['train'])];rr,mm=hist['train'][key];rt=r1.tensorize(rng.sample(rr,min(3*len(chunk),len(rr))),d,mm)
            with torch.no_grad():tl,tv=br3.vectors(teacher,rt)
            ml,mv=br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
            require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
            now=assess_(dv,dd);ret=safe();prior_ok=all(assess_([r for r in dev if r['recipe']==k],dd)['correct']>=n for k,n in floors.items());safe_now=br3.safe_history(ret) and prior_ok
            rank=(now['correct'],-now['hlr_wrong'],now['semantic_correct']);rec['history'].append(dict(step=updates,loss=float(loss.detach()),lr=lr,dev=compact(now),safe=safe_now,retention=ret))
            if safe_now and rank>=best_rank:best_state=br3.snapshot(model);best_rank=rank;best_result=now;accepted+=1
            else:model.load_state_dict(best_state);lr=max(a.lr/64,lr*.5)
        model.load_state_dict(best_state);best=best_state;fresh=live(dv);final=assess_(dv,fresh);mastered=final['correct']>=a.mastery*final['total'] and best_result['correct']>=a.mastery*best_result['total'] and final['hlr_wrong']==0 and br3.safe_history(safe());rec.update(final=compact(final),new_examples=len(seen),accepted_updates=accepted,mastered=mastered)
        if mastered:
            completed.append(recipe);floors[recipe]=final['correct'];prior.extend(verified);path=a.run/f'lesson_{len(completed):02d}.pt';save(path,dict(model=best,parser_parent_sha256=rc.sha(cp),completed=list(completed),full_a1=False));rec['checkpoint_sha256']=rc.sha(path)
        else:model.load_state_dict(start);rec['rollback']=True
        print('LESSON',recipe,rec['final'],'MASTERED',mastered,flush=True)
    # Only now evaluate reserved composition groups. Same source facts are
    # available, so this is structured application, not unseen knowledge.
    exam=rows['exam_candidate'];ed=live(exam);report['exam_initial']=assess_(exam,ed,teacher);report['exam_final']=assess_(exam,ed);report['exam_by_recipe']={k:compact(assess_([r for r in exam if r['recipe']==k],ed)) for k in ev.recipes};report['retention']=br3.history_compare(hist['exam'],eb,br3.history_eval(model,r1,hist['exam'],d));report['updates_attempted']=updates;report['completed']=completed;report['weights_changed']=any(not torch.equal(v,teacher.state_dict()[k]) for k,v in model.state_dict().items());report['learning_delta']={'integrated':report['exam_final']['correct']-report['exam_initial']['correct'],'semantic_only':report['exam_final']['semantic_correct']-report['exam_initial']['semantic_correct']};report['status']='STRUCTURED_CURRICULUM_PASS' if len(completed)==len(ev.recipes) and all(s['correct']>=a.mastery*s['total'] and s['hlr_wrong']==0 for s in report['exam_by_recipe'].values()) and br3.safe_history(report['retention']) else 'PARTIAL_OR_NOT_MASTERED';report['full_a1']=False
    report['positive_heldout_delta']=report['weights_changed'] and max(report['learning_delta'].values())>0 and min(report['learning_delta'].values())>=0 and br3.safe_history(report['retention'])
    if report['status']=='STRUCTURED_CURRICULUM_PASS' and report['positive_heldout_delta']:
        require(all(rc.sha(p)==h for p,h in protected.items()),'protected state changed');path=a.run/'selected_structured.pt';save(path,dict(model=br3.snapshot(model),parser_parent_sha256=rc.sha(cp),completed=completed,full_a1=False));report['selected_sha256']=rc.sha(path)
    print('EXAM BEFORE',compact(report['exam_initial']),'AFTER',compact(report['exam_final']),'LEARNING DELTA',report['learning_delta'],flush=True)

def self_test():
    # Synthetic source facts; actual HLR checkpoint is not available here.
    import types
    rule={'id':'r','domains':{'x':['a','b']},'branches':[{'when':{'x':'a'},'then':'A'},{'when':{'x':'b'},'then':'B'}],'source_refs':[{'source_id':'rule'}]}
    recipe={'id':'rec','rule_id':'r','selector':{'kind':'things'},'query_relation':'form','outputs':{'A':{'type':'subject_field','index':0},'B':{'type':'fact_relation','relation':'alt'}}}
    plan={'units':[{'id':'u','study':[{'source_id':'s','facts':[{'status':'SOURCE_CLAIM','source_id':'s','unit_id':'u','kind':'things','subject':['alpha'],'relation':'alt','object':'beta'}]}]}]}
    e=Evidence(plan,{'rules':[rule]},{'recipes':[recipe]});p=dict(operation='apply_rule_to_studied_concept',rule_id='r',query_relation='form',bindings={'x':'a'},subject=['alpha'],subject_kind='things');r=dict(id=rc.digest(p),public=p,recipe_id='rec',group='g',expected_any_of=['alpha']);rows=prepare([r],e);changed=prepare([dict(r,expected_any_of=['beta'])],e);assert rows[0]['item']==changed[0]['item']
    def dist(edges,a,b):
        todo=[(a,0)];seen=set()
        while todo:
            n,k=todo.pop(0)
            if n==b:return k
            if n in seen:continue
            seen.add(n);todo.extend((v,k+1) for u,v in edges if u==n)
        return 16
    m=types.SimpleNamespace(r=types.SimpleNamespace(r7=types.SimpleNamespace(Input=lambda q,ed,c,g,*_: (ed,c,g))))
    def bad(*_):raise ValueError('parser failed')
    def solve(m,models,jobs,d,bs):return [dist(*j) for j in jobs]
    result=infer(rows,None,None,m,None,None,8,solve,bad)[r['id']];assert not result['parser_ok'] and rows[0]['item']['options'][result['winner']]=='alpha'
    off=infer(rows,None,None,m,None,None,8,lambda m,models,jobs,d,bs:[-1]*len(jobs),bad)[r['id']];assert off['winner'] is None
    alt=dict(p,bindings={'x':'b'});x=e.build(alt,'rec');r2=dict(id=rc.digest(alt),recipe_id='rec',group='g',public=alt,expected_any_of=['beta']);z=prepare([r2],e);res=infer(z,None,None,m,None,None,8,solve,bad)[r2['id']];assert x['options'][res['winner']]=='beta'
    print('SELF TEST 4/4 (synthetic graph solver; no neural inference)',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014-ACADEMY-LEARN'));p.add_argument('--curriculum',type=Path,default=Path('runs/NEXUS-014-ACADEMY-CURRICULUM'));p.add_argument('--composition',type=Path,default=Path('runs/NEXUS-014-ACADEMY-COMPOSITION'));p.add_argument('--rules',type=Path,default=Path('academy_english_a1_rules.json'));p.add_argument('--config',type=Path,default=Path('academy_english_a1_composition.json'));p.add_argument('--cues',type=Path,default=Path('academy_english_a1_learning_cues.json'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.001);p.add_argument('--mastery',type=float,default=.90);a=p.parse_args();self_test()
    if a.self_test:return
    require(4<=a.batch<=32 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .85<=a.mastery<=1,'bad budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014-ACADEMY-LEARN',status='BLOCKED',new_parameters=0,core_updates=0,parser_updates=0,full_a1=False,limits=['Only structured compositions; source facts for held-out subjects are studied. All reviewed branches are represented, HLR tests reachability for each candidate and observed binding, and deterministic conjunction/uniqueness aggregates those predictions. Not free-text rule induction.','Parser is active for controlled serialization but frozen; never a veto. Semantic weights learn natural-language cue to studied candidate form/role; HLR receives the compiler’s explicit bindings. This is not end-to-end parsing of arbitrary English.','Historical 231-question benchmark is preserved, not re-evaluated. No A1 certification.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:rc.sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;rc.write(a.run/'summary.json',report);zpath=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',zpath,flush=True)
if __name__=='__main__':main()
