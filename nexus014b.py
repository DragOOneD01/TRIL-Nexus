"""Academy class 1: identity grounding on the real R1 encoder, no new parameters.
Closed roster of 80 previously taught educational senses; teacher-authored paraphrases.
Train-only prototype learning; Dev-only selection; Exam read after selection.
"""
import argparse, collections, json, random, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus014a as a14
import nexus013dar8 as cart
from nexus.checkpoint import file_hash, write_json, save
from nexus.learning import setup, device_for
r1=a14.r1
ROOT=Path(__file__).resolve().parent
WORDS=tuple(w for ws in r1.ANCHORS for w in ws)
INDEX={w:i for i,w in enumerate(WORDS)}
CATS=tuple(r1.ANCHOR_MEMORY[w] for w in WORDS)
ARMS=('category','identity')
SEED=140101

def require(ok,msg):
    if not ok: raise ValueError(msg)

def curriculum(path=ROOT/'academy014b_lexicon.json'):
    data=json.loads(Path(path).read_text());require(set(data)==set(WORDS),'lexicon roster mismatch');out={s:[] for s in r1.SPLITS};seen=set()
    for w in WORDS:
        gs=data[w];require(len(gs)==5,'five descriptions required: '+w)
        for i,g in enumerate(gs):
            tokens=r1.tokenize(g);require(tokens and w not in tokens and len(tokens)<=r1.TOKENS,'target leakage or invalid definition '+w);key=' '.join(tokens);require(key not in seen,'duplicate description');seen.add(key)
            s='train' if i<2 else 'dev' if i==2 else 'exam';out[s].append(dict(id=f'014b:{w}:{i}',word=w,gloss=g,label=r1.ANCHOR_MEMORY[w],identity=INDEX[w],view='description'))
    return out

def lexical_exam_rows():
    return [dict(id=f'014b:lexical-exam:{w}:{i}',word=w,gloss=f.format(w),label=CATS[j],identity=j,view='name') for j,w in enumerate(WORDS) for i,f in enumerate(('the expression {}','the noun {}'))]

def lexical_rows():
    return [dict(id=f'014b:name:{w}:{i}',word=w,gloss=f.format(w),label=CATS[j],identity=j,view='name') for j,w in enumerate(WORDS) for i,f in enumerate(('the term {}','the word {}','the concept {}'))]

def encode(model,t):
    # Native penultimate representation, no new projection or ID lookup in inference.
    values=[];handle=model.head[2].register_forward_hook(lambda m,i,o:values.append(o))
    try: logits=model(*t[:3])
    finally:handle.remove()
    return logits,F.normalize(values[0],dim=-1)

def tensor(rows,d): return r1.tensorize(rows,d,{})
def select(t,ids): return tuple(x[ids] for x in t)

def labels(rows,d):return torch.tensor([r['identity'] for r in rows],device=d)

@torch.no_grad()
def vectors(model,t,batch=64):
    model.eval();ls=[];vs=[]
    for i in range(0,len(t[0]),batch):
        l,v=encode(model,tuple(x[i:i+batch] for x in t));ls.append(l);vs.append(v)
    return torch.cat(ls),torch.cat(vs)

def score(rows,scores,catpred):
    require(tuple(scores.shape)==(len(rows),len(WORDS)),'score shape mismatch')
    # Stable ties preserve explicit index; report full-roster and oracle-category results separately.
    p=scores.argmax(-1).cpu().tolist();mask=torch.tensor(CATS,device=scores.device)[None,:]==torch.tensor([r['label'] for r in rows],device=scores.device)[:,None];q=scores.masked_fill(~mask,-float('inf')).argmax(-1).cpu().tolist()
    ys=[r['identity'] for r in rows];by={};per=[]
    for c in range(len(r1.ANCHORS)):
        ids=[i for i,r in enumerate(rows) if r['label']==c];n=len(ids);k=sum(p[i]==ys[i] for i in ids);h=sum(q[i]==ys[i] for i in ids);by[str(c)]=dict(n=n,correct=k,accuracy=k/n,same_correct=h,same_accuracy=h/n);per.append(k/n)
    details=[dict(id=r['id'],word=r['word'],prediction=WORDS[p[i]],same_category_prediction=WORDS[q[i]],category_prediction=int(catpred[i]),correct=p[i]==ys[i],same_correct=q[i]==ys[i]) for i,r in enumerate(rows)]
    n=len(rows);correct=sum(a==b for a,b in zip(p,ys));same=sum(a==b for a,b in zip(q,ys));return dict(n=n,correct=correct,accuracy=correct/n,same_correct=same,same_accuracy=same/n,macro=sum(per)/len(per),min_category=min(per),category_correct=sum(int(a)==r['label'] for a,r in zip(catpred,rows)),per_category=by,rows=details)

