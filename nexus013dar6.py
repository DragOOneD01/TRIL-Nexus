"""013D-A-R6: matched supervised / contrastive / JEPA / Cognitive JEPA study.
Graph teacher views are used only during training and retrieval diagnostics;
classification inference uses the gloss and the existing R4 public graph pipeline.
SIGReg-inspired empirical characteristic function loss, not official LeJEPA.
"""
import argparse, collections, copy, json, math, random, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus013dar5 as r5
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem, mem
r4,r3,r2,r1,wn,r9,K=r5.r4,r5.r3,r5.r2,r5.r1,r5.wn,r5.r9,r5.K
ROOT=Path(__file__).resolve().parent
SEED=131661; Z=64; ARMS=('baseline','contrastive','jepa','cognitive_jepa')
HIST=('NEXUS-013DA','NEXUS-013DAR1','NEXUS-013DAR2','NEXUS-013DAR3','NEXUS-013DAR4','NEXUS-013DAR5')

class Encoder(r1.ConceptEncoder):
    def __init__(self):
        super().__init__(True)
        self.latent=nn.Sequential(nn.Linear(160,128),nn.GELU(),nn.Linear(128,Z))
        self.classify=nn.Linear(Z,K)
    def features(self,x,c,e):
        n=int(x.ne(0).sum(1).max()); x=x[:,:n];c=c[:,:n];e=e[:,:n];mask=x.ne(0)
        cm=c.ne(0);ch=self.char(c).sum(2)/cm.sum(2,keepdim=True).clamp_min(1)
        ev=F.one_hot(e,K+1)[...,1:].to(ch.dtype)
        z=self.project(torch.cat((self.word(x),ch,ev),-1))*mask[...,None]
        z=(z+self.position(torch.arange(n,device=x.device))[None])*mask[...,None]
        z=(z+F.gelu(self.local(z.transpose(1,2)).transpose(1,2)))*mask[...,None]
        z=self.context(z,src_key_padding_mask=~mask)
        scores=self.attn(z).squeeze(-1).masked_fill(~mask,-1e4).softmax(1)
        return torch.cat(((z*scores[...,None]).sum(1),z.masked_fill(~mask[...,None],-1e4).amax(1)),-1)
    def views(self,ts):
        h=self.features(*ts[:3]);z=self.latent(h);return z,self.classify(z),self.head(h)

class GraphView(nn.Module):
    """Role-aware encoding of teacher triples, with distinct subject/object slots.
    No class ID input. This is a new projection, not the existing HLR itself."""
    def __init__(self):
        super().__init__();self.words=nn.Embedding(r1.WBINS+1,32,padding_idx=0);self.rel=nn.Embedding(4,16,padding_idx=0)
        self.edge=nn.Sequential(nn.Linear(80,96),nn.GELU(),nn.Linear(96,Z));self.out=nn.Linear(Z,Z)
    def forward(self,t):
        def pool(x):return self.words(x).sum(-2)/x.ne(0).sum(-1,keepdim=True).clamp_min(1)
        m=t[:,:,0].ne(0);v=self.edge(torch.cat((pool(t[:,:,1:9]),self.rel(t[:,:,0]),pool(t[:,:,9:17])),-1))
        return self.out((v*m[...,None]).sum(1)/m.sum(1,keepdim=True).clamp_min(1))

def graph_tensor(rows,d):
    def ids(w):
        z=[r1.h('w:'+s,r1.WBINS) for s in r1.tokenize(w)[:8]];return z+[0]*(8-len(z))
    a=[]
    for r in rows:
        q=[[int(rel)]+ids(s)+ids(o) for s,rel,o in r['triples'][:4]];a.append(q+[[0]*17]*(4-len(q)))
    return torch.tensor(a,dtype=torch.long,device=d)

def sigreg(z):
    # Normalized random slices, numerical characteristic-function discrepancy.
    # Small-batch adaptation: 32 slices / 17 grid points; no stop-gradient.
    u=F.normalize(torch.randn(z.shape[1],32,device=z.device),dim=0)
    t=torch.linspace(-5,5,17,device=z.device);v=(z@u)[...,None]*t
    target=(-t.square()/2).exp();w=(-t.square()/2).exp()
    return (((v.cos().mean(0)-target).square()+v.sin().mean(0).square())*w).mean()

