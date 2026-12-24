"""013D-A-R5: staged semantic and cognitive plasticity, matched frozen controls.
Discrete retrieval / graph construction remains non-differentiable. The semantic
loss differentiates through semantic probabilities into the encoder and verifier;
core/head education uses graph supervision + typed/compositional replay separately.
No automatic promotion. Historical exam rows are diagnostic/retention only.
"""
import argparse, collections, copy, math, random, re, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus013dar4 as r4
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem
r3,r2,r1,wn,r9,K=r4.r3,r4.r2,r4.r1,r4.wn,r4.r9,r4.K
r7,r6,r007=r9.r7,r9.r6,r9.r007
ROOT=Path(__file__).resolve().parent
SEED=131551
ARMS=('frozen','semantic','selective','cognitive','full')


def diagnostic(q):
    out={}
    for key in ('records','fixed_records'):
        hit=wronghit=miss=0
        for y,o,row in zip(q['labels'],q['outputs'],q[key]):
            cats={int(k) for h in row['heads'] for m in h['modes'].values() for k,v in m['pred'].items() if int(k)>=0 and 0<v<r7.UNREACH and m['pred'].get('-1',m['pred'].get(-1))==r7.UNREACH}
            hit+=y in cats;wronghit+=o['adaptive']!=y and y in cats;miss+=o['adaptive']!=y and y not in cats
        out[key]=dict(n=len(q['labels']),category_reachable=hit,wrong_with_category=wronghit,wrong_without_category=miss)
    return out