def counterfactual(rows,scores):
    # Two distinct queries, same pair of candidates. Swap meaning, not merely display order.
    # Every unordered pair within a category, matched view index. No category labels in scores.
    ix=collections.defaultdict(list)
    for i,r in enumerate(rows):ix[r['identity']].append(i)
    n=good=0;single=0;details=[]
    for ws in r1.ANCHORS:
        for i,w in enumerate(ws):
            for v in ws[i+1:]:
                a,b=INDEX[w],INDEX[v]
                for j,k in zip(ix[a],ix[b]):
                    x=bool(scores[j,a]>scores[j,b]);y=bool(scores[k,b]>scores[k,a]);n+=1;good+=x and y;single+=x+y;details.append(dict(a=rows[j]['id'],b=rows[k]['id'],both=x and y))
    return dict(n=n,correct=good,accuracy=good/n,individual_correct=single,individual_n=2*n,rows=details)

@torch.no_grad()
def examine(model,rows,t,pt,train=None):
    l,v=vectors(model,t);_,p=vectors(model,pt);scores=v@p.T;z=score(rows,scores,l.argmax(-1).tolist());z['counterfactual']=counterfactual(rows,scores)
    if train:
        tr,tt=train;_,e=vectors(model,tt);s=v@e.T;ids=labels(tr,s.device);memory=torch.stack([s[:,ids==i].amax(-1) for i in range(len(WORDS))],-1);z['train_exemplar_memory']=score(rows,memory,l.argmax(-1).tolist());z['train_exemplar_memory']['counterfactual']=counterfactual(rows,memory)
    return z

def compact(q):return {k:compact(v) if isinstance(v,dict) else v for k,v in q.items() if k!='rows'}

@torch.no_grad()
def retention(model,sets,baseline=None):
    out={};pred=[]
    for name,t in sets.items():
        p=[x for x,_ in r1.predict(model,t)];y=t[3].tolist();b=baseline[name] if baseline is not None else p;out[name]=dict(n=len(p),correct=sum(x==z for x,z in zip(p,y)),lost=sum(x==z and q!=z for x,q,z in zip(b,p,y)));pred.append((name,p))
    return out,dict(pred)

def lost(ret):return sum(x['lost'] for x in ret.values())

def key(q,ret):return (q['accuracy'],q['same_accuracy'],q['counterfactual']['accuracy'],q['category_correct']) if lost(ret)==0 else (-1.,-1.,-1.,-1.)

@torch.no_grad()
def activation_snapshot(model,t):
    model.eval();out=collections.defaultdict(list);handles=[];mask=None
    def fn(name,pre=False):
        def f(m,i,o=None):
            z=i[0] if pre else o
            if z.ndim==3:
                mm=mask[:,:z.shape[1]];z=(z*mm[...,None]).sum(1)/mm.sum(1,keepdim=True).clamp_min(1)
            out[name].append(z.detach().cpu())
        return f
    old=torch.backends.mha.get_fastpath_enabled();torch.backends.mha.set_fastpath_enabled(False)
    try:
        for name,mod,pre in [('project',model.project[1],False),('context_ff',model.context.linear2,True),('context',model.context,False),('head',model.head[2],False)]:handles.append(mod.register_forward_pre_hook(fn(name,True)) if pre else mod.register_forward_hook(fn(name)))
        for i in range(0,len(t[0]),64):
            batch=tuple(x[i:i+64] for x in t);mask=batch[0].ne(0);model(*batch[:3])
    finally:
        for h in handles:h.remove()
        torch.backends.mha.set_fastpath_enabled(old)
    return {k:torch.cat(v) for k,v in out.items()}

def chart(reference,current):return {k:dict(cka=cart.cka(reference[k],v),effective_rank=cart.effective_rank(v),reference_rank=cart.effective_rank(reference[k])) for k,v in current.items()}

def update(model,opt,arm,b,ident,pt,replay,teacher):
    model.train();opt.zero_grad(set_to_none=True);l,v=encode(model,b);rl,_=encode(model,replay);ce=F.cross_entropy(l,b[3]);rp=F.cross_entropy(rl,replay[3]);dist=F.kl_div(F.log_softmax(rl/2,-1),F.softmax(teacher/2,-1),reduction='batchmean')*4
    _,p=encode(model,pt);sim=v@p.T/.10;il=F.cross_entropy(sim,ident);same=torch.tensor(CATS,device=sim.device)[None,:]==b[3][:,None];hard=F.cross_entropy(sim.masked_fill(~same,-1e4),ident)
    loss=ce+2*rp+dist+(il+hard if arm=='identity' else 0.)
    require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
    return [float(x.detach()) for x in (loss,ce,rp,dist,il,hard,norm)]