def contrast(z,w):
    s=F.normalize(z)@F.normalize(w).T/.15;y=torch.arange(len(z),device=z.device)
    return (F.cross_entropy(s,y)+F.cross_entropy(s.T,y))/2

def align(z,w):return (z-w).square().mean()+2*(sigreg(z)+sigreg(w))

def scene_rows(foundation):
    """Disjoint unordered anchor pairs. Two orientations, distinct text views.
    Same semantic scene has paraphrases; reversed role is a hard negative."""
    out={s:[] for s in r1.SPLITS}
    forms={
      'train': [('the focus is the {a} beside the {b}','beside the {b}, focus on the {a}'),
                ('the main item is the {a} next to the {b}','next to the {b}, the main item is the {a}'),
                ('the object of interest is the {a} close to the {b}','close to the {b}, the object of interest is the {a}')],
      'dev': [('the focus is the {a} close to the {b}','close to the {b}, focus on the {a}')],
      'exam': [('beside the {b}, the object of interest is the {a}','the {a} is the object of interest next to the {b}')]}
    neg={'train': [('the object is the {a}, not the {b}','not the {b}, the object is the {a}'),
                   ('the focus is not the {b}, it is the {a}','the {a} is the focus rather than the {b}')],
         'dev': [('the object is not the {b}, it is the {a}','the {a} is the object rather than the {b}')],
         'exam': [('rather than the {b}, the object of interest is the {a}','the object of interest is the {a}, not the {b}')]}
    for s in out:
        groups=sorted({r['group'] for r in foundation['relations'][s]})
        for i,g in enumerate(groups):
            x,y=g.split('|')
            for family,fs in [('focus',forms[s]),('negation',neg[s])]:
                for a,b in ((x,y),(y,x)):
                    t,u=(f.format(a=a,b=b) for f in fs[i%len(fs)])
                    triples=[[a,2,b],[a,3,'focus']] if family=='focus' else [[a,3,'focus'],[b,3,'negated']]
                    out[s].append(dict(id='scene:'+s+':'+family+':'+a+':'+b,word=a,gloss=t,view=u,label=r1.ANCHOR_MEMORY[a],triples=triples,group=g,family=family))
    return out

def natural_views(rows,public,blocked=()):
    out=[]
    for r in rows:
        v=public[r['id']];names=v['words'];pairs=[]
        for p in v['parents']:
            if p not in blocked:pairs.append([r['word'],1,public[p]['words'][0]])
            if len(pairs)==3:break
        # The second observation is the name/synonym list, not a fabricated paraphrase.
        text=' ; '.join(names[:4]);tokens=r1.tokenize(text)
        if len(tokens)>r1.TOKENS:text=r['word']
        if not r1.tokenize(text) or len(r1.tokenize(text))>r1.TOKENS:text='unnamed concept'
        out.append(dict(r,view=text,triples=pairs))
    return out

def pack(rows,d,memory):
    return (r1.tensorize(rows,d,memory),r1.tensorize([dict(r,gloss=r['view']) for r in rows],d,memory),graph_tensor(rows,d))
def slice_pack(p,idx):return (tuple(t[idx] for t in p[0]),tuple(t[idx] for t in p[1]),p[2][idx])

