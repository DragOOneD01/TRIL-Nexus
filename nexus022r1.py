"""Academy Learning Process Cartography: frozen historical checkpoints, native Academy scoring,
independent text/evidence interventions, and causal activation transplants. No new learning or parser.
"""
from __future__ import annotations
import argparse, collections, copy, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-022R1-ACADEMY-CARTOGRAPHY'
SEED=220122
LAYERS=('project','context','head.0','head.2')

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def modelhash(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def signature(p):
    import nexus_academy_rules as rc
    return rc.digest({k:p[k] for k in ('rule_id','bindings')})
def answer(r,i):return None if i is None or r['item'] is None else r['item']['options'][i]
def mark(r,v):return v is not None and v in r['expected']
def choice(x):return int(x.argmax().item())
def semantic(learn,model,r1,br3,rows,d,mem,bs):
    import torch
    out={};model.eval()
    with torch.inference_mode():
        rr=[r for r in rows if r['item'] is not None]
        for i in range(0,len(rr),bs):
            c=rr[i:i+bs];zz=learn.logits(model,r1,c,d,torch,mem,br3)
            out.update({r['id']:choice(z) for r,z in zip(c,zz)})
    return out

def grade(rows,pred):
    return dict(total=len(rows),eligible=sum(r['item'] is not None for r in rows),correct=sum(mark(r,answer(r,pred.get(r['id']))) for r in rows),by_recipe={k:dict(total=sum(r['recipe']==k for r in rows),correct=sum(r['recipe']==k and mark(r,answer(r,pred.get(r['id']))) for r in rows)) for k in sorted({r['recipe'] for r in rows})})
def state_delta(old,new):
    import torch
    a=old.state_dict();b=new.state_dict();require(a.keys()==b.keys(),'checkpoint architecture mismatch');groups={}
    for k,x in a.items():
        y=b[k];g=k.split('.')[0];z=groups.setdefault(g,dict(parameters=0,changed=0,squared_delta=0.,squared_base=0.));z['parameters']+=x.numel();z['changed']+=int((x!=y).sum().item());z['squared_delta']+=float((x.float()-y.float()).square().sum().item());z['squared_base']+=float(x.float().square().sum().item())
    for z in groups.values():z['relative_l2']=(z.pop('squared_delta')/max(z.pop('squared_base'),1e-30))**.5
    return groups

def pair_rows(rows):
    groups=collections.defaultdict(list)
    for r in rows:
        x=r['item']
        if x is not None:groups[(r['recipe'],r['group'],tuple(sorted(x['options'])))].append(r)
    pairs=[]
    for key,rs in sorted(groups.items()):
        rs=sorted(rs,key=lambda r:r['id']);used=set()
        for i,a in enumerate(rs):
            if i in used:continue
            for j in range(i+1,len(rs)):
                b=rs[j]
                if j in used or set(a['expected'])&set(b['expected']) or a['item']['query']==b['item']['query']:continue
                if not set(a['expected'])<=set(a['item']['options']) or not set(b['expected'])<=set(b['item']['options']):continue
                # Match candidate descriptions as well as subject and candidate values.
                if dict(zip(a['item']['options'],a['item']['texts']))!=dict(zip(b['item']['options'],b['item']['texts'])):continue
                pairs.append((a,b));used.update((i,j));break
    random.Random(SEED).shuffle(pairs);return pairs

def variant(r,suffix,query=None,no_graph=False):
    z={**r,'id':r['id']+suffix,'item':copy.deepcopy(r['item'])}
    if query is not None:z['item']['query']=query
    if no_graph:z['item']['graphs']=[]
    return z

def live(learn,rows,lang,parser,m,models,d,bs,solve,parse):
    out={}
    for i in range(0,len(rows),bs):
        rr=rows[i:i+bs];z=learn.infer([{'id':r['id'],'item':r['item']} for r in rr],lang,parser,m,models,d,bs,solve,parse);require(not set(out)&set(z),'duplicate live IDs');out.update(z)
        print('  NATIVE EVIDENCE',min(i+bs,len(rows)),'/',len(rows),flush=True)
    return out

def evidence_audit(learn,before,after,r1,br3,rows,d,mem,bs,native,max_pairs):
    pairs=pair_rows(rows)[:max_pairs];report={'pairs':len(pairs),'pairs_available':len(pair_rows(rows)),'cases':[],'metrics':{}}
    if not pairs:return report
    variants=[];meta=[]
    for a,b in pairs:
        for r,donor in ((a,b),(b,a)):
            # Structured evidence and text independently manipulated. No new answer enters inference.
            for k,query,drop in [('aligned',None,False),('text_swapped',donor['item']['query'],False),('text_blank', 'Item: '+r['subject_text'],False),('evidence_removed',None,True),('both_removed','Item: '+r['subject_text'],True)]:
                v=variant(r,':'+k,query,drop);variants.append(v);meta.append((r,donor,k,v))
            v=variant(donor,':evidence_swapped',r['item']['query']);v['id']=r['id']+':evidence_swapped';variants.append(v);meta.append((r,donor,'evidence_swapped',v))
    # Preserve the native case ID within each condition (the legacy parser seeds its roster from it).
    conditions=('aligned','text_swapped','text_blank','evidence_removed','both_removed','evidence_swapped');n={}
    for condition in conditions:
        batch=[(r,v) for r,donor,k,v in meta if k==condition];live_rows=[{**v,'id':r['id']} for r,v in batch];nd=native(live_rows)
        n.update({v['id']:nd[r['id']] for r,v in batch})
    sp={k:semantic(learn,mm,r1,br3,variants,d,mem,bs) for k,mm in [('before',before),('after',after)]};base={}
    for r,donor,k,v in meta:
        nn=n[v['id']];nv=answer(v,nn['winner']);sem={k2:answer(v,p.get(v['id'])) for k2,p in sp.items()}
        if k=='aligned':base[r['id']]=(nv,nn['pairs'])
        x=dict(id=r['id'],donor=donor['id'],condition=k,neural_decisive=nv is not None,neural_original=mark(r,nv),neural_donor=mark(donor,nv),native_pairs_equal_to_aligned=nn['pairs']==base[r['id']][1],native_winner_equal_to_aligned=nv==base[r['id']][0],semantic_original={k2:mark(r,z) for k2,z in sem.items()},semantic_donor={k2:mark(donor,z) for k2,z in sem.items()},integrated_original={k2:mark(r,nv if nv is not None else z) for k2,z in sem.items()},integrated_donor={k2:mark(donor,nv if nv is not None else z) for k2,z in sem.items()},parser_ok=nn['parser_ok'])
        report['cases'].append(x)
    for k in conditions:
        rr=[x for x in report['cases'] if x['condition']==k];r={'total':len(rr)}
        for field in ('neural_decisive','neural_original','neural_donor','native_pairs_equal_to_aligned','native_winner_equal_to_aligned'):r[field]=sum(x[field] for x in rr)
        for field in ('semantic_original','semantic_donor','integrated_original','integrated_donor'):r[field]={m:sum(x[field][m] for x in rr) for m in sp}
        report['metrics'][k]=r;print('EVIDENCE',k,r,flush=True)
    return report

def pack_batch(r1,br3,rows,d,mem):
    texts=[];starts=[];lens=[]
    for r in rows:
        x=r['item'];starts.append(len(texts));lens.append(len(x['texts']));texts.extend([x['query'],*x['texts']])
    require(all(0<len(r1.tokenize(x))<=r1.TOKENS for x in texts),'invalid original Academy input length')
    return br3.pack(r1,texts,d,mem),starts,lens

def score_vectors(v,starts,lens):
    import torch
    v=torch.nn.functional.normalize(v,dim=-1)
    return [10*(v[i:i+1]*v[i+1:i+n+1]).sum(-1) for i,n in zip(starts,lens)]

def forward_capture(model,br3,ts,layer=None,replacement=None,query_idx=None):
    import torch
    cache=[];handle=None
    if layer is not None:
        module=model.get_submodule(layer)
        def hook(m,inp,out):
            require(isinstance(out,torch.Tensor),'non-tensor stage '+layer)
            cache.append(out.detach().clone())
            if replacement is None:return None
            require(out.shape==replacement.shape,'activation shape mismatch '+layer)
            if query_idx is None:return replacement.clone()
            v=out.clone();v[query_idx]=replacement[query_idx];return v
        handle=module.register_forward_hook(hook)
    try:
        with torch.inference_mode():_,v=br3.vectors(model,ts)
    finally:
        if handle is not None:handle.remove()
    if layer is not None:require(len(cache)==1,'stage called unexpectedly '+layer)
    return v,cache[0] if cache else None

def patch_audit(learn,before,after,r1,br3,rows,d,mem,bs,max_rows):
    import torch
    rr=[r for r in rows if r['item'] is not None];random.Random(SEED+1).shuffle(rr);rr=rr[:max_rows];res={};traces=[];parity=0;exact=0;maxerr=0.
    for i in range(0,len(rr),bs):
        chunk=rr[i:i+bs];ts,starts,lens=pack_batch(r1,br3,chunk,d,mem)
        models={'before':before,'after':after};ref={}
        for k,mm in models.items():
            v,_=forward_capture(mm,br3,ts);ref[k]=score_vectors(v,starts,lens)
            with torch.inference_mode():orig=learn.logits(mm,r1,chunk,d,torch,mem,br3)
            for x,y in zip(orig,ref[k]):
                require(torch.allclose(x,y,atol=2e-5,rtol=2e-5),'native scoring parity failure');parity+=1
        for layer in LAYERS:
            act={k:forward_capture(mm,br3,ts,layer)[1] for k,mm in models.items()}
            # Same inputs, cross-checkpoint activation swaps. Not cross-world oracle data.
            for receiver,donor in [('before','after'),('after','before')]:
                for scope in ('all','query_only'):
                    v,_=forward_capture(models[receiver],br3,ts,layer,act[donor],starts if scope=='query_only' else None);scores=score_vectors(v,starts,lens)
                    key=layer+'|'+donor+'->'+receiver+'|'+scope;out=res.setdefault(key,dict(total=0,correct=0,receiver_correct=0,donor_correct=0,informative=0,donor_choice_transfer=0,rescued=0,damaged=0))
                    for r,z,x,y in zip(chunk,scores,ref[receiver],ref[donor]):
                        p,q,s=choice(z),choice(x),choice(y);cp,cq,cs=[mark(r,answer(r,j)) for j in (p,q,s)]
                        out['total']+=1;out['correct']+=cp;out['receiver_correct']+=cq;out['donor_correct']+=cs;out['informative']+=q!=s;out['donor_choice_transfer']+=q!=s and p==s;out['rescued']+=cp and not cq;out['damaged']+=cq and not cp
                        if q!=s:traces.append(dict(id=r['id'],intervention=key,receiver=q,donor=s,patched=p,patched_correct=cp))
                        if layer=='head.2' and scope=='all':
                            err=float((z-y).abs().max().item());maxerr=max(err,maxerr);require(torch.allclose(z,y,atol=2e-5,rtol=2e-5),'exact final-vector transplant control failed');exact+=1
        print('ACTIVATION PATCH',min(i+bs,len(rr)),'/',len(rr),flush=True)
    return dict(rows=len(rr),native_score_parity=parity,exact_final_vector_control=exact,max_control_error=maxerr,metrics=res,informative_traces=traces)

def native_summary(learn,models,r1,br3,rows,d,mem,bs,native):
    nd=native(rows);report={}
    for key,mm in models.items():
        sp=semantic(learn,mm,r1,br3,rows,d,mem,bs);sem=grade(rows,sp);sem['native_correct']=sum(mark(r,answer(r,nd[r['id']]['winner'])) for r in rows);sem['native_decisive']=sum(nd[r['id']]['winner'] is not None for r in rows);sem['integrated_correct']=sum(mark(r,answer(r,nd[r['id']]['winner'] if nd[r['id']]['winner'] is not None else sp.get(r['id']))) for r in rows);report[key]=sem;print('CHECKPOINT',key,sem,flush=True)
    return report

def synthetic(r1,br3,learn,d):
    import torch
    # Pure wiring control with the original Academy encoder. No trained weights.
    b=r1.ConceptEncoder(True).to(d).eval().requires_grad_(False);a=copy.deepcopy(b)
    with torch.no_grad():a.head[0].weight.add_(.01*torch.randn_like(a.head[0].weight))
    a.eval().requires_grad_(False)
    rows=[]
    for i in range(4):
        for j in range(2):
            rows.append(dict(id=f'smoke-{i}-{j}',recipe='smoke',group=str(i),expected=['alpha' if j==0 else 'beta'],subject_text=f'item {i}',item=dict(query=f'{"first" if j==0 else "second"} form Item: item {i}',texts=['alpha form','beta form'],options=['alpha','beta'],graphs=[{'edges':[("A","C")], 'candidates':['A','B'],'goals':['C'],'winner':j} ])))
    # Synthetic deterministic stub explicitly only for report assembly smoke.
    def native(rr):
        return {r['id']:dict(winner=r['item']['graphs'][0]['winner'] if r['item']['graphs'] else None,pairs=[[r['item']['graphs'][0]['winner']]] if r['item']['graphs'] else [],parser_ok=True) for r in rr}
    return b,a,rows,native

def run(a,report):
    import torch
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    import nexus_academy_learn as learn
    d=device_for(a.device);setup(SEED,d,threads=2);protected=report['protected_before'];mem={};lesson_models={};core_models={};hist={}
    if a.smoke:
        import nexus013dar1 as r1, ast
        # Same original BR3 functions, without unrelated reference imports.
        tr=ast.parse((ROOT/'nexus014br3.py').read_text(encoding='utf-8-sig'));nodes=[n for n in tr.body if isinstance(n,ast.FunctionDef) and n.name in ('pack','vectors')];require(len(nodes)==2,'BR3 API missing');ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'nexus014br3.py','exec'),ns);br3=SimpleNamespace(pack=ns['pack'],vectors=ns['vectors']);before,after,rows,native=synthetic(r1,br3,learn,d);dev=rows;report['smoke_limit']='Random encoder weights; synthetic graph stub only, not a cognitive result.'
    else:
        import nexus014a as academy,nexus014academy_dr2r1a as prev,nexus014dr2 as dr,nexus011 as lang,nexus012r6 as m
        r1=academy.r1;br3=prev.base.br3
        a.curriculum=a.checkpoints/'NEXUS-014-ACADEMY-CURRICULUM';a.composition=a.checkpoints/'NEXUS-014-ACADEMY-COMPOSITION';a.rules=ROOT/'academy_english_a1_rules.json';a.config=ROOT/'academy_english_a1_composition.json';a.cues=ROOT/'academy_english_a1_learning_cues.json'
        data,ev=learn.load_inputs(a,report);protected.update(report['curriculum_inputs']);cuepack=read(a.cues);cues={signature(t):t for t in cuepack['templates']};require(len(cues)==len(cuepack['templates']),'duplicate cue signatures')
        parent=a.academy or a.checkpoints/'NEXUS-014-ACADEMY-LEARN';pc=parent/'selected_structured.pt';ps=read(parent/'summary.json');require(ps['status']=='STRUCTURED_CURRICULUM_PASS' and ps['protected_unchanged'] and sha(pc)==ps['selected_sha256'],'Academy checkpoint not validated')
        require({str(Path(k).resolve()):v for k,v in ps['curriculum_inputs'].items()}=={str(Path(k).resolve()):v for k,v in report['curriculum_inputs'].items()},'historical curriculum hashes differ');protected.update({str(pc):sha(pc),str(parent/'summary.json'):sha(parent/'summary.json')})
        ar=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);mem=ar.obj('anchor_labels.json')['words'];before=academy.cart.encode_model(ar.checkpoint('direct_candidate.pt')['state'],d);protected.update(ar.inputs)
        st=load(pc);cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';require(st['parser_parent_sha256']==sha(cp),'Academy parser parent mismatch');protected[str(cp)]=sha(cp);after=r1.ConceptEncoder(True).to(d);after.load_state_dict(st['model'],strict=True);parser=dr.load_candidate(cp,d).eval().requires_grad_(False);del st
        r9=m.r.r9;core_models,hashes,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
        for k,rel in r9.CHECKPOINTS.items():protected[str(a.checkpoints/rel)]=hashes[k]
        for v in core_models.values():v.eval().requires_grad_(False)
        core_models['parser']=parser
        def native(rr):return live(learn,rr,lang,parser,m,{k:v for k,v in core_models.items() if k!='parser'},d,a.batch,dr.cr1.neural_solve,prev.parse_graphs)
        def prepare(split):
            rr=learn.prepare(data[split],ev,cues,split);raw={r['id']:r for r in data[split]}
            for r in rr:r['subject_text']=' '.join(raw[r['id']]['public']['subject'])
            return rr
        rows=prepare('exam_candidate');dev=prepare('dev_candidate')
        # Read accepted historical snapshots, not a new training run. Verify each hash.
        lesson_index=0;report['lesson_snapshots']=[];hist={k:ps.get(k) for k in ('learning_delta','updates_attempted','completed','exam_initial','exam_final') if k in ps};hist['lessons']=[]
        for rec in ps.get('lessons',[]):
            hist['lessons'].append({k:rec.get(k) for k in ('recipe','mastered','teacher_verified','accepted_updates','initial','final','new_examples','rollback')});hist['lessons'][-1]['history']=[{k:x.get(k) for k in ('step','loss','lr','safe','dev')} for x in rec.get('history',[])]
            if not rec.get('mastered'):continue
            lesson_index+=1;path=parent/f'lesson_{lesson_index:02d}.pt';entry=dict(recipe=rec['recipe'],path=str(path),available=path.is_file());report['lesson_snapshots'].append(entry)
            if not path.is_file():continue
            require(sha(path)==rec['checkpoint_sha256'],'lesson checkpoint hash mismatch '+str(path));protected[str(path)]=sha(path);state=load(path);require(state['parser_parent_sha256']==sha(cp),'lesson parser mismatch');mm=r1.ConceptEncoder(True).to(d);mm.load_state_dict(state['model'],strict=True);mm.eval().requires_grad_(False);lesson_models[f'lesson_{lesson_index:02d}']=mm;del state
        # Do not expose source-study answers or raw training text in reports.
        for k in ('exam_initial','exam_final'):
            if isinstance(hist.get(k),dict):hist[k]={a:b for a,b in hist[k].items() if a!='details'}
        report['historical_training_log']=hist
    before.eval().requires_grad_(False);after.eval().requires_grad_(False);models={'before':before,**lesson_models,'after':after};allmodels={**models,**{'native_'+k:v for k,v in core_models.items()}};hash0={k:modelhash(v) for k,v in allmodels.items()}
    report['device']=str(d);report['exam_rows']=len(rows);report['dev_rows']=len(dev);report['learning_trajectory']={};old=before
    for k,mm in models.items():
        z={'exam_semantic_only':grade(rows,semantic(learn,mm,r1,br3,rows,d,mem,a.batch)),'dev_semantic_only':grade(dev,semantic(learn,mm,r1,br3,dev,d,mem,a.batch)),'delta_from_previous':state_delta(old,mm),'delta_from_initial':state_delta(before,mm)};report['learning_trajectory'][k]=z;old=mm;print('LEARNING SNAPSHOT',k,'exam',z['exam_semantic_only']['correct'],'/',len(rows),flush=True)
    report['native_vs_semantic']=native_summary(learn,{'before':before,'after':after},r1,br3,rows,d,mem,a.batch,native)
    report['text_evidence_interventions']=evidence_audit(learn,before,after,r1,br3,rows,d,mem,a.batch,native,a.max_pairs)
    report['activation_cartography']=patch_audit(learn,before,after,r1,br3,rows,d,mem,a.batch,a.max_patch)
    report['weights_unchanged']={k:modelhash(v)==hash0[k] for k,v in allmodels.items()};require(all(report['weights_unchanged'].values()),'weights modified')
    report['status']='SMOKE_ONLY' if a.smoke else 'CARTOGRAPHY_COMPLETE' if report['text_evidence_interventions']['pairs']>0 else 'CARTOGRAPHY_PARTIAL_NO_MATCHED_PAIRS'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cuda');p.add_argument('--checkpoints',type=Path,default=ROOT/'runs');p.add_argument('--reports',type=Path,default=ROOT/'runs');p.add_argument('--academy',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--batch',type=int,default=8);p.add_argument('--max-pairs',type=int,default=24);p.add_argument('--max-patch',type=int,default=96);p.add_argument('--smoke',action='store_true');a=p.parse_args();require(1<=a.batch<=16 and 1<=a.max_pairs<=64 and 1<=a.max_patch<=300,'invalid budget');a.checkpoints=a.checkpoints.resolve();a.reports=a.reports.resolve();tag=time.time_ns();root=ROOT/'runs';root.mkdir(exist_ok=True);run_dir=root/f'{NAME}-{tag}';run_dir.mkdir();t=time.monotonic()
    report=dict(stage=NAME,status='ERROR',smoke=a.smoke,new_parameters=0,weight_updates=0,protected_before={},limits=['Historical exam previously used in Academy evaluation; not a new blind generalization exam.','Frozen historical snapshots, not replay of individual optimizer steps. Parameter changes and activation transplants cannot localize all learned knowledge.','Native infer receives separately compiled evidence graphs; cue swapping changes the semantic scorer input only. This experiment diagnoses that separation, not unrestricted text comprehension.','Matched pairs are chosen by subject, recipe, candidate set and disjoint grades for evaluation only. No grade enters the real inference call; original infer ignores expected fields.','Final-layer all-vector patch is an exact positive control, not proof of semantic factorization. Query-only patch mixes representation spaces.','Removing graph evidence may cause an unverified semantic fallback under original assess policy. Native and integrated accuracy are reported separately.','No reverse text decoder, no free-language console, no promotion.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['protected_after']={k:sha(k) if Path(k).is_file() else None for k in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after'];report['seconds']=time.monotonic()-t
        if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        write(run_dir/'summary.json',report);out=root/f'{NAME}_report_{tag}.zip'
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:z.write(run_dir/'summary.json','summary.json');z.write(Path(__file__),'source/nexus022r1.py')
        print(report['status'],'REPORT',out,flush=True)
    return int(report['status'] in ('ERROR','INTEGRITY_FAILURE'))
if __name__=='__main__':raise SystemExit(main())