def fresh(rows,ban,seed=SEED):
    # No historical training, validation or exam IDs/headwords/glosses in the fresh split.
    # Relax only the old minimum definition length, not disjointness. Scarce
    # categories are explicitly absent if insufficient, preventing full PASS.
    rng=random.Random(seed);groups={c:[] for c in wn.CODES};seen=set();gg=set()
    candidates={c:[] for c in wn.CODES}
    for r in rows:
        if r['code'] not in groups or r['id'] in ban['id'] or set(r['words'])&ban['word']:continue
        g=wn.mask_gloss(r['gloss'],r['words']);ws=[w for w in r['words'] if w not in r1.ANCHOR_MEMORY and re.fullmatch(r'[a-z][a-z -]*',w) and len(w.encode())<=wn.WORDMAX]
        if not ws or g in ban['gloss'] or not 5<=len(g.encode())<=wn.GLOSSMAX or not 1<=len(r1.tokenize(g))<=r1.TOKENS:continue
        candidates[r['code']].append((r,ws,g))
    for c in sorted(candidates,key=lambda c:(len(candidates[c]),c)):
        rr=sorted(candidates[c],key=lambda q:q[0]['id']);rng.shuffle(rr)
        for r,ws,g in rr:
            if g in gg:continue
            avail=sorted(set(ws)-seen,key=lambda w:(len(w),w))
            if not avail:continue
            w=avail[0];seen.add(w);gg.add(g);groups[c].append(dict(id=r['id'],word=w,gloss=g,label=wn.CODES.index(c)))
    data={s:[] for s in r1.SPLITS};counts={c:len(rr) for c,rr in groups.items()}
    for c,rr in groups.items():
        n=min(40,len(rr)//3)
        if n<8:
            n=min(8,len(rr)//2) # historical Train replay supplies rare-category education
            if n<8:continue
        data['dev']+=rr[:n];data['exam']+=rr[n:2*n];data['train']+=rr[2*n:2*n+120]
    for rr in data.values():rng.shuffle(rr)
    if not data['train'] or len({r['label'] for r in data['exam']})<2:raise ValueError('insufficient independent WordNet concepts')
    wn.validate(data)
    for f in ban:
        if ban[f]&{r[f] for rr in data.values() for r in rr}:raise ValueError('historical leakage '+f)
    return data,counts


def swapped(rows,seed):
    rng=random.Random(seed);by=collections.defaultdict(list)
    for r in rows:by[r['label']].append(r)
    cs=sorted(by);return [dict(r,gloss=(q:=rng.choice(by[cs[(cs.index(r['label'])+1)%len(cs)]]))['gloss'],label=q['label']) for r in rows]


def fuse(x,p):
    """R4 feature interface. Soft probabilities/logs remain differentiable.
    Argmax indicators are discrete; graph features and foundation stay fixed."""
    hard=F.one_hot(p.argmax(-1),K).to(p.dtype);m=p.amax(-1,keepdim=True).expand_as(p)
    return torch.cat((p[...,None],x[...,1:2],hard[...,None],x[...,3:4],m[...,None],x[...,5:6],p.clamp_min(1e-8).log()[...,None]/18,x[...,7:47],(hard*x[...,46])[...,None]),-1)


def trainable(enc,mode):
    enc.requires_grad_(mode=='all')
    if mode=='selective':
        for m in (enc.context,enc.attn,enc.head):m.requires_grad_(True)
    return [p for p in enc.parameters() if p.requires_grad]


def p_tensor(enc,ts):return enc(*ts[:3]).softmax(-1)


@torch.no_grad()
def predict(enc,net,ts,x,d,force_seed=None):
    enc.eval();net.eval();out=[];prior=[];rng=random.Random(force_seed)
    for i in range(0,len(x),64):
        p=p_tensor(enc,tuple(t[i:i+64] for t in ts))
        if force_seed is not None:
            p=p.clone()
            for j,c in enumerate(p.argmax(-1).tolist()):
                b=rng.choice([k for k in range(K) if k!=c]);p[j,c],p[j,b]=p[j,b].clone(),p[j,c].clone()
        prior+=p.cpu().tolist();v=x[i:i+64].to(d)
        pp=p[:,None,:].expand(-1,v.shape[1],-1);out+=net(fuse(v,pp)).softmax(-1).cpu().tolist()
    return prior,out


def last_pred(pp):return [r3.top(s[-1]) for s in pp]


def retention_delta(rows,b,p):
    return r4.recovery(rows,b,p)


def semantic_fit(mode,enc,net,x,ts,dx,ds,replay,dev_replay,foundation,base,d,steps):
    # Same labeled Train and replay samples for all arms, same initialization.
    setup(SEED+71,d);pars=trainable(enc,mode);net.requires_grad_(True);opt=torch.optim.AdamW([{'params':net.parameters(),'lr':.001},{'params':pars,'lr':.00015}],foreach=False)
    rx,rs,old_train=replay;vx,vs,old_dev=dev_replay;hist=[];best=None;rng=random.Random(SEED+72);rng_old=random.Random(SEED+73)
    by=collections.defaultdict(list)
    for i,y in enumerate(ts[-1].tolist()):by[y].append(i)
    classes=sorted(by);base_dev=[r1.predict(base,t) for t in old_dev];base_labels=[[p for p,_ in b] for b in base_dev]
    def evaluate(step,loss):
        nonlocal best
        _,pp=predict(enc,net,ds,dx,d);_,rp=predict(enc,net,vs,vx,d);corr=sum(p==y for p,y in zip(last_pred(pp),ds[-1].tolist()));roles=sum(p==y for p,y in zip(last_pred(rp),vs[-1].tolist()))
        losses=sum(a==int(y) and b[0]!=int(y) for t,bb in zip(old_dev,base_labels) for a,b,y in zip(bb,r1.predict(enc,t),t[-1].tolist()))
        key=(losses==0,roles>=.9*len(vs[-1]),corr,roles,-losses);hist.append(dict(step=step,loss=loss,dev_correct=corr,dev_n=len(ds[-1]),role_correct=roles,role_n=len(vs[-1]),foundation_lost=losses))
        if best is None or key>best[0]:best=(key,step,r1.snapshot(enc),r1.snapshot(net))
    # Keep zero-step control available for rollback, explicitly report chosen step.
    evaluate(0,None)
    for step in range(1,steps+1):
        enc.train();net.train();a=torch.tensor([rng.choice(by[rng.choice(classes)]) for _ in range(32)],device=d);b=torch.tensor([rng.randrange(len(rs[-1])) for _ in range(16)],device=d)
        yy=torch.cat((ts[-1][a],rs[-1][b]));tt=tuple(torch.cat((t[a],v[b])) for t,v in zip(ts[:3],rs[:3]));v=torch.cat((x[a.cpu()],rx[b.cpu()])).to(d)
        p=p_tensor(enc,tt);pp=p[:,None,:].expand(-1,v.shape[1],-1);logit=net(fuse(v,pp));loss=F.cross_entropy(logit.flatten(0,1),yy.repeat_interleave(v.shape[1]))
        # Explicit erroneous prior injection, independent of the target; graph unchanged.
        perm=torch.roll(p,shifts=1+step%(K-1),dims=-1);f=net(fuse(v,perm[:,None,:].expand_as(pp)));loss=loss+.25*F.cross_entropy(f.flatten(0,1),yy.repeat_interleave(v.shape[1]))
        if pars:
            loss=loss+.5*F.nll_loss(p.clamp_min(1e-8).log(),yy)
            t=old_train[step%len(old_train)];idx=torch.tensor([rng_old.randrange(len(t[-1])) for _ in range(16)],device=d);t=tuple(v[idx] for v in t)
            with torch.no_grad():teach=base(*t[:3]).softmax(-1)
            logits=enc(*t[:3]);loss=loss+F.cross_entropy(logits,t[-1])+.25*F.kl_div(logits.log_softmax(-1),teach,reduction='batchmean')
        opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(list(net.parameters())+pars,1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//8)==0 or step==steps:evaluate(step,float(loss.detach()));print('SEMANTIC',mode,hist[-1],flush=True)
    enc.load_state_dict(best[2]);net.load_state_dict(best[3]);enc.eval();net.eval();return best[1],hist


def core_delta(base,cand):
    aa,bb=base['predictions'],cand['predictions'];assert len(aa)==len(bb)
    out=collections.defaultdict(lambda:dict(n=0,lost=0,new_wrong=0,trace_lost=0))
    for a,b in zip(aa,bb):
        assert (a['group'],a['keys'],a['expected'],a['order'])==(b['group'],b['keys'],b['expected'],b['order'])
        z=out[a['keys'][0]];z['n']+=1;z['lost']+=bool(a['correct'] and not b['correct']);z['new_wrong']+=bool((a['correct'] or a.get('abstained',False)) and not b['correct'] and not b.get('abstained',False));z['trace_lost']+=bool(a.get('trace_correct') is True and b.get('trace_correct') is not True)
    return dict(out)


def retained(delta):return all(not (v['lost'] or v['new_wrong'] or v['trace_lost']) for v in delta.values())


def core_step(models,typed,old,edges,d,seed):
    core,head=models['core'],models['head'];core.train();head.train()
    logits=r007.typed_logits(core,list(map(r007.public,typed)),d);loss=F.cross_entropy(logits,torch.tensor([ord(q.answer) for q in typed],device=d));loss.backward();v=float(loss.detach())
    p,t=r6.rollout(core,list(map(r6.public,old)),d,'soft_corrupt',seed,.25);loss=r6.loss_for(p,t,old,d,'soft_corrupt');(.5*loss).backward();v+=.5*float(loss.detach())
    # Actual public semantic-graph edges (not target category labels) supervise
    # the learned transition head, with gradients into HLR's first blocks.
    prompts=torch.tensor([r9.r3.TOK.prompt('R:'+a+'>'+b) for a,b in edges],device=d);z=core.run_blocks(core.embed(prompts),0,2)[:,-1];e=head.endpoints(head.encoder(z)).reshape(-1,2,r7.N);y=torch.tensor([[r9.IDX[a],r9.IDX[b]] for a,b in edges],device=d);loss=F.cross_entropy(e.reshape(-1,r7.N),y.flatten());loss.backward();return v+float(loss.detach())


def core_fit(models,records,d,steps,root):
    # Candidate models separate from original. No mutation to original files.
    candidate={k:copy.deepcopy(v) for k,v in models.items()};core,head=candidate['core'],candidate['head'];core.requires_grad_(True);head.requires_grad_(True)
    edges=sorted({tuple(e) for q in records for h in q['heads'] for m in h['modes'].values() for e in m['graph']['edges']});assert edges
    # Historical cognitive graph exclusions up to 009, distinct fresh splits.
    rows=r007.datasets(SEED+9000,4,1,r9.historical());rng=random.Random(SEED+80);pars=list(core.parameters())+list(head.parameters());opt=torch.optim.AdamW(pars,lr=1e-5,foreach=False,fused=False);hist=[];best=None
    def assess(m,split):return r007.assess(m['core'],m['head'],m['controller'],rows[split],d,8,tuple(r9.REF['thresholds']['learned']),SEED+89)
    baseline=assess(models,'dev')
    for step in range(1,steps+1):
        opt.zero_grad(set_to_none=True);loss=core_step(candidate,rng.choices(rows['train']['typed'],k=4),rng.choices(rows['train']['old'],k=2),rng.choices(edges,k=16),d,SEED+step);torch.nn.utils.clip_grad_norm_(pars,1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//4)==0 or step==steps:
            res=assess(candidate,'dev');delta=core_delta(baseline,res);key=(retained(delta),-sum(v['lost']+v['new_wrong']+v['trace_lost'] for v in delta.values()));hist.append(dict(step=step,loss=loss,dev_delta=delta));print('CORE',step,key,flush=True)
            if best is None or key>best[0]:best=(key,step,r1.snapshot(core),r1.snapshot(head))
    core.load_state_dict(best[2]);head.load_state_dict(best[3]);core.requires_grad_(False).eval();head.requires_grad_(False).eval();exam_base=assess(models,'exam');exam_cand=assess(candidate,'exam');delta=core_delta(exam_base,exam_cand)
    write_json(root/'core_retention.json',dict(history=hist,selected_step=best[1],dev_retained=best[0][0],exam_delta=delta,exam_retained=retained(delta),base=exam_base,candidate=exam_cand))
    save(root/'core_candidate.pt',dict(core=best[2],head=best[3],step=best[1]));return candidate,dict(dev_retained=best[0][0],exam_retained=retained(delta),step=best[1],changed_core=sum(not torch.equal(v,models['core'].state_dict()[k].cpu()) for k,v in best[2].items()),changed_head=sum(not torch.equal(v,models['head'].state_dict()[k].cpu()) for k,v in best[3].items()))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for flag,default in [('previous','NEXUS-013DAR4'),('epistemic-from','NEXUS-013DAR3'),('recursive-from','NEXUS-013DAR2'),('foundation-from','NEXUS-013DAR1'),('lexical-from','NEXUS-013DA')]:p.add_argument('--'+flag,type=Path,default=Path('runs')/default)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR5'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--wordnet',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=512);p.add_argument('--core-steps',type=int,default=64);p.add_argument('--semantic-only',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--oracle-graphs',action='store_true');a=p.parse_args(argv);a.small=False
    if not 8<=a.steps<=4096 or not 1<=a.core_steps<=512:p.error('steps out of range')
    if a.smoke and not a.oracle_graphs:p.error('smoke requires oracle graphs')
    if a.oracle_graphs and not a.semantic_only:p.error('oracle graph mode requires semantic-only')
    d=device_for(a.device);setup(SEED,d);start=time.perf_counter();reset_mem(d)
    if a.audit_only:
        x=torch.randn(2,3,K,r4.FEATURES);p=torch.randn(2,3,K).softmax(-1).requires_grad_();r4.PrefixVerifier()(fuse(x,p)).sum().backward();assert p.grad is not None;print('AUDIT PASS',flush=True);return
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False);paths=[];models={};hashes={};oldsets=[];coreinfo=None;diag=None
    enc=r1.ConceptEncoder(True).to(d);base=r1.ConceptEncoder(True).to(d);net=r4.PrefixVerifier().to(d)
    if a.smoke:
        public,data,teachers=r2.fixture();foundation=r1.foundation(smoke=True);lex=r2.Lexicon(public,teachers,set());source=dict(kind='synthetic_fixture');history=[];oldrole=r3.role_challenge();legacy=[]
    else:
        dirs=[a.lexical_from,a.foundation_from,a.recursive_from,a.epistemic_from,a.previous];data_paths=[r3.checked(q,'curriculum.json') for q in dirs];paths+=data_paths
        raw=[r2.read_json(q) for q in data_paths];oldsets=[raw[0],raw[1]['wordnet'],*raw[2:]];foundation={l:raw[1][l] for l in r1.LEVELS[:3]};ban,teachers=r2.history(raw[0],raw[1]);
        for dd in oldsets[2:]:
            wn.validate(dd)
            for f in ban:ban[f].update(r[f] for rr in dd.values() for r in rr)
        recmanifest=r3.checked(a.recursive_from,'manifest.json');anchorpath=r3.checked(a.recursive_from,'anchor_labels.json');paths += [recmanifest,anchorpath];anchors=r2.read_json(anchorpath);ban['id'].update(anchors['synsets'])
        wp=a.wordnet or a.lexical_from/'wordnet_source.archive';paths.append(wp)
        if wp.stat().st_size>wn.LIMIT:raise ValueError('archive too large')
        text,lic=wn.archive_data(wp.read_bytes());sha=wn.sha(text.encode('ascii'))
        for q in dirs:
            paths.extend([q/'manifest.json',q/'summary.json'])
            if r2.read_json(q/'manifest.json')['source']['data_sha256']!=sha:raise ValueError('WordNet source differs')
        public=r2.parse_taxonomy(text);data,eligible=fresh(wn.parse_nouns(text),ban);del text;source=dict(kind='WordNet 3.0',data_sha256=sha,eligible=eligible);(root/'WORDNET-LICENSE.txt').write_bytes(lic)
        excluded={r['id'] for dd in oldsets for s in ('dev','exam') for r in dd[s]}|{r['id'] for rr in data.values() for r in rr}
        known=teachers+oldsets[2]['train']+r2.read_json(recmanifest)['teacher_roots'];oldlex=r2.Lexicon(public,known,excluded)
        if oldlex.labels!=anchors['synsets'] or oldlex.words!=anchors['words']:raise ValueError('R2 memory reconstruction mismatch')
        lex=r2.Lexicon(public,known+oldsets[3]['train'],excluded); # R4 memory exactly, no additional anchors
        dp=r3.checked(a.recursive_from,'direct_candidate.pt');bp=r3.checked(a.foundation_from,'progressive_hier/composition.pt');np=r3.checked(a.previous,'investigation_verifier.pt');paths.extend([dp,bp,np]);enc.load_state_dict(load(dp)['state']);base.load_state_dict(load(bp)['state']);st=load(np);net.load_state_dict(st['model']);
        # Diagnostic only; never used for fit, calibration or selection.
        prevpred=r3.checked(a.previous,'normal_predictions.json');paths.append(prevpred);diag=diagnostic(r2.read_json(prevpred));write_json(root/'r4_diagnostic.json',diag);print('R4 DIAGNOSTIC',diag,flush=True)
        # Historical Train only, balanced additional replay. No prior exam rows in fit.
        rng=random.Random(SEED+1);history=[]
        for c in range(K):
            rr=[r for dd in oldsets for r in dd['train'] if r['label']==c];rng.shuffle(rr);history+=rr[:40]
        legacy=oldsets[-1]['exam'];oldrole=r3.role_challenge()
        if not a.oracle_graphs:models,hashes,_=r9.load_models(a,d);paths.extend(a.checkpoints/v for v in r9.CHECKPOINTS.values())
    protected={str(q):file_hash(q) for q in paths};base.requires_grad_(False).eval();enc.eval();net.eval();write_json(root/'curriculum.json',data)
    # R4's semantic probability memory is the old lexical map, not the expanded graph map.
    memory=lex.words if a.smoke else oldlex.words
    train=data['train']+history;rp=r3.replay_rows(foundation,'train');rv=r3.replay_rows(foundation,'dev',6);role=r3.role_challenge(SEED+55);sets={'normal':data['exam'],'counterfactual':swapped(data['exam'],SEED+3),'role':role,'historical_role':oldrole};
    if legacy:sets['historical_r4']=legacy
    def prepare(rows,mm,seed):
        rec,x,fx,stats=r4.get_prefixes(rows,lex,mm,d,a.oracle_graphs,enc,base,memory,seed);return rec,x,stats
    trainrec,x,tc=prepare(train,models,SEED+11);print('TRAIN GRAPHS',tc,flush=True)
    if not a.semantic_only:cm,coreinfo=core_fit(models,trainrec,d,a.core_steps,root)
    del trainrec
    def make_inputs(mm,xtrain=None):
        stats={'train':tc} if xtrain is not None else {};result={}
        allsets={'train':train,'dev':data['dev'],'replay_train':rp,'replay_dev':rv,**sets}
        for i,(name,rows) in enumerate(allsets.items()):
            if name=='train' and xtrain is not None:xx=xtrain
            else:
                rec,xx,ss=prepare(rows,mm,SEED+11+i);stats[name]=ss;del rec
            result[name]=(xx,r1.tensorize(rows,d,memory))
        return result,stats
    frozen,fs=make_inputs(models,x);del x
    changed,cs=make_inputs(cm) if coreinfo is not None else (None,None)
    old_train=[r1.tensorize(foundation[l]['train'],d,{}) for l in r1.LEVELS[:3]];old_dev=[r1.tensorize(foundation[l]['dev'],d,{}) for l in r1.LEVELS[:3]];old_exam={l:r1.tensorize(foundation[l]['exam'],d,{}) for l in r1.LEVELS[:3]}
    def evaluate(e,n,inputs,stop,safe):
        out={};preds={};ret={};
        for name,rows in sets.items():
            xx,ts=inputs[name];prior,pp=predict(e,n,ts,xx,d);final=last_pred(pp);adaptive=[r3.top(r4.simulate(s,stop)[1]) for s in pp];selected=[r4.selective(r4.simulate(s,stop)[1],safe) for s in pp];out[name]=dict(fixed=r2.metrics(rows,final),adaptive=r2.metrics(rows,adaptive),safe=r2.metrics(rows,selected),recovery=r4.recovery(rows,[r3.top(p) for p in prior],adaptive));preds[name]=dict(ids=[r['id'] for r in rows],labels=[r['label'] for r in rows],prior=[r3.top(p) for p in prior],fixed=final,adaptive=adaptive,safe=selected,probabilities=pp)
            if name in ('normal','counterfactual'):
                fp,ff=predict(e,n,ts,xx,d,SEED+99);forced=[r3.top(r4.simulate(q,stop)[1]) for q in ff];out[name]['forced']=r2.metrics(rows,forced);out[name]['forced_recovery']=r4.recovery(rows,[r3.top(q) for q in fp],forced);preds[name]['forced_prior']=[r3.top(q) for q in fp];preds[name]['forced']=forced
        for l,t in old_exam.items():
            a0=[p for p,_ in r1.predict(base,t)];p0=[p for p,_ in r1.predict(e,t)];ret[l]=dict(metrics=r2.metrics(foundation[l]['exam'],p0),delta=retention_delta(foundation[l]['exam'],a0,p0))
        return out,preds,ret
    # Baseline unmodified R4; baseline selection policy is original checkpoint.
    if a.smoke:b_stop=b_safe=None
    else:b_stop,b_safe=st['stop'],st['safe']
    results={};logs={};decisions={};arms=ARMS if changed is not None else ARMS[:3]
    for arm in arms:
        e=copy.deepcopy(enc);n=copy.deepcopy(net);inputs=changed if arm in ('cognitive','full') else frozen;mode='all' if arm in ('semantic','full') else 'selective' if arm=='selective' else 'none'
        xx,tt=inputs['train'];dx,ds=inputs['dev'];rx,rs=inputs['replay_train'];vx,vs=inputs['replay_dev'];step,h=semantic_fit(mode,e,n,xx,tt,dx,ds,(rx,rs,old_train),(vx,vs,old_dev),foundation,base,d,a.steps)
        _,pp=predict(e,n,ds,dx,d);stop=r4.calibrate(data['dev'],pp);safe=r4.calibrate_safe(data['dev'],pp,stop);_,rrp=predict(e,n,vs,vx,d);devroles=sum(p==y for p,y in zip(last_pred(rrp),vs[-1].tolist()));devcorrect=sum(p==r['label'] for p,r in zip(last_pred(pp),data['dev']));devret=sum(r4.recovery(foundation[l]['dev'],[p for p,_ in r1.predict(base,t)],[p for p,_ in r1.predict(e,t)])['lost'] for l,t in zip(r1.LEVELS[:3],old_dev));coreok=arm not in ('cognitive','full') or coreinfo['dev_retained'];decisions[arm]=dict(key=[devret==0 and coreok and devroles>=.9*len(vs[-1]),devcorrect,devroles,-devret],step=step,stop=stop,safe=safe);logs[arm]=h
        save(root/(arm+'.pt'),dict(encoder=r1.snapshot(e),verifier=r1.snapshot(n),step=step,stop=stop,safe=safe,core_variant='candidate' if inputs is changed else 'original'));del e,n
    selected=max(decisions,key=lambda k:decisions[k]['key']);write_json(root/'selection.json',dict(selected=selected,dev=decisions));write_json(root/'training.json',logs)
    print('DEV SELECTED',selected,decisions[selected]['key'],flush=True)
    out,preds,ret=evaluate(enc,net,frozen,b_stop,b_safe);results['r4']=dict(results=out,retention=ret);write_json(root/'r4_predictions.json',preds)
    base_preds=preds
    for arm in arms:
        e=copy.deepcopy(enc);n=copy.deepcopy(net);st_arm=load(root/(arm+'.pt'));e.load_state_dict(st_arm['encoder']);n.load_state_dict(st_arm['verifier']);inputs=changed if arm in ('cognitive','full') else frozen
        out,preds,ret=evaluate(e,n,inputs,st_arm['stop'],st_arm['safe']);results[arm]=dict(results=out,retention=ret,encoder_changed=sum(not torch.equal(v,enc.state_dict()[k].cpu()) for k,v in st_arm['encoder'].items()),verifier_changed=sum(not torch.equal(v,net.state_dict()[k].cpu()) for k,v in st_arm['verifier'].items()),versus_r4={name:r4.recovery(rows,base_preds[name]['adaptive'],preds[name]['adaptive']) for name,rows in sets.items()});write_json(root/(arm+'_predictions.json'),preds);print('EXAM',arm,out['normal']['adaptive']['accuracy'],flush=True);del e,n,st_arm
    selected=max(decisions,key=lambda k:decisions[k]['key']);res=results[selected];n=res['results']['normal']['adaptive'];c=res['results']['counterfactual']['adaptive'];s=res['results']['normal']['safe'];classes={r['label'] for r in data['exam']};macro=lambda m:sum(m['per_class'][wn.CLASSES[wn.CODES[j]]] for j in classes)/len(classes);role_acc=res['results']['role']['adaptive']['accuracy'];old_role=res['results']['historical_role']['adaptive']['accuracy'];rec=res['results']['normal']['recovery'];stats=cs if selected in ('cognitive','full') else fs
    crit=dict(real_wordnet=not a.smoke,trained_core=not a.oracle_graphs,all_ten_fresh=len(classes)==K,normal=n['accuracy']>=.9,counterfactual=c['accuracy']>=.9,macro=min(macro(n),macro(c))>=.9,min_class=all(min(m['per_class'][wn.CLASSES[wn.CODES[j]]] for j in classes)>=.8 for m in (n,c)),selective_accuracy=s['selective_accuracy']>=.95,selective_coverage=s['coverage']>=.5,foundation_retention=all(v['delta']['lost']==0 and v['metrics']['accuracy']==1 for v in res['retention'].values()),role_retention=min(role_acc,old_role)>=.9,limited_deterioration=rec['lost']<=.05*rec['initial_correct'],r4_deterioration=res['versus_r4']['normal']['lost']<=.05*res['versus_r4']['normal']['initial_correct'],forced_recovery=res['results']['normal']['forced_recovery']['corrected']>res['results']['normal']['forced_recovery']['lost'],graph_accuracy=all(v.get('total',0)>0 and v['correct']/v['total']>=.99 for v in stats.values()),negative_probes=all(v.get('negative_total',0)>0 and v['negative_correct']==v['negative_total'] for v in stats.values()),cognitive_retention=selected not in ('cognitive','full') or coreinfo['exam_retained'],dev_gate=decisions[selected]['key'][0],originals_unchanged=protected=={str(q):file_hash(q) for q in paths})
    files=[Path(__file__),ROOT/'tests/test_nexus013dar5.py',ROOT/'NEXUS-013DAR5.md',ROOT/'nexus013dar4.py',ROOT/'nexus013dar3.py',ROOT/'nexus013dar2.py',ROOT/'nexus013dar1.py',ROOT/'nexus007.py'];write_json(root/'manifest.json',dict(seed=SEED,source=source,protected=protected,core_hashes=hashes,source_hashes={f.relative_to(ROOT).as_posix():file_hash(f) for f in files},steps=a.steps,core_steps=a.core_steps,counts={s:len(rr) for s,rr in data.items()},fresh_classes=sorted(classes),historical_train_replay=len(history),oracle=a.oracle_graphs,semantic_only=a.semantic_only))
    summary=dict(pass_all=all(crit.values()),promotion_authorized=False,selected=selected,criteria=crit,advantage=n['accuracy']>=results['r4']['results']['normal']['adaptive']['accuracy']+.03,results=results,core_candidate=coreinfo,graph_stats=dict(original=fs,candidate=cs),diagnostic=diag,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(root).as_posix():file_hash(f) for f in root.rglob('*') if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'NEXUS-013DAR5_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for f in files:z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'ADVANTAGE',summary['advantage'],'SELECTED',selected,'REPORT',report,flush=True)
if __name__=='__main__':main()