def load_material(a,d):
    base=r1.ConceptEncoder(True).to(d);direct=r1.ConceptEncoder(True).to(d);ver=r4.PrefixVerifier().to(d);paths=[];models={}
    if a.smoke:
        public,data,teachers=r2.fixture();foundation=r1.foundation(smoke=True);history=[];lex=r2.Lexicon(public,teachers,set());source={'kind':'synthetic'};oldlex=lex
        if a.smoke_foundation:
            paths.append(a.smoke_foundation);base.load_state_dict(load(a.smoke_foundation)['state']);source['foundation']='educated checkpoint, synthetic domain'
    else:
        dirs=[a.checkpoints/n for n in HIST];ps=[r3.checked(q,'curriculum.json') for q in dirs];paths+=ps
        raw=[r2.read_json(p) for p in ps];oldsets=[raw[0],raw[1]['wordnet'],*raw[2:]];foundation={l:raw[1][l] for l in r1.LEVELS[:3]};ban,teachers=r2.history(raw[0],raw[1])
        for dd in oldsets[2:]:
            wn.validate(dd)
            for f in ban:ban[f].update(r[f] for rr in dd.values() for r in rr)
        rec=r3.checked(dirs[2],'manifest.json');anchor=r3.checked(dirs[2],'anchor_labels.json');paths.extend([rec,anchor]);anchors=r2.read_json(anchor);ban['id'].update(anchors['synsets'])
        wp=a.wordnet or dirs[0]/'wordnet_source.archive';paths.append(wp)
        if wp.stat().st_size>wn.LIMIT:raise ValueError('oversized archive')
        text,lic=wn.archive_data(wp.read_bytes());sha=wn.sha(text.encode('ascii'))
        for q in dirs:
            p=q/'manifest.json';paths.append(p)
            if r2.read_json(p)['source']['data_sha256']!=sha:raise ValueError('WordNet source mismatch')
        public=r2.parse_taxonomy(text);data,eligible=r5.fresh(wn.parse_nouns(text),ban,SEED);source=dict(kind='WordNet 3.0',data_sha256=sha,eligible=eligible);(a.run/'WORDNET-LICENSE.txt').write_bytes(lic)
        excluded={r['id'] for dd in oldsets for s in ('dev','exam') for r in dd[s]}|{r['id'] for rr in data.values() for r in rr}
        known=teachers+oldsets[2]['train']+r2.read_json(rec)['teacher_roots'];oldlex=r2.Lexicon(public,known,excluded)
        if oldlex.labels!=anchors['synsets'] or oldlex.words!=anchors['words']:raise ValueError('old lexical memory mismatch')
        lex=r2.Lexicon(public,known+oldsets[3]['train'],excluded)
        bp=r3.checked(dirs[1],'progressive_hier/composition.pt');dp=r3.checked(dirs[2],'direct_candidate.pt');vp=r3.checked(dirs[4],'investigation_verifier.pt');paths.extend([bp,dp,vp]);base.load_state_dict(load(bp)['state']);direct.load_state_dict(load(dp)['state']);ver.load_state_dict(load(vp)['model'])
        rng=random.Random(SEED);history=[]
        for c in range(K):
            rr=[r for dd in oldsets for r in dd['train'] if r['label']==c];rng.shuffle(rr);history+=rr[:80]
        models,_,_=r9.load_models(a,d);paths.extend(a.checkpoints/v for v in r9.CHECKPOINTS.values())
    return base.eval(),direct.eval(),ver.eval(),lex,oldlex.words,public,data,history,foundation,models,paths,source

@torch.no_grad()
def evaluate(model,g,ver,p,x=None):
    model.eval();g.eval();ver.eval();zs=[];vs=[];gs=[];pred=[];prior=[];conf=[];forced=[];forced_prior=[]
    for i in range(0,len(p[2]),64):
        t,u,h=slice_pack(p,slice(i,i+64));z,l,_=model.views(t);v,_,_=model.views(u);w=g(h);q=l.softmax(-1)
        pp=q if x is None else ver(r5.fuse(x[i:i+64].to(q.device),q)).softmax(-1)
        zs.append(z.cpu());vs.append(v.cpu());gs.append(w.cpu());pred+=pp.argmax(-1).tolist();conf+=pp.max(-1).values.tolist();prior+=q.argmax(-1).tolist()
        if x is not None:
            # Permute the prior by a nonzero offset, independently of labels.
            bad=q.roll(1,dims=-1);forced_prior+=bad.argmax(-1).tolist();forced+=ver(r5.fuse(x[i:i+64].to(q.device),bad)).argmax(-1).tolist()
    return dict(pred=pred,prior=prior,confidence=conf,forced=forced,forced_prior=forced_prior,z=torch.cat(zs),v=torch.cat(vs),g=torch.cat(gs),graph_valid=p[2][:,:,0].ne(0).any(1).cpu())