def run_arm(arm,initial,sets,protos,rt,teacher,devsets,devbase,acts,d,steps,interval,seed):
    setup(seed,d,threads=2);model=cart.encode_model(initial,d);opt=torch.optim.AdamW(model.parameters(),lr=1e-4,weight_decay=.01,foreach=False,fused=False);rng=random.Random(seed);dr,dt=sets['dev'];q=examine(model,dr,dt,protos);ret,_=retention(model,devsets,devbase);best=key(q,ret);state=r1.snapshot(model);selected=0;history=[dict(step=0,dev=compact(q),retention=ret,cartography=chart(acts,activation_snapshot(model,dt)))];names,nt=sets['names'];tr,tt=sets['train'];losses=[]
    for step in range(1,steps+1):
        # Progressive exposure: first familiar named forms, then balanced paraphrases, then all hard negatives.
        phase=0 if step<=steps//4 else 1 if step<=steps//2 else 2
        nname=24 if phase==0 else 8 if phase==1 else 0;ntext=32-nname
        ni=rng.sample(range(len(names)),nname);ti=rng.sample(range(len(tr)),ntext);b=tuple(torch.cat((x[ni],y[ti]),0) for x,y in zip(nt,tt));ids=torch.tensor([names[i]['identity'] for i in ni]+[tr[i]['identity'] for i in ti],device=d)
        ri=rng.sample(range(len(rt[0])),min(48,len(rt[0])));replay=select(rt,ri);losses.append(update(model,opt,arm,b,ids,protos,replay,teacher[ri]))
        if step%interval==0 or step==steps:
            q=examine(model,dr,dt,protos);ret,_=retention(model,devsets,devbase);k=key(q,ret);history.append(dict(step=step,phase=phase,dev=compact(q),retention=ret,mean_losses=[sum(x[j] for x in losses)/len(losses) for j in range(len(losses[0]))],cartography=chart(acts,activation_snapshot(model,dt))));losses=[]
            if k>best:best=k;state=r1.snapshot(model);selected=step
            print(arm,step,'DEV',q['correct'],'/',q['n'],'same',q['same_correct'],'retention lost',lost(ret),'selected',selected,flush=True)
    model.load_state_dict(state);return model,selected,history

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014B'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--placement-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--steps',type=int,default=512);p.add_argument('--interval',type=int,default=64);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--audit-only',action='store_true');a=p.parse_args(argv);require(a.steps>=4 and a.interval>0,'bad budget');d=device_for(a.device);setup(a.seed,d,threads=2);start=time.perf_counter();data=curriculum();names=lexical_rows()
    if a.audit_only:
        m=r1.ConceptEncoder(True).to(d);q=examine(m,data['dev'],tensor(data['dev'],d),tensor([dict(gloss=w,label=CATS[i]) for i,w in enumerate(WORDS)],d));require(q['n']==80,'audit size');print('AUDIT PASS', {k:len(v) for k,v in data.items()},'counterfactual pairs',q['counterfactual']['n']);return
    src=a14.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);placement=a14.Archive(a.reports,'NEXUS-014A',a.placement_report);require(placement.summary['execution_pass'] and placement.summary['first_class_to_investigate']==1,'placement not class 1');f=src.obj('curriculum.json');initial=src.checkpoint('progressive_hier/composition.pt')['state'];base=cart.encode_model(initial,d)
    historical=set()
    def visit(o):
        if isinstance(o,dict):
            if isinstance(o.get('gloss'),str):historical.add(' '.join(r1.tokenize(o['gloss'])))
            for v in o.values():visit(v)
        elif isinstance(o,list):
            for v in o:visit(v)
    visit(f);visit(placement.obj('placement_predictions.json'));visit(placement.obj('identity_association.json'))
    # Placement identity rows use `description` rather than `gloss`.
    for q in placement.obj('identity_association.json')['identity'].values():historical.update(' '.join(r1.tokenize(x['description'])) for x in q['rows'])
    overlap=[r['id'] for rows in data.values() for r in rows if ' '.join(r1.tokenize(r['gloss'])) in historical];require(not overlap,'historical exact text overlap '+str(overlap))
    sets={k:(rows,tensor(rows,d)) for k,rows in {**data,'names':names}.items()};pt=tensor([dict(gloss=w,label=CATS[i]) for i,w in enumerate(WORDS)],d);devsets={l:tensor(f[l]['dev'],d) for l in r1.LEVELS[:3]};examsets={l:tensor(f[l]['exam'],d) for l in r1.LEVELS[:3]};devret,devbase=retention(base,devsets)
    # REPLAY uses only historical train rows. Balance levels rather than overwhelm anchors.
    rng=random.Random(a.seed);replay=[]
    for l in r1.LEVELS[:3]:
        rr=f[l]['train'];replay.extend(rng.sample(rr,min(640,len(rr))))
    rt=tensor(replay,d);teacher,_=vectors(base,rt);acts=activation_snapshot(base,sets['dev'][1]);root=a.run.resolve();root.mkdir(parents=True,exist_ok=False)
    models={'initial':base};selected={'initial':0};history={}
    for arm in ARMS:
        models[arm],selected[arm],history[arm]=run_arm(arm,initial,sets,pt,rt,teacher,devsets,devbase,acts,d,a.steps,a.interval,a.seed)
        save(root/(arm+'.pt'),dict(state=r1.snapshot(models[arm]),words=list(WORDS),selected_step=selected[arm],class_number=1,arm=arm))
    # No final-exam output enters training or selection.
    examret,exambase=retention(base,examsets);require(sum(q['n'] for q in examret.values())==4480 and sum(q['correct'] for q in examret.values())==4480,'foundation reference not intact');results={};pred={};ret={};maps={};mastery={};lexrows=lexical_exam_rows();lext=tensor(lexrows,d)
    for arm,m in models.items():
        q=examine(m,*sets['exam'],pt,train=sets['train']);ret[arm],_=retention(m,examsets,exambase);pred[arm]=q;results[arm]=compact(q);maps[arm]=chart(acts,activation_snapshot(m,sets['dev'][1]));mastery[arm]={'train_descriptions':compact(examine(m,*sets['train'],pt)),'lexical_forms':compact(examine(m,lexrows,lext,pt))}
    q=results['identity'];baseline=results['category'];criteria=dict(lexical_forms=mastery['identity']['lexical_forms']['accuracy']>=.90 and mastery['identity']['lexical_forms']['category_correct']==len(lexrows),identity_global=q['accuracy']>=.90,identity_same_category=q['same_accuracy']>=.90,macro=q['macro']>=.90,min_category=q['min_category']>=.80,counterfactual_pairs=q['counterfactual']['accuracy']>=.90,foundation_retention=lost(ret['identity'])==0 and sum(x['correct'] for x in ret['identity'].values())==4480,category_on_descriptions=q['category_correct']/q['n']>=.90,selected_training=selected['identity']>0,source_integrity=all(file_hash(Path(k))==v for k,v in {**src.inputs,**placement.inputs}.items()))
    advantage=q['accuracy']>=max(results['initial']['accuracy'],baseline['accuracy'])+.03 and lost(ret['identity'])==0
    write_json(root/'mastery.json',mastery);write_json(root/'curriculum.json',data);write_json(root/'training.json',history);write_json(root/'predictions.json',pred);write_json(root/'cartography.json',maps);write_json(root/'manifest.json',dict(seed=a.seed,steps=a.steps,interval=a.interval,device=str(d),sources={**src.inputs,**placement.inputs},source_hashes={n:file_hash(ROOT/n) for n in ('nexus014b.py','academy014b_lexicon.json','nexus014a.py','nexus013dar1.py','nexus013dar8.py')},historical_exact_overlap=overlap,replay_train_ids=[r['id'] for r in replay],notes=['80 known educational senses, not unseen concept acquisition','closed roster retrieval, no category supplied for primary score','same-category diagnostic uses true category; pair test uses specified two alternatives','memory is a semantic exemplar adapter inspired by 010, not reuse of its synthetic bipolar index','no training of cognitive core; preservation by not loading or editing its checkpoints','author-authored evaluation not external benchmark; same curriculum used for reduced CPU pilot and nominal run','no automatic promotion']))
    summary=dict(pass_all=all(criteria.values()),advantage=advantage,promotion_authorized=False,criteria=criteria,selected_steps=selected,results=results,mastery=mastery,retention=ret,parameters=sum(p.numel() for p in base.parameters()),new_parameters=0,seconds=time.perf_counter()-start,output_hashes={q.name:file_hash(q) for q in root.iterdir() if q.is_file()});write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-014B_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for q in sorted(root.iterdir()):z.write(q,q.name)
        for n in ('nexus014b.py','academy014b_lexicon.json','tests/test_nexus014b.py','NEXUS-014B.md'):z.write(ROOT/n,'source/'+n)
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'REPORT',report,flush=True)
if __name__=='__main__':main()
