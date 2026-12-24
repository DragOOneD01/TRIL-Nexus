"""NCM-inspired multiscale residual vector quantization for semantic encoding.
Not the Stanford generator: no text generation or imported NCM weights.
Matched continuous, discrete, and coarse-code corruption controls. Prior JEPA
weights are not loaded. All selection is Dev-only; original checkpoints immutable.
"""
import argparse, copy, collections, itertools, json, random, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus013dar6 as r6
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem
r5,r4,r3,r2,r1,wn,K=r6.r5,r6.r4,r6.r3,r6.r2,r6.r1,r6.wn,r6.K
ROOT=Path(__file__).resolve().parent
SEED=131771; LEVELS=(1,2,4); DIM=32; CODES=64
ARMS=('continuous','rvq','rvq_corrupt')
HIST=(*r6.HIST,'NEXUS-013DAR6')

def contextual(m,x,c,e):
    n=int(x.ne(0).sum(1).max());x=x[:,:n];c=c[:,:n];e=e[:,:n];mask=x.ne(0)
    ch=m.char(c).sum(2)/c.ne(0).sum(2,keepdim=True).clamp_min(1)
    ev=F.one_hot(e,K+1)[...,1:].to(ch.dtype)
    z=m.project(torch.cat((m.word(x),ch,ev),-1))*mask[...,None]
    z=(z+m.position(torch.arange(n,device=x.device))[None])*mask[...,None]
    z=(z+F.gelu(m.local(z.transpose(1,2)).transpose(1,2)))*mask[...,None]
    z=m.context(z,src_key_padding_mask=~mask)
    a=m.attn(z).squeeze(-1).masked_fill(~mask,-1e4).softmax(1)
    h=torch.cat(((z*a[...,None]).sum(1),z.masked_fill(~mask[...,None],-1e4).amax(1)),-1)
    return z,mask,m.head(h)