def accuracy(y,p):return sum(a==b for a,b in zip(y,p))/len(y)
def macro(y,p):return sum(accuracy([a for a in y if a==c],[b for a,b in zip(y,p) if a==c]) for c in set(y))/len(set(y))
def retrieval(a,b):
    s=F.normalize(a)@F.normalize(b).T;return float((s.argmax(-1)==torch.arange(len(a))).float().mean())
def role_score(q):
    z,v=F.normalize(q['z']),F.normalize(q['v']);idx=torch.arange(len(z))^1
    return float(((z*v).sum(-1)>(z*v[idx]).sum(-1)).float().mean())
def geometry(z):
    a=z-z.mean(0);s=torch.linalg.svdvals(a);p=s.square();return dict(std=float(a.square().mean().sqrt()),effective_rank=float(p.sum().square()/p.square().sum().clamp_min(1e-12)))

def report_metric(rows,q,threshold):
    y=[r['label'] for r in rows];p=q['pred'];sel=[i for i,c in enumerate(q['confidence']) if c>=threshold];classes=sorted(set(y));return dict(n=len(y),correct=sum(a==b for a,b in zip(y,p)),accuracy=accuracy(y,p),macro=macro(y,p),per_class={str(c):accuracy([a for a in y if a==c],[b for a,b in zip(y,p) if a==c]) for c in classes},selective_correct=sum(y[i]==p[i] for i in sel),selective_n=len(sel),selective_accuracy=sum(y[i]==p[i] for i in sel)/max(1,len(sel)),coverage=len(sel)/len(y),retrieval_text=retrieval(q['z'],q['v']),retrieval_graph=retrieval(q['z'][q['graph_valid']],q['g'][q['graph_valid']]) if q['graph_valid'].any() else 0.,graph_view_n=int(q['graph_valid'].sum()),geometry=geometry(q['z']))

