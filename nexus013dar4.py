"""013D-A-R4: adaptive semantic investigation with bounded evidence acquisition.
Frozen R3 control, expanded historical TRAIN-only lexical memory, staged graph
queries, learned prefix verifier, Dev-only stopping calibration. No exam labels
or target synset IDs are passed to inference. No automatic promotion.
"""
import argparse, collections, math, random, re, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus013dar3 as r3
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem
r2,r1,wn,r9,K=r3.r2,r3.r1,r3.wn,r3.r9,r3.K
ROOT=Path(__file__).resolve().parent
SEED=131441
BUDGETS=(5,10,16)
FEATURES=48


def fresh_curriculum(rows,ban,seed=SEED):
    # Prefer globally monosemous headwords, but allow sense-specific glosses with
    # polysemous lemmas. Each selected headword occurs only once across all splits.
    freq=collections.Counter(w for r in rows for w in r['words']);unique=collections.Counter(wn.mask_gloss(r['gloss'],r['words']) for r in rows)
    groups={c:[] for c in wn.CODES}; candidates={c:[] for c in wn.CODES}
    for r in rows:
        if r['code'] not in groups or r['id'] in ban['id'] or set(r['words'])&ban['word']:continue
        ws=[w for w in r['words'] if w not in r1.ANCHOR_MEMORY and re.fullmatch(r'[a-z][a-z -]*',w) and len(w.encode())<=wn.WORDMAX]
        g=wn.mask_gloss(r['gloss'],r['words'])
        if not ws or g in ban['gloss'] or unique[g]!=1 or not 12<=len(g.encode())<=wn.GLOSSMAX or len(re.findall(r'[a-z]+',g))<3:continue
        if len(r1.tokenize(g))>r1.TOKENS:continue
        candidates[r['code']].append((r,ws,g))
    used=set()
    # Rare categories get first choice of shared lemmas. No test label enters inference.
    for c in sorted(candidates,key=lambda c:(len(candidates[c]),c)):
        for r,ws,g in sorted(candidates[c],key=lambda q:q[0]['id']):
            avail=[w for w in ws if w not in used]
            if not avail:continue
            w=min(avail,key=lambda w:(freq[w],len(w),w));used.add(w)
            groups[c].append(dict(id=r['id'],word=w,gloss=g,label=wn.CODES.index(c)))
    # Prior examinations nearly exhausted some noun categories (quantity).
    # Reserve fresh Dev/Exam before training. Cap each at 40, never recycle
    # historical evaluation rows. Macro accuracy prevents majority masking.
    rng=random.Random(seed);data={s:[] for s in r1.SPLITS}
    for c,rr in groups.items():
        n=min(40,len(rr)//3)
        if n<8:raise ValueError(f'insufficient fresh {c} concepts: {len(rr)}; need >=24')
        rr.sort(key=lambda r:r['id']);rng.shuffle(rr);data['dev'].extend(rr[:n]);data['exam'].extend(rr[n:2*n]);data['train'].extend(rr[2*n:2*n+160])
    for rr in data.values():rng.shuffle(rr)
    wn.validate(data)
    for f in ban:
        if ban[f]&{r[f] for rr in data.values() for r in rr}:raise ValueError('historical leakage '+f)
    return data,{wn.CLASSES[c]:len(rr) for c,rr in groups.items()}


def new_heads(lex,text,limit=BUDGETS[-1]):
    # Preserve R3's first five, then broaden search over the remaining positions
    # and senses. No target synset ID; only words actually present in the gloss.
    hs=r3.hypotheses(lex,text,limit)
    seen={(h['node'],h['pos']) for h in hs}
    tokens=r1.tokenize(text);context=set(tokens)-r2.STOP;extra=[]
    for i,w in enumerate(tokens):
        if w in r2.STOP or not w.isalpha():continue
        prefix=tokens[:i];neg=max((j for j,t in enumerate(prefix) if t in ('not','rather')),default=-1);contrast=max((j for j,t in enumerate(prefix) if t=='but'),default=-1)
        for n in range(min(4,len(tokens)-i),0,-1):
            ws=tokens[i:i+n]
            if not all(t.isalpha() for t in ws):continue
            for form in r2.stem_forms(ws[-1]):
                phrase=' '.join(ws[:-1]+[form]);ids=lex.index.get(phrase,())
                if phrase not in lex.words and not ids:continue
                rank=sorted(ids,key=lambda x:(-len((set(r1.tokenize(lex.records[x]['gloss']))-r2.STOP)&(context-set(ws))),x))
                for j,node in enumerate((['w:'+phrase] if phrase in lex.words else [])+['s:'+sid for sid in rank[:5]]):
                    if (node,i) in seen:continue
                    overlap=0 if node.startswith('w:') else len((set(r1.tokenize(lex.records[node[2:]]['gloss']))-r2.STOP)&(context-set(ws)))
                    extra.append(dict(node=node,phrase=phrase,pos=i,span=n,overlap=overlap,after_boundary=any(t in r3.BOUNDARY for t in prefix),negated=neg>contrast,senses=len(ids),rank=j));seen.add((node,i))
    extra.sort(key=lambda h:(h['negated'],h['after_boundary'], -h['overlap'], -h['span'],h['pos'],h['rank'],h['node']))
    return (hs+extra)[:limit]


def prepare(rows,lex,direct,base,memory,d):
    texts=[r['gloss'] for r in rows]
    pp=r3.probabilities(direct,texts,memory,d);fp=r3.probabilities(base,texts,{},d)
    return [dict(text=t,direct=p,foundation=f,heads=[]) for t,p,f in zip(texts,pp,fp)]


def advance(records,ids,candidates,lex,models,d,oracle,budget,seed,stats):
    """Only construct and solve NEW branches for active questions. No future
    graph evidence is cached or evaluated for stopped questions in this call."""
    graphs=[];loc=[]
    for i in ids:
        q=records[i]
        for j in range(len(q['heads']),min(budget,len(candidates[i]))):
            h=candidates[i][j];q['heads'].append(dict(h,modes={}))
            for k,mode in enumerate(r3.MODES):
                graphs.append(r3.branch(lex,h,mode,seed+i*131+j*2+k,depth=12));loc.append((i,j,mode))
    for start in range(0,len(graphs),512):
        chunk=graphs[start:start+512];pred=r2.solve_graphs(chunk,models,d,oracle)
        for g,p,(i,j,mode) in zip(chunk,pred,loc[start:start+512]):
            exact=r2.exact_distances(g) # audit only; never included in features
            stats['total']+=len(exact);stats['correct']+=sum(p[k]==v for k,v in exact.items());stats['negative_total']+=1;stats['negative_correct']+=p[-1]==exact[-1];stats['graphs']+=1;stats['consultations']+=g['consultations'];stats['truncated']+=int(g['truncated'])
            records[i]['heads'][j]['modes'][mode]=dict(graph=g,pred=p,exact=exact)


def evidence(q,prior=None,graph=True):
    p=q['direct'] if prior is None else prior;hs=q['heads'] if graph else [];n=max(1,len(hs));out=[]
    # Keep R3 feature semantics for first five; extra features describe full
    # evidence, explicitly distinguish lexical positions rather than counts of
    # correlated gloss/linked modes. No exact distances or labels used.
    old=r3.features(dict(q,heads=hs[:5]),p,graph)
    for c in range(K):
        hits=[];positions=set();linked=set();gloss=set();both=set();unique=set();clean=set();score=[];allpos=set();
        for h in hs:
            allpos.add(h['pos']);modes=[]
            for mode in r3.MODES:
                item=h['modes'][mode];reach=r3.reachable(item['pred']);
                if c not in reach:continue
                g=item['graph'];dist=reach[c];pos=h['pos'];positions.add(pos);modes.append(mode)
                (linked if mode=='linked' else gloss).add(pos)
                if len(reach)==1:unique.add(pos)
                if not h['negated'] and not h['after_boundary']:clean.add(pos)
                weight=(1. if not h['negated'] else .1)*(1. if not h['after_boundary'] else .45)*(1. if len(reach)==1 else .35)/(math.sqrt(dist)*(1+.12*pos)*(1+.3*h['rank']))
                hits.append((h,g,dist,len(reach),weight,mode));score.append(weight)
            if len(modes)==2:both.add(h['pos'])
        denom=max(1,len(allpos));best=lambda fn:max((fn(*x) for x in hits),default=0.)
        earliest=min((h['pos'] for h,*_ in hits),default=50)
        extra=[len(positions)/denom,len(linked)/denom,len(gloss)/denom,len(both)/denom,len(unique)/denom,len(clean)/denom,
               max(score,default=0.),sum(score)/max(1,len(hs)*2),1/(1+earliest) if hits else 0.,
               best(lambda h,g,d,k,w,m:w*float(m=='linked')),best(lambda h,g,d,k,w,m:w*float(m=='gloss')),
               best(lambda h,g,d,k,w,m:w*float(not g['truncated'])),best(lambda h,g,d,k,w,m:w*min(1,h['overlap']/3)),
               best(lambda h,g,d,k,w,m:w*h['span']/4),best(lambda h,g,d,k,w,m:w/(1+h['senses'])),
               sum(h['negated'] for h,*_ in hits)/max(1,len(hits)),sum(h['after_boundary'] for h,*_ in hits)/max(1,len(hits)),
               sum(g['truncated'] for h,g,*_ in hits)/max(1,len(hits)),len(hits)/max(1,n*2),
               best(lambda h,g,d,k,w,m:1/d),best(lambda h,g,d,k,w,m:float(h['node'].startswith('w:'))),
               len(hs)/BUDGETS[-1],float(bool(hits)),float(c==r3.top(p) and bool(hits))]
        if not graph:extra=[0.]*24
        out.append(old[c]+extra)
    return out


class PrefixVerifier(nn.Module):
    def __init__(self):
        super().__init__();self.net=nn.Sequential(nn.Linear(FEATURES,64),nn.GELU(),nn.Linear(64,32),nn.GELU(),nn.Linear(32,1))
    def forward(self,x):return self.net(x).squeeze(-1)


def get_prefixes(rows,lex,models,d,oracle,direct,base,memory,seed):
    rec=prepare(rows,lex,direct,base,memory,d);cand=[new_heads(lex,q['text']) for q in rec];stats=collections.Counter();prefix=[];forced=[];pri=r3.forced_priors(rec,seed+7)
    for b in BUDGETS:
        advance(rec,range(len(rec)),cand,lex,models,d,oracle,b,seed,stats)
        prefix.append(torch.tensor([evidence(q) for q in rec],dtype=torch.float32));forced.append(torch.tensor([evidence(q,p) for q,p in zip(rec,pri)],dtype=torch.float32))
    return rec,torch.stack(prefix,1),torch.stack(forced,1),dict(stats)


def warm_start(net,old):
    """Embed R3's function exactly on the first 24 features at initialization.
    Extra units are initially disconnected from the old pathway but trainable."""
    with torch.no_grad():
        a,b,c=net.net[0],net.net[2],net.net[4];u,v,w=old.net[0],old.net[2],old.net[4]
        a.weight[:48].zero_();a.weight[:48,:24].copy_(u.weight);a.bias[:48].copy_(u.bias)
        b.weight[:24].zero_();b.weight[:24,:48].copy_(v.weight);b.bias[:24].copy_(v.bias)
        c.weight.zero_();c.weight[:,:24].copy_(w.weight);c.bias.copy_(w.bias)
    return net


def fit(x,fx,y,dx,dy,d,steps,graph=True,replay=None,replay_dev=None,old=None):
    setup(SEED+8,d);net=PrefixVerifier().to(d)
    if old is not None:warm_start(net,old)
    opt=torch.optim.AdamW(net.parameters(),lr=.0015,foreach=False);rng=random.Random(SEED+9)
    def flat(a):
        a=a.clone()
        if not graph:a[...,8:]=0
        return a.reshape(-1,K,FEATURES).to(d)
    xx=flat(torch.cat((x,fx)));yy=torch.tensor(y+y,dtype=torch.long,device=d).repeat_interleave(len(BUDGETS));byclass=[[i for i,j in enumerate(yy.cpu().tolist()) if j==c] for c in range(K)];dev=flat(dx);dy=torch.tensor(dy,device=d);best=None;hist=[]
    if replay:
        rx,rfx,ry=replay;rx=flat(torch.cat((rx,rfx)));ry=torch.tensor(ry+ry,device=d).repeat_interleave(len(BUDGETS))
    if replay_dev:
        vx,vy=replay_dev;vx=flat(vx);vy=torch.tensor(vy,device=d)
    for step in range(1,steps+1):
        net.train();idx=torch.tensor([rng.choice(byclass[rng.randrange(K)]) for _ in range(48 if replay else 64)],device=d);a,b=xx[idx],yy[idx]
        if replay:
            ri=torch.tensor([rng.randrange(len(ry)) for _ in range(16)],device=d);a=torch.cat((a,rx[ri]));b=torch.cat((b,ry[ri]))
        opt.zero_grad(set_to_none=True);loss=F.cross_entropy(net(a),b);loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//8) and step!=steps:continue
        net.eval()
        with torch.no_grad():pred=net(dev).reshape(-1,len(BUDGETS),K).argmax(-1);correct=(pred==dy[:,None]).sum(0).tolist()
        with torch.no_grad():rc=(net(vx).reshape(-1,len(BUDGETS),K).argmax(-1)==vy[:,None]).sum(0).tolist() if replay_dev else [0]*len(BUDGETS)
        # Prefer candidates retaining controlled role skills, then natural Dev.
        retained=not replay_dev or min(rc)>=.90*len(vy)
        score=(retained,correct[-1]+(rc[-1]*len(dy)/len(vy) if replay_dev and not retained else 0),sum(correct),sum(rc));hist.append(dict(step=step,loss=float(loss.detach()),correct=correct,n=len(dy),replay_dev_correct=rc,replay_dev_n=len(vy) if replay_dev else 0))
        if best is None or score>best[0]:best=(score,step,r1.snapshot(net))
    net.load_state_dict(best[2]);return net,hist,best[1]


@torch.no_grad()
def probs(net,x,d,graph=True):
    if not graph:x=x.clone();x[...,8:]=0
    shape=x.shape[:-2];flat=x.reshape(-1,K,FEATURES);net.eval()
    return torch.cat([net(a.to(d)).softmax(-1).cpu() for a in flat.split(256)]).reshape(*shape,K).tolist()


def can_stop(p,previous,cfg,stage):
    if cfg is None:return False
    if stage==len(BUDGETS)-1:return False
    c=r3.top(p);margin=sorted(p)[-1]-sorted(p)[-2]
    return max(p)>=cfg['threshold'] and margin>=cfg['margin'] and (not cfg['stable'] or (previous is not None and r3.top(previous)==c))


def simulate(seq,cfg):
    for j,p in enumerate(seq):
        if can_stop(p,seq[j-1] if j else None,cfg,j):return j,p
    return len(seq)-1,seq[-1]


def calibrate(rows,pp):
    base=sum(r3.top(s[-1])==r['label'] for r,s in zip(rows,pp));opts=[]
    for t in (.70,.80,.85,.90,.95,.975,.99):
        for margin in (.0,.15,.3):
            for stable in (True,False):
                cfg=dict(threshold=t,margin=margin,stable=stable);out=[simulate(s,cfg) for s in pp];correct=sum(r3.top(p)==r['label'] for r,(j,p) in zip(rows,out));cost=sum(BUDGETS[j] for j,p in out)
                if correct>=base and not any(r3.top(seq[-1])==r['label'] and r3.top(p)!=r['label'] for r,seq,(j,p) in zip(rows,pp,out)) and cost<len(rows)*BUDGETS[-1]:opts.append((cost,-correct,cfg))
    return min(opts,key=lambda x:x[:2])[2] if opts else None


def selective(p,cfg):
    if cfg is None:return None
    if max(p)<cfg['threshold'] or sorted(p)[-1]-sorted(p)[-2]<cfg['margin']:return None
    return r3.top(p)


def calibrate_safe(rows,pp,stop):
    final=[simulate(s,stop)[1] for s in pp];opts=[]
    for t in (.5,.6,.7,.8,.85,.9,.95,.975,.99,.995):
        for m in (0.,.1,.2,.3):
            cfg=dict(threshold=t,margin=m);v=r2.metrics(rows,[selective(p,cfg) for p in final]);
            if v['selective_accuracy']>=.95 and v['coverage']>=.50:opts.append((v['correct'],-v['wrong'],cfg))
    return max(opts,key=lambda x:x[:2])[2] if opts else None


def adaptive(rows,lex,models,d,oracle,direct,base,memory,net,stop,safe,seed,force=False):
    rec=prepare(rows,lex,direct,base,memory,d);pri=r3.forced_priors(rec,seed+7) if force else [q['direct'] for q in rec];cand=[new_heads(lex,q['text']) for q in rec];stats=collections.Counter();active=list(range(len(rec)));out=[dict(trace=[]) for _ in rec];prev={}
    for j,b in enumerate(BUDGETS):
        if not active:break
        advance(rec,active,cand,lex,models,d,oracle,b,seed,stats);x=torch.tensor([evidence(rec[i],pri[i]) for i in active],dtype=torch.float32);pp=probs(net,x,d);next_active=[]
        for i,p in zip(active,pp):
            q=rec[i];o=out[i];o['trace'].append(dict(budget=b,heads=len(q['heads']),prob=p));done=j==len(BUDGETS)-1 or len(q['heads'])==len(cand[i]) or can_stop(p,prev.get(i),stop,j)
            if done:o.update(pred=r3.top(p),safe=selective(p,safe),stage=j,heads=len(q['heads']),prior=r3.top(pri[i]),prob=p)
            else:next_active.append(i);prev[i]=p
        active=next_active
    return rec,out,dict(stats)


def recovery(rows,initial,final):
    return dict(initial_wrong=sum(a!=r['label'] for r,a in zip(rows,initial)),corrected=sum(a!=r['label'] and b==r['label'] for r,a,b in zip(rows,initial,final)),lost=sum(a==r['label'] and b!=r['label'] for r,a,b in zip(rows,initial,final)),initial_correct=sum(a==r['label'] for r,a in zip(rows,initial)))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for flag,default in [('run','NEXUS-013DAR4'),('previous','NEXUS-013DAR3'),('recursive-from','NEXUS-013DAR2'),('foundation-from','NEXUS-013DAR1'),('lexical-from','NEXUS-013DA')]:p.add_argument('--'+flag,type=Path,default=Path('runs')/default)
    p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=1024);p.add_argument('--wordnet',type=Path);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--oracle-graphs',action='store_true');a=p.parse_args(argv);a.small=False
    if not 8<=a.steps<=4096:p.error('steps must be 8..4096')
    if a.smoke and not a.oracle_graphs:p.error('smoke requires --oracle-graphs')
    d=device_for(a.device);setup(SEED,d);start=time.perf_counter();reset_mem(d)
    if a.audit_only:
        public,data,teachers=r2.fixture();lex=r2.Lexicon(public,teachers,set());h=new_heads(lex,data['exam'][0]['gloss'])[0];g=r3.branch(lex,h,'linked');print('AUDIT PASS',len(g['nodes']),r2.exact_distances(g));return
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False);paths=[];models={};hashes={};ban={f:set() for f in ('id','word','gloss')};direct=r1.ConceptEncoder(True).to(d);base=r1.ConceptEncoder(True).to(d);oldnet=r3.Verifier().to(d)
    if a.smoke:
        public,data,teachers=r2.fixture();foundation=r1.foundation(smoke=True);source=dict(kind='synthetic_fixture');oldlex=lex=r2.Lexicon(public,teachers,set());memory=lex.words
    else:
        oldpath=r3.checked(a.lexical_from,'curriculum.json');priorpath=r3.checked(a.foundation_from,'curriculum.json');lastpath=r3.checked(a.recursive_from,'curriculum.json');lastmanifest=r3.checked(a.recursive_from,'manifest.json');anchorpath=r3.checked(a.recursive_from,'anchor_labels.json');dc=r3.checked(a.recursive_from,'direct_candidate.pt');cp=r3.checked(a.foundation_from,'progressive_hier/composition.pt');r3data=r3.checked(a.previous,'curriculum.json');r3cp=r3.checked(a.previous,'semantic_verifier.pt');old=r2.read_json(oldpath);prior=r2.read_json(priorpath);last=r2.read_json(lastpath);historical=r2.read_json(r3data);wn.validate(last);wn.validate(historical);ban,teachers=r2.history(old,prior);manifest=r2.read_json(lastmanifest);anchors=r2.read_json(anchorpath)
        for f in ban:ban[f].update(r[f] for dd in (last,historical) for rr in dd.values() for r in rr)
        ban['id'].update(anchors['synsets']);foundation={l:prior[l] for l in r1.LEVELS[:3]};path=a.wordnet or a.lexical_from/'wordnet_source.archive'
        if path.stat().st_size>wn.LIMIT:raise ValueError('archive too large')
        text,lic=wn.archive_data(path.read_bytes());sha=wn.sha(text.encode('ascii'))
        if any(r2.read_json(q/'manifest.json')['source']['data_sha256']!=sha for q in (a.lexical_from,a.foundation_from,a.recursive_from,a.previous)):raise ValueError('historical WordNet differs')
        rows=wn.parse_nouns(text);public=r2.parse_taxonomy(text);data,eligible=fresh_curriculum(rows,ban,seed=SEED);del rows,text
        source=dict(kind='WordNet 3.0',data_sha256=sha,records=len(public),eligible=eligible);(root/'WORDNET-LICENSE.txt').write_bytes(lic)
        excluded={r['id'] for dd in (old,prior['wordnet'],last,historical) for s in ('dev','exam') for r in dd[s]}|{r['id'] for rr in data.values() for r in rr}
        known=teachers+last['train']+manifest['teacher_roots'];oldlex=r2.Lexicon(public,known,excluded)
        if oldlex.labels!=anchors['synsets'] or oldlex.words!=anchors['words']:raise ValueError('R2 memory reconstruction mismatch')
        lex=r2.Lexicon(public,known+historical['train'],excluded);memory=oldlex.words
        st=load(cp);ds=load(dc);vs=load(r3cp)
        if st['level']!='composition' or st['arm']!='progressive_hier' or not st['promoted'] or ds['arm']!='recursive_direct_replay' or vs['features']!=r3.FEATURES:raise ValueError('unexpected checkpoint type')
        base.load_state_dict(st['state']);direct.load_state_dict(ds['state']);oldnet.load_state_dict(vs['model']);paths=[oldpath,priorpath,lastpath,lastmanifest,anchorpath,dc,cp,r3data,r3cp,path]+[q/f for q in (a.lexical_from,a.foundation_from,a.recursive_from,a.previous) for f in ('manifest.json','summary.json')]
        if not a.oracle_graphs:models,hashes,_=r9.load_models(a,d);paths.extend(a.checkpoints/v for v in r9.CHECKPOINTS.values())
    before={str(q):file_hash(q) for q in paths};base.requires_grad_(False).eval();direct.requires_grad_(False).eval();oldnet.requires_grad_(False).eval();ret=r3.retention(base,foundation,d);write_json(root/'curriculum.json',data)
    def prefixes(rows,seed):return get_prefixes(rows,lex,models,d,a.oracle_graphs,direct,base,memory,seed)
    def labels(rows):return [r['label'] for r in rows]
    rec,x,fx,tc=prefixes(data['train'],SEED+1);del rec;print('TRAIN',tc,flush=True)
    dev,dx,dfx,dc=prefixes(data['dev'],SEED+2);del dev,dfx;print('DEV',dc,flush=True)
    rp=r3.replay_rows(foundation,'train');rr,rx,rfx,rc=prefixes(rp,SEED+3);del rr;replay=(rx,rfx,labels(rp))
    rv=r3.replay_rows(foundation,'dev',6);vr,vx,vfx,vc=prefixes(rv,SEED+5);del vr,vfx;replay_dev=(vx,labels(rv))
    net,h,step=fit(x,fx,labels(data['train']),dx,labels(data['dev']),d,a.steps,replay=replay,replay_dev=replay_dev,old=None if a.smoke else oldnet);ab,ha,sa=fit(x,fx,labels(data['train']),dx,labels(data['dev']),d,a.steps,False,replay=replay,replay_dev=replay_dev,old=None if a.smoke else oldnet);del x,fx,rx,rfx,replay,vx,replay_dev
    pp=probs(net,dx,d);stop=calibrate(data['dev'],pp);safe=calibrate_safe(data['dev'],pp,stop);write_json(root/'training.json',dict(neural=h,no_graph=ha));write_json(root/'selection.json',dict(stop=stop,safe=safe,dev_fixed=r2.metrics(data['dev'],[r3.top(s[-1]) for s in pp]),dev_adaptive=r2.metrics(data['dev'],[r3.top(simulate(s,stop)[1]) for s in pp]),dev_probabilities=pp));save(root/'investigation_verifier.pt',dict(model=r1.snapshot(net),ablation=r1.snapshot(ab),step=step,ablation_step=sa,features=FEATURES,budgets=BUDGETS,stop=stop,safe=safe));del dx,pp
    parity=0;results={};cores={'train':tc,'dev':dc,'replay':rc,'replay_dev':vc};recover={};cost={};exam=data['exam'];sets={'normal':exam,'counterfactual':wn.swapped(exam,SEED+4),'role':r3.role_challenge()}
    for i,(name,rows) in enumerate(sets.items()):
        seed=SEED+100+i
        fixed,x,fx,fc=prefixes(rows,seed);cores[name+'_fixed']=fc;pp=probs(net,x,d);no=probs(ab,x,d,False);forced=probs(net,fx,d)
        old,oc=r3.collect([r['gloss'] for r in rows],oldlex,models,d,a.oracle_graphs,[q['direct'] for q in fixed],[q['foundation'] for q in fixed],seed);cores[name+'_r3']=oc
        op=r3.net_probs(oldnet,torch.tensor([r3.features(q) for q in old],device=d))
        ar,ao,ac=adaptive(rows,lex,models,d,a.oracle_graphs,direct,base,memory,net,stop,safe,seed);cores[name+'_adaptive']=ac
        fr,fo,foc=adaptive(rows,lex,models,d,a.oracle_graphs,direct,base,memory,net,stop,safe,seed,True);cores[name+'_forced']=foc
        outputs=[]
        for j,(q,o,f) in enumerate(zip(fixed,ao,fo)):
            sj,sp=simulate(pp[j],stop);fj,fp=simulate(forced[j],stop)
            parity+=int(o['pred']!=r3.top(sp))+int(f['pred']!=r3.top(fp))
            outputs.append(dict(direct=r3.top(q['direct']),r3=r3.top(op[j]),fixed5=r3.top(pp[j][0]),fixed10=r3.top(pp[j][1]),fixed16=r3.top(pp[j][-1]),no_graph=r3.top(no[j][-1]),adaptive=o['pred'],safe=o['safe'],forced_prior=f['prior'],forced_adaptive=f['pred'],forced_safe=f['safe'],trace=o['trace'],forced_trace=f['trace']))
        keys=('direct','r3','fixed5','fixed10','fixed16','no_graph','adaptive','safe','forced_prior','forced_adaptive','forced_safe');results[name]={k:r2.metrics(rows,[o[k] for o in outputs]) for k in keys};recover[name]={k:recovery(rows,[o[initial] for o in outputs],[o[k] for o in outputs]) for k,initial in [('adaptive','direct'),('forced_adaptive','forced_prior')]};recover[name]['versus_r3']=recovery(rows,[o['r3'] for o in outputs],[o['adaptive'] for o in outputs]);cost[name]=dict(fixed_graphs=fc['graphs'],adaptive_graphs=ac['graphs'],fixed_consultations=fc['consultations'],adaptive_consultations=ac['consultations'],forced_consultations=foc['consultations'],stage_counts=dict(collections.Counter(o['stage'] for o in ao)),actual_heads=sum(o['heads'] for o in ao));write_json(root/(name+'_predictions.json'),dict(ids=[r['id'] for r in rows],labels=labels(rows),outputs=outputs,records=ar,forced_records=fr,fixed_records=fixed,r3_records=old));print(name,results[name]['adaptive'],recover[name],cost[name],flush=True);del fixed,x,fx,ar,fr,old
    n=results['normal'];c=results['counterfactual'];rr=recover['normal'];crit=dict(real_wordnet=not a.smoke,trained_core=not a.oracle_graphs,history_excluded=not a.smoke,normal_accuracy=n['adaptive']['accuracy']>=.90,counterfactual_accuracy=c['adaptive']['accuracy']>=.90,macro_accuracy=all(sum(v['adaptive']['per_class'].values())/K>=.90 and min(v['adaptive']['per_class'].values())>=.80 for v in (n,c)),selective_accuracy=n['safe']['selective_accuracy']>=.95,selective_coverage=n['safe']['coverage']>=.50,retention=all(v['accuracy']==1. for v in ret.values()),role_retention=results['role']['adaptive']['accuracy']>=.90,graph_accuracy=all(v.get('total',0)>0 and v['correct']/v['total']>=.99 for v in cores.values()),negative_probes=all(v.get('negative_total',0)>0 and v['negative_correct']==v['negative_total'] for v in cores.values()),recovery=rr['adaptive']['corrected']>rr['adaptive']['lost'],limited_deterioration=rr['adaptive']['lost']<=.05*rr['adaptive']['initial_correct'],forced_recovery=rr['forced_adaptive']['corrected']>rr['forced_adaptive']['lost'],prefix_parity=parity==0,originals_unchanged=before=={str(q):file_hash(q) for q in paths})
    advantage=n['adaptive']['accuracy']>=n['r3']['accuracy']+.03 and n['adaptive']['accuracy']>=n['no_graph']['accuracy']+.03 and c['adaptive']['accuracy']>=c['r3']['accuracy'];efficiency=n['adaptive']['correct']>=n['fixed16']['correct'] and cost['normal']['adaptive_consultations']<cost['normal']['fixed_consultations']
    files=[Path(__file__),ROOT/'tests/test_nexus013dar4.py',ROOT/'NEXUS-013DAR4.md',ROOT/'nexus013dar3.py',ROOT/'nexus013dar2.py',ROOT/'nexus013dar1.py',ROOT/'nexus009.py',ROOT/'nexus005r7.py',ROOT/'nexus006.py']
    write_json(root/'manifest.json',dict(seed=SEED,source=source,device=str(d),oracle_graphs=a.oracle_graphs,steps=a.steps,counts={s:len(rr) for s,rr in data.items()},class_counts={s:dict(collections.Counter(r['label'] for r in rr)) for s,rr in data.items()},excluded={f:len(v) for f,v in ban.items()},core_hashes=hashes,protected=before,source_hashes={f.relative_to(ROOT).as_posix():file_hash(f) for f in files},budgets=BUDGETS,params=sum(p.numel() for p in net.parameters()),old_anchors=len(oldlex.labels),expanded_anchors=len(lex.labels)))
    summary=dict(pass_all=all(crit.values()),advantage=advantage,efficiency=efficiency,prefix_mismatches=parity,criteria=crit,results=results,core=cores,recovery=recover,cost=cost,retention=ret,stop=stop,safe=safe,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(root).as_posix():file_hash(f) for f in root.rglob('*') if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'NEXUS-013DAR4_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for f in files:z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'EFFICIENCY',efficiency,'REPORT',report,flush=True)
if __name__=='__main__':main()