def pool(z,mask,k):
    # Position bins depend on each sequence length, never the batch padding.
    n=mask.sum(1,keepdim=True); pos=torch.arange(z.size(1),device=z.device)[None]
    bins=(pos*k//n.clamp_min(1)).clamp(max=k-1)
    w=F.one_hot(bins,k).to(z.dtype)*mask[...,None]
    count=w.sum(1);return w.transpose(1,2)@z/count[...,None].clamp_min(1),count.ne(0)

def expand(x,k):return x.repeat_interleave(k//x.size(1),dim=1)

def masked_mse(a,b,m):return ((a-b).square().mean(-1)*m).sum()/m.sum().clamp_min(1)

def quantize(z,book,mask):
    d=z.square().sum(-1,keepdim=True)+book.square().sum(-1)-2*z@book.T
    ids=d.argmin(-1);q=F.embedding(ids,book)
    loss=masked_mse(q,z.detach(),mask)+.25*masked_mse(z,q.detach(),mask)
    return z+(q-z).detach(),ids,loss

class Model(r1.ConceptEncoder):
    def __init__(self):
        super().__init__(True);self.project_code=nn.Linear(80,DIM)
        self.books=nn.ParameterList([nn.Parameter(torch.randn(CODES,DIM)*.25) for _ in LEVELS])
        self.decode=nn.ModuleList([nn.Linear(DIM,80) for _ in LEVELS])
        self.delta=nn.Sequential(nn.Linear(4*DIM,96),nn.GELU(),nn.Linear(96,K))
        nn.init.zeros_(self.delta[-1].weight);nn.init.zeros_(self.delta[-1].bias)
    def forward_hierarchy(self,t,discrete,corrupt=0):
        z,m,legacy=contextual(self,*t[:3]);z=self.project_code(z);prev=None;out=[];only=[];codes=[];masks=[];recs=[];loss=z.new_zeros(())
        for i,k in enumerate(LEVELS):
            target,valid=pool(z,m,k);prior=torch.zeros_like(target) if prev is None else expand(prev,k)
            residual=target-prior
            if discrete:
                q,ids,l=quantize(residual,self.books[i],valid);loss=loss+l
                if i==0 and corrupt:
                    # Train offsets 1..31; held-out probe offset 37. No class labels.
                    offset=torch.randint(1,32,ids.shape,device=z.device) if corrupt==-1 else int(corrupt)
                    bad=(ids+offset)%CODES;q=q+(F.embedding(bad,self.books[i])-q).detach();ids=bad
            else:q=residual;ids=torch.full(valid.shape,-1,device=z.device,dtype=torch.long)
            prev=(prior+q)*valid[...,None];recs.append(self.decode[i](prev));codes.append(ids);masks.append(valid)
            only.append(self.delta(expand(prev,4).flatten(1)));out.append(legacy+only[-1])
        return dict(logits=out,code_logits=only,legacy=legacy,loss=loss,recs=recs,codes=codes,masks=masks)

@torch.no_grad()
def initialize_books(m,t):
    z,mask,_=contextual(m,*t[:3]);z=m.project_code(z);prev=None
    for i,k in enumerate(LEVELS):
        target,valid=pool(z,mask,k);prior=torch.zeros_like(target) if prev is None else expand(prev,k);r=target-prior;v=r[valid]
        if len(v)==0:raise ValueError('no valid residuals')
        idx=torch.arange(CODES,device=z.device)%len(v);m.books[i].copy_(v[idx]+torch.randn_like(v[idx])*.005)
        q,_,_=quantize(r,m.books[i],valid);prev=(prior+q)*valid[...,None]

def scenes(foundation,smoke=False):
    used={r['group'] for rows in foundation['relations'].values() for r in rows};out={s:[] for s in r1.SPLITS};rng=random.Random(SEED)
    templates={'train':('the {a} is present, whereas the {b} is merely nearby','the {b} is excluded; identify the {a}'),
               'dev':('although the {b} is nearby, identify the {a}','the {a} is included and the {b} excluded'),
               'exam':('only the {a} matters, despite the presence of the {b}','exclude the {b} from consideration; keep the {a}')}
    for i,j in itertools.combinations(range(K),2):
        pairs=[(a,b) for a,b in itertools.product(r1.ANCHORS[i],r1.ANCHORS[j]) if '|'.join(sorted((a,b))) not in used];rng.shuffle(pairs)
        n=1 if smoke else 4
        for s,pp in zip(r1.SPLITS,(pairs[:2*n],pairs[2*n:3*n],pairs[3*n:4*n])):
            for a,b in pp:
                for f in templates[s]:
                    for x,y in ((a,b),(b,a)):
                        out[s].append(dict(id=f'ncm:{s}:{len(out[s])}',gloss=f.format(a=x,b=y),word=x,label=r1.ANCHOR_MEMORY[x],group='|'.join(sorted((a,b)))))
    return out

def slice_t(t,idx):return tuple(x[idx] for x in t)

def read_material(a,d):
    # Reuse R6's verified source loader, but include R6 in the historical exclusion.
    oldh,olds=r6.HIST,r6.SEED;r6.HIST,r6.SEED=HIST,SEED
    try:return r6.load_material(a,d)
    finally:r6.HIST,r6.SEED=oldh,olds

@torch.no_grad()
def evaluate(m,v,t,x,d,discrete,corrupt=0):
    m.eval();v.eval();ps=[];prefix=[[] for _ in LEVELS];conf=[];prior=[];codes=[[] for _ in LEVELS];forced=[];initial_forced=[];only=[[] for _ in LEVELS];ablated=[]
    for i in range(0,len(t[-1]),64):
        a=slice_t(t,slice(i,i+64));q=m.forward_hierarchy(a,discrete,corrupt);p=q['logits'][-1].softmax(-1)
        for j,l in enumerate(q['logits']):prefix[j]+=l.argmax(-1).tolist();codes[j]+=q['codes'][j][q['masks'][j]].tolist()
        for j,l in enumerate(q['code_logits']):only[j]+=l.argmax(-1).tolist()
        prior+=p.argmax(-1).tolist();out=p if x is None else v(r5.fuse(x[i:i+64].to(d),p)).softmax(-1)
        old=q['legacy'].softmax(-1);ablated+=(old if x is None else v(r5.fuse(x[i:i+64].to(d),old))).argmax(-1).tolist()
        ps+=out.argmax(-1).tolist();conf+=out.max(-1).values.tolist()
        if x is not None:
            bad=p.roll(1,-1);initial_forced+=bad.argmax(-1).tolist();forced+=v(r5.fuse(x[i:i+64].to(d),bad)).argmax(-1).tolist()
    return dict(pred=ps,confidence=conf,prior=prior,prefix=prefix,codes=codes,code_only=only,ablated=ablated,forced=forced,forced_prior=initial_forced)

def metric(rows,q,threshold):
    y=[r['label'] for r in rows];p=q['pred'];sel=[i for i,c in enumerate(q['confidence']) if c>=threshold];classes=sorted(set(y));pc={str(c):r6.accuracy([a for a in y if a==c],[b for a,b in zip(y,p) if a==c]) for c in classes}
    return dict(n=len(y),correct=sum(a==b for a,b in zip(y,p)),accuracy=r6.accuracy(y,p),macro=sum(pc.values())/len(pc),per_class=pc,selective_n=len(sel),selective_accuracy=sum(y[i]==p[i] for i in sel)/max(1,len(sel)),coverage=len(sel)/len(y),prefix_accuracy=[r6.accuracy(y,z) for z in q['prefix']],code_usage=[len(set(z)-{-1}) for z in q['codes']],code_only_accuracy=[r6.accuracy(y,z) for z in q['code_only']],ablated_accuracy=r6.accuracy(y,q['ablated']),recovery=dict(recovered=sum(a!=c and b==c for a,b,c in zip(q['prior'],p,y)),lost=sum(a==c and b!=c for a,b,c in zip(q['prior'],p,y)),initial_correct=sum(a==c for a,c in zip(q['prior'],y)),forced_wrong=sum(a!=c for a,c in zip(q['forced_prior'],y)),forced_recovered=sum(a!=c and b==c for a,b,c in zip(q['forced_prior'],q['forced'],y))))

def recovery(clean,bad,rows):
    y=[r['label'] for r in rows];a=bad['prefix'][0];b=bad['prefix'][-1];c=clean['pred'];p=bad['pred'];return dict(coarse_wrong=sum(x!=z for x,z in zip(a,y)),fine_recovered=sum(x!=z and w==z for x,w,z in zip(a,b,y)),fine_lost=sum(x==z and w!=z for x,w,z in zip(a,b,y)),final_recovered=sum(x!=z and w==z for x,w,z in zip(a,p,y)),clean_correct=sum(x==z for x,z in zip(c,y)),clean_correct_lost=sum(x==z and w!=z for x,w,z in zip(c,p,y)),coarse_predictions_changed=sum(x!=w for x,w in zip(clean['prefix'][0],a)),injected_coarse_errors=sum(x==z and w!=z for x,w,z in zip(clean['prefix'][0],a,y)),injected_coarse_recovered=sum(x==z and w!=z and j==z for x,w,j,z in zip(clean['prefix'][0],a,b,y)),code_only_changed=sum(x!=w for x,w in zip(clean.get('code_only',clean['prefix'])[0],bad.get('code_only',bad['prefix'])[0])))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR7'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--wordnet',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=768);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--smoke-foundation',type=Path);a=p.parse_args(argv);a.small=False
    if not 8<=a.steps<=4096:p.error('steps must be 8..4096')
    if a.smoke_foundation and not a.smoke:p.error('--smoke-foundation requires --smoke')
    d=device_for(a.device);setup(SEED,d);reset_mem(d);start=time.perf_counter()
    if a.audit_only:
        m=Model().to(d);t=r1.tensorize([dict(gloss='a dog beside a chair',label=0)],d,{});q=m.forward_hierarchy(t,True,True);(q['loss']+q['logits'][-1].square().mean()).backward();assert all(x.grad is None or x.grad.isfinite().all() for x in m.parameters());print('AUDIT PASS');return
    a.run=a.run.resolve();a.run.mkdir(parents=True,exist_ok=False)
    base,direct,refver,lex,memory,public,data,history,foundation,models,paths,source=read_material(a,d)
    if not a.smoke:
        pp=r3.checked(a.checkpoints/'NEXUS-013DAR5','frozen.pt');paths.append(pp);st=load(pp);direct.load_state_dict(st['encoder']);refver.load_state_dict(st['verifier']);del st
    protected={str(p):file_hash(p) for p in paths};base.eval();direct.eval();refver.eval();base.requires_grad_(False)
    sets={s:list(data[s])+(history if s=='train' else []) for s in r1.SPLITS};sets['counterfactual']=r5.swapped(data['exam'],SEED+2)
    sc=scenes(foundation,a.smoke);ts={s:r1.tensorize(rr,d,memory) for s,rr in sets.items()};st={s:r1.tensorize(rr,d,{}) for s,rr in sc.items()};old={s:[r1.tensorize(foundation[l][s],d,{}) for l in r1.LEVELS[:3]] for s in r1.SPLITS};graphs={};stats={}
    bp={s:[[p for p,_ in r1.predict(base,t)] for t in old[s]] for s in old}
    def evidence(s,i):
        rec,x,fx,stat=r4.get_prefixes(sets[s],lex,models,d,a.smoke,direct,base,memory,SEED+10+i);graphs[s]=x[:,-1].contiguous();stats[s]=stat
        with (a.run/'graph_audit.jsonl').open('a',encoding='utf-8') as f:
            for row,record in zip(sets[s],rec):
                for h in record['heads']:
                    for mode,item in h['modes'].items():
                        g=item['graph'];f.write(json.dumps(dict(split=s,id=row['id'],mode=mode,edges=g['edges'],start=g['start'],goals=g['goals'],negative_goal=g['negative_goal'],prediction=item['pred'],expected=item['exact']),separators=(',',':'))+'\n')
        print('GRAPHS',s,stat,flush=True)
    for i,s in enumerate(('train','dev')):evidence(s,i)
    def retain(m,v,s,disc):
        lost=correct=total=legacy_lost=0
        for t,b in zip(old[s],bp[s]):
            q=evaluate(m,v,t,None,d,disc);y=t[-1].tolist();p=q['pred'];lost+=sum(x==z and w!=z for x,w,z in zip(b,p,y));correct+=sum(w==z for w,z in zip(p,y));total+=len(y)
            legacy=[p for p,_ in r1.predict(m,t)];legacy_lost+=sum(x==z and w!=z for x,w,z in zip(b,legacy,y))
        return dict(lost=lost,correct=correct,n=total,legacy_lost=legacy_lost)
    write_json(a.run/'curriculum.json',data);write_json(a.run/'scene_curriculum.json',sc);selection={};logs={};results={};predictions={}
    for arm in ARMS:
        disc=arm!='continuous';setup(SEED+50,d);m=Model().to(d);m.load_state_dict(base.state_dict(),strict=False);v=copy.deepcopy(refver);rng=random.Random(SEED+51)
        if disc:initialize_books(m,slice_t(ts['train'],slice(0,min(128,len(sets['train'])))))
        # Same allocated architecture; codebooks active only for discrete arms.
        pars=list(m.parameters())+list(v.parameters());opt=torch.optim.AdamW(pars,lr=.0002,foreach=False);best=None;hist=[]
        def validate(step):
            nonlocal best
            q=evaluate(m,v,ts['dev'],graphs['dev'],d,disc);t=r6.calibrate(sets['dev'],q);met=metric(sets['dev'],q,t);roles=evaluate(m,v,st['dev'],None,d,disc);ra=r6.accuracy(st['dev'][-1].tolist(),roles['pred']);rt=retain(m,v,'dev',disc);key=(rt['lost']==0 and rt['legacy_lost']==0,ra>=.9,met['accuracy'],ra,-rt['lost']);hist.append(dict(step=step,accuracy=met['accuracy'],roles=ra,retention=rt,code_usage=met['code_usage'],prefix=met['prefix_accuracy']))
            if best is None or key>best[0]:best=(key,step,r1.snapshot(m),r1.snapshot(v),t)
            print('DEV',arm,hist[-1],flush=True)
        validate(0)
        for step in range(1,a.steps+1):
            m.train();v.train();ix=torch.tensor(rng.sample(range(len(sets['train'])),min(32,len(sets['train']))),device=d);sx=torch.tensor(rng.sample(range(len(sc['train'])),min(32,len(sc['train']))),device=d);t=slice_t(ts['train'],ix);s=slice_t(st['train'],sx);ot=old['train'][step%3];oi=torch.tensor([rng.randrange(len(ot[-1])) for _ in range(48)],device=d);o=slice_t(ot,oi)
            q=m.forward_hierarchy(t,disc);r=m.forward_hierarchy(s,disc);u=m.forward_hierarchy(o,disc);y=t[-1];p0=q['logits'][-1].softmax(-1);fused=v(r5.fuse(graphs['train'][ix.cpu()].to(d),p0));loss=F.cross_entropy(fused,y)
            for v0,targets,weight in ((q,t,1.),(r,s,1.),(u,o,2.)):
                loss=loss+weight*(F.cross_entropy(v0['logits'][-1],targets[-1])+.15*sum(F.cross_entropy(l,targets[-1]) for l in v0['logits'][:-1])+.35*sum(F.cross_entropy(l,targets[-1]) for l in v0['code_logits'])/3)
                with torch.no_grad():teach,mask,legacy=contextual(base,*targets[:3])
                loss=loss+weight*.3*sum(masked_mse(rec,pool(teach,mask,k)[0],valid) for rec,k,valid in zip(v0['recs'],LEVELS,v0['masks']))/3+weight*.2*v0['loss']
                if v0 is u:loss=loss+2*F.cross_entropy(v0['legacy'],targets[-1])+.5*F.kl_div(v0['legacy'].log_softmax(-1),legacy.softmax(-1),reduction='batchmean')
            if arm=='rvq_corrupt':
                bad=m.forward_hierarchy(t,True,-1);br=m.forward_hierarchy(s,True,-1);loss=loss+.5*(F.cross_entropy(bad['logits'][-1],y)+F.cross_entropy(br['logits'][-1],s[-1])+.35*F.cross_entropy(bad['code_logits'][-1],y)+F.cross_entropy(v(r5.fuse(graphs['train'][ix.cpu()].to(d),bad['logits'][-1].softmax(-1))),y))
            opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(pars,1.,error_if_nonfinite=True);opt.step()
            if step%max(1,a.steps//8)==0 or step==a.steps:validate(step)
        selection[arm]=dict(step=best[1],key=list(best[0]),threshold=best[4]);logs[arm]=hist;save(a.run/(arm+'.pt'),dict(model=best[2],verifier=best[3],selection=selection[arm]));del m,v,opt,pars,best
    selected=max(selection,key=lambda k:selection[k]['key']);write_json(a.run/'selection.json',dict(selected=selected,arms=selection));write_json(a.run/'training.json',logs)
    for i,s in enumerate(('exam','counterfactual'),2):evidence(s,i)
    with torch.no_grad():
        for s in ('exam','counterfactual'):
            pp=torch.tensor(r3.probabilities(direct,[r['gloss'] for r in sets[s]],memory,d),device=d);pr=[]
            for i in range(0,len(pp),64):pr+=refver(r5.fuse(graphs[s][i:i+64].to(d),pp[i:i+64])).argmax(-1).tolist()
            results.setdefault('reference',{})[s]=dict(accuracy=r6.accuracy([r['label'] for r in sets[s]],pr),pred=pr)
    for arm in ARMS:
        disc=arm!='continuous';m=Model().to(d);v=r4.PrefixVerifier().to(d);ck=load(a.run/(arm+'.pt'));m.load_state_dict(ck['model']);v.load_state_dict(ck['verifier']);res={};pred={}
        for s in ('exam','counterfactual'):
            q=evaluate(m,v,ts[s],graphs[s],d,disc);res[s]=metric(sets[s],q,selection[arm]['threshold']);pred[s]=dict(q,ids=[r['id'] for r in sets[s]],labels=[r['label'] for r in sets[s]])
            if disc:
                bad=evaluate(m,v,ts[s],graphs[s],d,disc,37);res[s]['coarse_corruption']=recovery(q,bad,sets[s]);pred[s]['corrupted']=bad
        q=evaluate(m,v,st['exam'],None,d,disc);res['roles']=dict(accuracy=r6.accuracy(st['exam'][-1].tolist(),q['pred']),n=len(q['pred']),pairs_correct=sum(all(a==b for a,b in zip(q['pred'][i:i+2],st['exam'][-1][i:i+2].tolist())) for i in range(0,len(q['pred']),2)),pairs_n=len(q['pred'])//2);res['retention']=retain(m,v,'exam',disc);results[arm]=res;predictions[arm]=pred;del m,v,ck
    x=results[selected];n=x['exam'];cf=x['counterfactual'];rt=x['retention'];cog=sum(v.get('correct',0) for v in stats.values());total=sum(v.get('total',0) for v in stats.values());neg=sum(v.get('negative_correct',0) for v in stats.values());nt=sum(v.get('negative_total',0) for v in stats.values());checks=dict(real=not a.smoke,all_categories=len(n['per_class'])==K,normal=n['accuracy']>=.9,counterfactual=cf['accuracy']>=.9,macro=min(n['macro'],cf['macro'])>=.9,min_category=min(min(n['per_class'].values()),min(cf['per_class'].values()))>=.8,selective=n['selective_accuracy']>=.95 and n['coverage']>=.5,roles=x['roles']['accuracy']>=.9,retention=rt['lost']==rt['legacy_lost']==0 and rt['correct']==rt['n'],protected=all(file_hash(p)==h for p,h in protected.items()),cognitive_audit=total>0 and cog>=.99*total,negative_audit=nt>0 and neg==nt,recovery_loss=n['recovery']['lost']<=.05*max(1,n['recovery']['initial_correct']))
    # Pick best discrete arm by Dev ONLY; no test-set winner selection.
    quant=max(ARMS[1:],key=lambda k:selection[k]['key']);qr=results[quant];advantage=qr['exam']['accuracy']>=max(results['continuous']['exam']['accuracy'],results['reference']['exam']['accuracy'])+.03 and qr['counterfactual']['accuracy']>=results['continuous']['counterfactual']['accuracy'] and qr['retention']['lost']==qr['retention']['legacy_lost']==0 and min(qr['exam']['code_usage'])>=8 and qr['exam']['accuracy']>=qr['exam']['ablated_accuracy']+.01
    write_json(a.run/'predictions.json',predictions);names=['nexus013dar7.py','nexus013dar6.py','nexus013dar5.py','nexus013dar4.py','nexus013dar3.py','nexus013dar2.py','nexus013dar1.py','nexus013da.py','nexus009.py','tests/test_nexus013dar7.py','NEXUS-013DAR7.md'];write_json(a.run/'manifest.json',dict(seed=SEED,source=source,protected=protected,steps=a.steps,counts={s:len(rr) for s,rr in data.items()},history_train=len(history),scene_counts={s:len(rr) for s,rr in sc.items()},source_hashes={p:file_hash(ROOT/p) for p in names}));summary=dict(pass_all=all(checks.values()),advantage=advantage,checks=checks,selected=selected,selected_discrete=quant,results=results,graph_stats=stats,source=source,seconds=time.perf_counter()-start,device=str(d),peak_reserved_mib=torch.cuda.max_memory_reserved(d)/1048576 if d.type=='cuda' else None,parameters=sum(p.numel() for p in Model().parameters())+sum(p.numel() for p in r4.PrefixVerifier().parameters()));summary['output_hashes']={p.name:file_hash(p) for p in a.run.iterdir() if p.is_file()};write_json(a.run/'summary.json',summary)
    archive=a.run.parent/(a.run.name+'_report_'+time.strftime('%Y%m%d_%H%M%S')+'_'+str(time.time_ns()%1000000000)+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in a.run.iterdir():
            if p.is_file():z.write(p,p.name)
        for name in names:z.write(ROOT/name,'source/'+name)
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'SELECTED',selected,'REPORT',archive,flush=True)
if __name__=='__main__':main()