def calibrate(rows,q):
    y=[r['label'] for r in rows];best=(0,1.1)
    for t in sorted(set(q['confidence'])):
        ids=[i for i,c in enumerate(q['confidence']) if c>=t]
        if sum(y[i]==q['pred'][i] for i in ids)>=.95*len(ids) and len(ids)>best[0]:best=(len(ids),t)
    return best[1]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR6'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--wordnet',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=768);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--smoke-foundation',type=Path);a=p.parse_args(argv);a.small=False
    if a.smoke_foundation and not a.smoke:p.error('--smoke-foundation requires --smoke')
    if not 8<=a.steps<=4096:p.error('steps must be 8..4096')
    d=device_for(a.device);setup(SEED,d);reset_mem(d);start=time.perf_counter()
    if a.audit_only:
        z=torch.randn(32,Z,device=d,requires_grad=True);sigreg(z).backward();assert z.grad.isfinite().all();print('AUDIT PASS');return
    a.run=a.run.resolve();a.run.mkdir(parents=True,exist_ok=False)
    base,direct,refver,lex,memory,public,data,history,foundation,models,paths,source=load_material(a,d);protected={str(p):file_hash(p) for p in paths}
    # Shared retrieval and graph evidence; target teacher triples never enter the classifier.
    blocked={r['id'] for s in ('dev','exam') for r in data[s]}
    if not a.smoke:
        for name in HIST:
            raw=r2.read_json(a.checkpoints/name/'curriculum.json');raw=raw['wordnet'] if name=='NEXUS-013DAR1' else raw
            blocked.update(r['id'] for split in ('dev','exam') for r in raw[split])
    sets={s:natural_views(data[s]+(history if s=='train' else []),public,blocked if s=='train' else ()) for s in r1.SPLITS};sets['counterfactual']=natural_views(r5.swapped(data['exam'],SEED+2),public)
    # Counterfactual graph views must follow the substituted definition, not the original word.
    bygloss={r['gloss']:r for r in sets['exam']};sets['counterfactual']=[dict(r,view=bygloss[r['gloss']]['view'],triples=bygloss[r['gloss']]['triples']) for r in sets['counterfactual']]
    scenes=scene_rows(foundation);packets={s:pack(rows,d,memory) for s,rows in sets.items()};sp={s:pack(rows,d,{}) for s,rows in scenes.items()};stats={};graphs={}
    audit=a.run/'graph_audit.jsonl'
    def build_evidence(s,i):
        rows=sets[s]
        rec,x,fx,st=r4.get_prefixes(rows,lex,models,d,a.smoke,direct,base,memory,SEED+10+i);graphs[s]=x[:,-1].contiguous();stats[s]=st
        with audit.open('a',encoding='utf-8') as f:
            for row,record in zip(rows,rec):
                for head in record['heads']:
                    for mode,item in head['modes'].items():
                        g0=item['graph'];f.write(json.dumps(dict(split=s,id=row['id'],mode=mode,edges=g0['edges'],start=g0['start'],goals=g0['goals'],negative_goal=g0['negative_goal'],prediction=item['pred'],expected=item['exact']),separators=(',',':'))+'\n')
        del rec,x,fx;print('GRAPHS',s,st,flush=True)
    for i,s in enumerate(('train','dev')):build_evidence(s,i)
    old={s:[r1.tensorize(foundation[l][s],d,{}) for l in r1.LEVELS[:3]] for s in r1.SPLITS};basepred={s:[[p for p,_ in r1.predict(base,t)] for t in old[s]] for s in old}
    @torch.no_grad()
    def retention(m,s):
        lost=correct=total=0
        for t,bb in zip(old[s],basepred[s]):
            pp=[p for p,_ in r1.predict(m,t)];yy=t[-1].tolist();lost+=sum(b==y and p!=y for b,p,y in zip(bb,pp,yy));correct+=sum(p==y for p,y in zip(pp,yy));total+=len(yy)
        return dict(lost=lost,correct=correct,n=total)
    write_json(a.run/'curriculum.json',data);write_json(a.run/'scene_curriculum.json',scenes);write_json(a.run/'paired_views.json',sets)
    selection={};logs={};results={};predictions={}
    for arm in ARMS:
        setup(SEED+50,d);m=Encoder().to(d);m.load_state_dict(base.state_dict(),strict=False);g=GraphView().to(d);v=copy.deepcopy(refver);pars=list(m.parameters())+list(g.parameters())+list(v.parameters());opt=torch.optim.AdamW(pars,lr=.0003,foreach=False);rng=random.Random(SEED+51);best=None;hist=[]
        def validation(step):
            nonlocal best
            q=evaluate(m,g,v,packets['dev'],graphs['dev']);qr=evaluate(m,g,v,sp['dev']);rt=retention(m,'dev');metric=report_metric(sets['dev'],q,calibrate(sets['dev'],q));role=role_score(qr);role_acc=accuracy([r['label'] for r in scenes['dev']],qr['pred']);key=(rt['lost']==0,role>=.9 and role_acc>=.9,metric['accuracy'],role,metric['macro'],-rt['lost']);hist.append(dict(step=step,accuracy=metric['accuracy'],role=role,role_accuracy=role_acc,retention=rt,rank=metric['geometry']['effective_rank']))
            if best is None or key>best[0]:best=(key,step,r1.snapshot(m),r1.snapshot(g),r1.snapshot(v))
            print('DEV',arm,hist[-1],flush=True)
        validation(0)
        for step in range(1,a.steps+1):
            m.train();g.train();v.train();ix=torch.tensor(rng.sample(range(len(sets['train'])),min(32,len(sets['train']))),device=d);sx=torch.tensor(rng.sample(range(len(scenes['train'])),min(32,len(scenes['train']))),device=d)
            t,u,h=slice_pack(packets['train'],ix);s,w,j=slice_pack(sp['train'],sx);z,l,_=m.views(t);zz,ll,_=m.views(s);y=t[-1];sy=s[-1]
            # Same supervised objectives and graph features for all arms.
            fused=v(r5.fuse(graphs['train'][ix.cpu()].to(d),l.softmax(-1)));loss=F.cross_entropy(l,y)+F.cross_entropy(fused,y)+F.cross_entropy(ll,sy)
            if arm!='baseline':
                b,_,_=m.views(u);c,_,_=m.views(w);loss=loss+.5*((contrast(z,b)+contrast(zz,c)) if arm=='contrastive' else (align(z,b)+align(zz,c)))
                if arm=='cognitive_jepa':
                    valid=h[:,:,0].ne(0).any(1);loss=loss+.5*align(zz,g(j))
                    if int(valid.sum())>=2:loss=loss+.5*align(z[valid],g(h[valid]))
            ot=old['train'][step%3];ii=torch.tensor([rng.randrange(len(ot[-1])) for _ in range(32)],device=d);ot=tuple(t[ii] for t in ot);_,_,legacy=m.views(ot)
            with torch.no_grad():teacher=base(*ot[:3]).softmax(-1)
            loss=loss+2*F.cross_entropy(legacy,ot[-1])+.5*F.kl_div(legacy.log_softmax(-1),teacher,reduction='batchmean')
            opt.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(pars,1.,error_if_nonfinite=True);opt.step()
            if step%max(1,a.steps//8)==0 or step==a.steps:validation(step)
        m.load_state_dict(best[2]);g.load_state_dict(best[3]);v.load_state_dict(best[4]);q=evaluate(m,g,v,packets['dev'],graphs['dev']);threshold=calibrate(sets['dev'],q);selection[arm]=dict(step=best[1],key=list(best[0]),threshold=threshold);logs[arm]=hist
        save(a.run/(arm+'.pt'),dict(model=best[2],graph=best[3],verifier=best[4],selection=selection[arm]));del m,g,v
    selected=max(selection,key=lambda k:selection[k]['key']);write_json(a.run/'selection.json',dict(selected=selected,arms=selection));write_json(a.run/'training.json',logs)
    for i,s in enumerate(('exam','counterfactual'),2):build_evidence(s,i)
    # Frozen R4 reference with same graph budget (no adaptive halting).
    with torch.no_grad():
        for s in ('dev','exam','counterfactual'):
            ps=r3.probabilities(direct,[r['gloss'] for r in sets[s]],memory,d);pr=torch.tensor(ps,device=d);out=[]
            for i in range(0,len(pr),64):out+=refver(r5.fuse(graphs[s][i:i+64].to(d),pr[i:i+64])).argmax(-1).tolist()
            results.setdefault('r4_reference',{})[s]=dict(accuracy=accuracy([r['label'] for r in sets[s]],out),n=len(out),pred=out)
    if not a.smoke:
        p5=r3.checked(a.checkpoints/HIST[-1],'frozen.pt');protected[str(p5)]=file_hash(p5);st5=load(p5);e5=r1.ConceptEncoder(True).to(d);v5=r4.PrefixVerifier().to(d);e5.load_state_dict(st5['encoder']);v5.load_state_dict(st5['verifier']);e5.eval();v5.eval()
        with torch.no_grad():
            for s in ('dev','exam','counterfactual'):
                ps=r3.probabilities(e5,[r['gloss'] for r in sets[s]],memory,d);pr=torch.tensor(ps,device=d);out=[]
                for i in range(0,len(pr),64):out+=v5(r5.fuse(graphs[s][i:i+64].to(d),pr[i:i+64])).argmax(-1).tolist()
                results.setdefault('r5_frozen_reference',{})[s]=dict(accuracy=accuracy([r['label'] for r in sets[s]],out),n=len(out),pred=out)
        del e5,v5,st5
    for arm in ARMS:
        m=Encoder().to(d);g=GraphView().to(d);v=r4.PrefixVerifier().to(d);st=load(a.run/(arm+'.pt'));m.load_state_dict(st['model']);g.load_state_dict(st['graph']);v.load_state_dict(st['verifier']);threshold=selection[arm]['threshold'];res={};pred={}
        for s in ('exam','counterfactual'):
            q=evaluate(m,g,v,packets[s],graphs[s]);res[s]=report_metric(sets[s],q,threshold);pred[s]={k:q[k] for k in ('pred','prior','confidence','forced','forced_prior')};pred[s]['ids']=[r['id'] for r in sets[s]];pred[s]['labels']=[r['label'] for r in sets[s]]
            y=pred[s]['labels'];res[s]['recovery']=dict(recovered=sum(a!=c and b==c for a,b,c in zip(q['prior'],q['pred'],y)),lost=sum(a==c and b!=c for a,b,c in zip(q['prior'],q['pred'],y)),initial_correct=sum(a==c for a,c in zip(q['prior'],y)),forced_wrong=sum(a!=c for a,c in zip(q['forced_prior'],y)),forced_recovered=sum(a!=c and b==c for a,b,c in zip(q['forced_prior'],q['forced'],y)))
        q=evaluate(m,g,v,sp['exam']);res['roles']=dict(discrimination=role_score(q),accuracy=accuracy([r['label'] for r in scenes['exam']],q['pred']),n=len(q['pred']));
        pred['roles']=dict(ids=[r['id'] for r in scenes['exam']],labels=[r['label'] for r in scenes['exam']],pred=q['pred'],positive_similarity=(F.normalize(q['z'])*F.normalize(q['v'])).sum(-1).tolist(),negative_similarity=(F.normalize(q['z'])*F.normalize(q['v'])[torch.arange(len(q['z']))^1]).sum(-1).tolist());res['retention']=retention(m,'exam');results[arm]=res;predictions[arm]=pred;del m,g,v
    s=results[selected];c=results['cognitive_jepa'];n=s['exam'];cf=s['counterfactual'];checks=dict(real=not a.smoke,all_categories=len(n['per_class'])==K,normal=n['accuracy']>=.9,counterfactual=cf['accuracy']>=.9,macro=min(n['macro'],cf['macro'])>=.9,min_category=min(min(n['per_class'].values()),min(cf['per_class'].values()))>=.8,selective=n['selective_accuracy']>=.95 and n['coverage']>=.5,roles=s['roles']['discrimination']>=.9 and s['roles']['accuracy']>=.9,retention=s['retention']['lost']==0 and s['retention']['correct']==s['retention']['n'],no_collapse=n['geometry']['effective_rank']>=8,protected=all(file_hash(p)==h for p,h in protected.items()),cognitive_audit=sum(v.get('correct',0) for v in stats.values())>=.99*max(1,sum(v.get('total',0) for v in stats.values())),negative_audit=sum(v.get('negative_correct',0) for v in stats.values())==sum(v.get('negative_total',0) for v in stats.values()),recovery_loss=n['recovery']['lost']<=.05*max(1,n['recovery']['initial_correct']))
    advantage=c['exam']['accuracy']>=max(results[k]['exam']['accuracy'] for k in ARMS if k!='cognitive_jepa')+.03 and c['counterfactual']['accuracy']>=results['baseline']['counterfactual']['accuracy'] and c['retention']['lost']==0 and (a.smoke or c['exam']['accuracy']>=max(results[k]['exam']['accuracy'] for k in ('r4_reference','r5_frozen_reference'))+.03)
    write_json(a.run/'predictions.json',predictions);write_json(a.run/'manifest.json',dict(seed=SEED,source=source,protected=protected,steps=a.steps,counts={s:len(rows) for s,rows in data.items()},history_train=len(history),scene_counts={s:len(rows) for s,rows in scenes.items()},source_hashes={p:file_hash(ROOT/p) for p in ('nexus013dar6.py','nexus013dar5.py','nexus013dar4.py','nexus013dar3.py','nexus013dar2.py','nexus013dar1.py','nexus013da.py','nexus009.py','tests/test_nexus013dar6.py','NEXUS-013DAR6.md')}));summary=dict(pass_all=all(checks.values()),advantage=advantage,checks=checks,selected=selected,results=results,graph_stats=stats,source=source,protected=protected,seconds=time.perf_counter()-start,device=str(d),peak_reserved_mib=torch.cuda.max_memory_reserved(d)/1048576 if d.type=='cuda' else None,parameters=sum(p.numel() for p in Encoder().parameters())+sum(p.numel() for p in GraphView().parameters())+sum(p.numel() for p in r4.PrefixVerifier().parameters()))
    summary['output_hashes']={p.name:file_hash(p) for p in a.run.iterdir() if p.is_file()};write_json(a.run/'summary.json',summary)
    archive=a.run.parent/(a.run.name+'_report_'+time.strftime('%Y%m%d_%H%M%S')+'_'+str(time.time_ns()%1000000000)+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in a.run.iterdir():
            if p.is_file():z.write(p,p.name)
        for name in r2.read_json(a.run/'manifest.json')['source_hashes']:z.write(ROOT/name,'source/'+name)
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'SELECTED',selected,'REPORT',archive,flush=True)
if __name__=='__main__':main()
