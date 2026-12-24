"""013D-A-R3: epistemic semantic reasoning, independent hypothesis graphs.
Frozen R2 semantic prior and HLR/Frontier, learned evidence adjudication.
No target synset ID or exam label enters inference; no internet or promotion.
"""
import argparse, collections, math, random, re, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus013dar2 as r2
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem

ROOT=Path(__file__).resolve().parent
r1=r2.r1; wn=r2.wn; r9=r2.r9; K=r2.K
SEED=131431; HEADS=5; CAP=15; DEPTH=7; FEATURES=24
MODES=('gloss','linked'); ARMS=('direct','foundation','r2_hybrid','rule','neural_no_graph','neural','safe')
# These are cues, not a POS parser or a certificate of a sense.
BOUNDARY=set('having with containing consisting used made from for of by near without including resembling like which that who whose where'.split())

def hypotheses(lex,text,limit=HEADS):
    """Find multiple senses/heads; first pass diversifies positions before extra senses.
    No target name or synset ID. Surface cues remain fallible.
    """
    tokens=r1.tokenize(text); context=set(tokens)-r2.STOP; groups=[]
    for i,w in enumerate(tokens[:18]):
        if w in r2.STOP or not w.isalpha():continue
        hits=[]
        for n in range(min(4,len(tokens)-i),0,-1):
            ws=tokens[i:i+n]
            if not all(t.isalpha() for t in ws):continue
            for form in r2.stem_forms(ws[-1]):
                phrase=' '.join(ws[:-1]+[form]); ids=lex.index.get(phrase,())
                if phrase not in lex.words and not ids:continue
                rank=sorted(ids,key=lambda x:(-len((set(r1.tokenize(lex.records[x]['gloss']))-r2.STOP)&context),x))
                for node in (['w:'+phrase] if phrase in lex.words else [])+['s:'+sid for sid in rank[:2]]:
                    overlap=0 if node.startswith('w:') else len((set(r1.tokenize(lex.records[node[2:]]['gloss']))-r2.STOP)&(context-set(ws)))
                    # Scope/negation cues are not guaranteed correct for free text.
                    prefix=tokens[:i]; neg=max((j for j,t in enumerate(prefix) if t in ('not','rather')),default=-1); contrast=max((j for j,t in enumerate(prefix) if t=='but'),default=-1)
                    hits.append(dict(node=node,phrase=phrase,pos=i,span=n,overlap=overlap,after_boundary=any(t in BOUNDARY for t in prefix),negated=neg>contrast,senses=len(ids),rank=len(hits)))
                break
            if hits:break
        if hits:groups.append(hits)
    out=[]; seen=set()
    # Reserve capacity for multiple positions AND alternative senses of the
    # earliest plausible heads; otherwise five distinct words exhaust the cap.
    candidates=[g[0] for g in groups[:3]]+[g[j] for j in (1,2) for g in groups[:2] if j<len(g)]+[g[0] for g in groups[3:]]+[g[j] for j in (1,2) for g in groups[2:] if j<len(g)]
    for h in candidates:
        if (h['node'],h['pos']) in seen:continue
        out.append(h);seen.add((h['node'],h['pos']))
        if len(out)==limit:return out
    return out

def branch(lex,h,mode,seed=0,cap=CAP,depth=DEPTH):
    """A separate bounded subgraph per hypothesis; reserve one absent node.
    Retrieval cache is local to this branch; no cross-branch proof concatenation.
    """
    if mode not in MODES or not 3<=cap<=15 or not 1<=depth<=15:raise ValueError('bad branch limits')
    nodes=['query',h['node']];relations=[('query',h['node'],'head_hypothesis:'+h['phrase'])];queue=collections.deque([(h['node'],1)]);expanded=set();truncated=False;edges_seen={tuple(relations[0][:2])}
    while queue:
        node,level=queue.popleft()
        if node in expanded:continue
        expanded.add(node)
        for dest,why in lex.expand(node,mode):
            if node==dest:continue
            if level>=depth and not dest.startswith('c:'):truncated=True;continue
            if dest not in nodes:
                if len(nodes)>=cap:truncated=True;continue
                nodes.append(dest)
                if not dest.startswith('c:'):queue.append((dest,level+1))
            if (node,dest) not in edges_seen:relations.append((node,dest,why));edges_seen.add((node,dest))
    sy=list(r9.SYMBOLS);random.Random(seed).shuffle(sy);mapping=dict(zip(nodes,sy));edges=tuple(sorted((mapping[a],mapping[b]) for a,b,_ in relations))
    return dict(mode=mode,nodes=nodes,relations=relations,mapping=mapping,edges=edges,start=mapping['query'],goals={int(n[2:]):mapping[n] for n in nodes if n.startswith('c:')},negative_goal=sy[len(nodes)],truncated=truncated,consultations=len(expanded))

def reachable(p):
    if p.get(-1)!=r9.r7.UNREACH or any(v==r9.r006.ABSTAIN for v in p.values()):return {}
    return {k:v for k,v in p.items() if k>=0 and 0<v<r9.r7.UNREACH}

@torch.no_grad()
def probabilities(model,texts,memory,d):
    rows=[dict(gloss=t,label=0) for t in texts];ts=r1.tensorize(rows,d,memory);model.eval();out=[]
    for x,c,e in zip(*(t.split(128) for t in ts[:3])):out.extend(model(x,c,e).softmax(-1).cpu().tolist())
    return out

def top(p):return max(range(K),key=lambda j:p[j])

def collect(texts,lex,models,d,oracle,direct,foundation,seed):
    """All policy inputs are text, frozen priors and retrieved public evidence."""
    records=[]; graphs=[]; loc=[]
    for i,text in enumerate(texts):
        q=dict(text=text,direct=direct[i],foundation=foundation[i],heads=[])
        for j,h in enumerate(hypotheses(lex,text)):
            q['heads'].append(dict(h,modes={}))
            for k,mode in enumerate(MODES):graphs.append(branch(lex,h,mode,seed+i*31+j*2+k));loc.append((i,j,mode))
        records.append(q)
    core=collections.Counter();
    for base in range(0,len(graphs),1024):
        chunk=graphs[base:base+1024];pred=r2.solve_graphs(chunk,models,d,oracle)
        for g,p,(i,j,mode) in zip(chunk,pred,loc[base:base+1024]):
            exact=r2.exact_distances(g);core['total']+=len(exact);core['correct']+=sum(p[k]==v for k,v in exact.items());core['negative_total']+=1;core['negative_correct']+=p[-1]==exact[-1];core['graphs']+=1;core['truncated']+=int(g['truncated']);core['consultations']+=g['consultations']
            records[i]['heads'][j]['modes'][mode]=dict(graph=g,pred=p,exact=exact)
    return records,dict(core)

def features(q,prior=None,graph=True):
    """One fixed-width vector per possible conclusion. No exam labels, exact
    solver distances or target synset IDs are used. Exact is audit-only.
    """
    prior=q['direct'] if prior is None else prior; f=q['foundation'];out=[]
    for c in range(K):
        hits=[]; bymode={m:[] for m in MODES}; agreements=0
        for h in q['heads'] if graph else []:
            seen=[]
            for mode in MODES:
                item=h['modes'][mode]; reached=reachable(item['pred']);
                if c in reached:
                    hit=(h, item['graph'], reached[c],len(reached));hits.append(hit);bymode[mode].append(hit);seen.append(mode)
            agreements+=len(seen)==2
        best=lambda fn: max((fn(*x) for x in hits),default=0.)
        count=lambda mode:len(bymode[mode])/HEADS
        v=[prior[c],f[c],float(c==top(prior)),float(c==top(f)),max(prior),max(f),math.log(max(prior[c],1e-8))/18,math.log(max(f[c],1e-8))/18,
           count('gloss'),count('linked'),agreements/HEADS,len(hits)/(HEADS*2),
           best(lambda h,g,d,n:1/d),best(lambda h,g,d,n:1/(1+h['pos'])),best(lambda h,g,d,n:h['span']/4),best(lambda h,g,d,n:min(1,h['overlap']/4)),
           best(lambda h,g,d,n:float(not h['after_boundary'])),best(lambda h,g,d,n:float(not h['negated'])),best(lambda h,g,d,n:float(not g['truncated'])),best(lambda h,g,d,n:float(n==1)),
           best(lambda h,g,d,n:1/(1+h['senses'])),best(lambda h,g,d,n:1/(1+h['rank'])),
           sum(not h['negated'] and not h['after_boundary'] for h,g,d,n in hits)/(HEADS*2),sum(not g['truncated'] and n==1 for h,g,d,n in hits)/(HEADS*2)]
        assert len(v)==FEATURES;out.append(v)
    return out

def rule(q,prior=None):
    """Control: role cues + linked/gloss support, no learned verifier."""
    p=q['direct'] if prior is None else prior;fs=features(q,p); scores=[]
    for j,v in enumerate(fs):scores.append(p[j]+.40*v[10]+.25*v[13]+.18*v[16]+.18*v[19]+.15*v[23] if v[11] else p[j])
    return top(scores)

class Verifier(nn.Module):
    def __init__(self):
        super().__init__();self.net=nn.Sequential(nn.Linear(FEATURES,48),nn.GELU(),nn.Linear(48,24),nn.GELU(),nn.Linear(24,1))
    def forward(self,x):return self.net(x).squeeze(-1)

def tensors(records,labels,d,graph=True,aug=False):
    xx=[];yy=[];rng=random.Random(SEED+12)
    for q,y in zip(records,labels):
        xx.append(features(q,graph=graph));yy.append(y)
        if aug:
            p=list(q['direct']);a=top(p);b=rng.choice([j for j in range(K) if j!=a]);p[a],p[b]=p[b],p[a];xx.append(features(q,p,graph));yy.append(y)
    return torch.tensor(xx,dtype=torch.float32,device=d),torch.tensor(yy,dtype=torch.long,device=d)

@torch.no_grad()
def net_probs(model,x):model.eval();return model(x).softmax(-1).cpu().tolist()

def fit(train,dev,ty,dy,d,steps,graph=True,replay=None,replay_labels=None,replay_dev=None,replay_dev_labels=None):
    setup(SEED+4,d);model=Verifier().to(d);opt=torch.optim.AdamW(model.parameters(),lr=.002,foreach=False);rng=random.Random(SEED+5)
    x,y=tensors(train,ty,d,graph,True);dx,dy=tensors(dev,dy,d,graph);best=None;history=[]
    if replay:
        rx,ry=tensors(replay,replay_labels,d,graph,True);vx,vy=tensors(replay_dev,replay_dev_labels,d,graph)
    for step in range(1,steps+1):
        model.train();idx=torch.tensor([rng.randrange(len(y)) for _ in range(48 if replay else 64)],device=d);xx,yy=x[idx],y[idx]
        if replay:
            ri=torch.tensor([rng.randrange(len(ry)) for _ in range(16)],device=d);xx=torch.cat((xx,rx[ri]));yy=torch.cat((yy,ry[ri]))
        opt.zero_grad(set_to_none=True);loss=F.cross_entropy(model(xx),yy);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//8) and step!=steps:continue
        pp=net_probs(model,dx);correct=sum(top(p)==int(j) for p,j in zip(pp,dy.cpu().tolist()));rc=sum(top(p)==int(j) for p,j in zip(net_probs(model,vx),vy.cpu().tolist())) if replay else 0;history.append(dict(step=step,loss=float(loss.detach()),correct=correct,n=len(dy),replay_dev_correct=rc,replay_dev_n=len(vy) if replay else 0));score=(correct,rc)
        if best is None or score>best[0]:best=(score,step,r1.snapshot(model))
    model.load_state_dict(best[2]);return model,history,best[1]

def infer(records,net,ablation,d,prior_override=None):
    priors=[q['direct'] for q in records] if prior_override is None else prior_override
    x=torch.tensor([features(q,p) for q,p in zip(records,priors)],dtype=torch.float32,device=d);no=torch.tensor([features(q,p,False) for q,p in zip(records,priors)],dtype=torch.float32,device=d)
    pp=net_probs(net,x);nn=net_probs(ablation,no)
    return [dict(direct=top(p),foundation=top(q['foundation']),rule=rule(q,p),neural_no_graph=top(n),neural=top(v),prob=v,margin=sorted(v)[-1]-sorted(v)[-2]) for q,p,v,n in zip(records,priors,pp,nn)]

def safe_apply(q,out,cfg,fs=None):
    if cfg is None:return None
    c=out['neural'];v=(features(q) if fs is None else fs)[c]
    if out['prob'][c]<cfg['threshold'] or out['margin']<cfg['margin']:return None
    if cfg['support']=='any' and not v[11]:return None
    if cfg['support']=='both' and not v[10]:return None
    if cfg['support']=='unambiguous' and not v[23]:return None
    return c

def calibrate(rows,records,out):
    opts=[]; cached=[features(q) for q in records]
    for support in ('none','any','both','unambiguous'):
        for t in (.5,.6,.7,.8,.85,.9,.95,.975,.99):
            for margin in (0.,.1,.2):
                cfg=dict(support=support,threshold=t,margin=margin);m=r2.metrics(rows,[safe_apply(q,o,cfg,fs) for q,o,fs in zip(records,out,cached)])
                if m['coverage']>=.30 and m['selective_accuracy']>=.90:opts.append((m['correct'],-m['wrong'],cfg,m))
    if not opts:return None
    return max(opts,key=lambda x:x[:2])[2]

def forced_priors(records,seed):
    rng=random.Random(seed);out=[]
    for q in records:
        p=list(q['direct']);a=top(p);b=rng.choice([j for j in range(K) if j!=a]);p[a],p[b]=p[b],p[a];out.append(p)
    return out

def replay_rows(foundation,split,per_class=24):
    if split not in ('train','dev'):raise ValueError('replay may not access exam')
    rng=random.Random(SEED+31+(split=='dev'));out=[]
    for level in ('relations','composition'):
        for c in range(K):
            pool=[r for r in foundation[level][split] if r['label']==c];rng.shuffle(pool);out.extend(pool[:per_class])
    rng.shuffle(out);return out

def role_challenge(seed=SEED+21):
    """Independent diagnostic, not used to fit or select any policy. Two role
    reversals per pair, in three new phrasings using the established vocabulary.
    This is a controlled contrast test, not natural-language benchmark evidence.
    """
    rng=random.Random(seed);rows=[]
    forms=('not the {b}; it is the {a}', 'the {a} accompanied by the {b}', 'beside the {b} stands the {a}')
    for c in range(K):
        j=(c+3)%K
        for k,form in enumerate(forms):
            a=rng.choice(r1.ANCHORS[c]);b=rng.choice(r1.ANCHORS[j]);group=f'{c}:{j}:{k}'
            for x,y,label in ((a,b,c),(b,a,j)):
                rows.append(dict(id=f'role:{len(rows)}',word='unseen name',gloss=form.format(a=x,b=y),label=label,group=group))
    return rows

def retention(model,foundation,d):
    return {l:wn.metrics(foundation[l]['exam'],r1.predict(model,r1.tensorize(foundation[l]['exam'],d,{}))) for l in r1.LEVELS[:3]}

def checked(path,name):
    s=r2.read_json(path/'summary.json');f=path/name
    if file_hash(f)!=s['output_hashes'][name]:raise ValueError('historical output hash mismatch: '+str(f))
    return f

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR3'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-013DAR2'));p.add_argument('--foundation-from',type=Path,default=Path('runs/NEXUS-013DAR1'));p.add_argument('--lexical-from',type=Path,default=Path('runs/NEXUS-013DA'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=512);p.add_argument('--wordnet',type=Path);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--oracle-graphs',action='store_true');a=p.parse_args(argv);a.small=False
    if not 8<=a.steps<=4096:p.error('steps must be 8..4096')
    if a.smoke and not a.oracle_graphs:p.error('smoke requires --oracle-graphs')
    d=device_for(a.device);setup(SEED,d);start=time.perf_counter();reset_mem(d)
    if a.audit_only:
        public,data,teachers=r2.fixture();lex=r2.Lexicon(public,teachers,set());h=hypotheses(lex,data['exam'][0]['gloss'])[0];g=branch(lex,h,'linked');print('AUDIT PASS',len(g['nodes']),r2.exact_distances(g));return
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False);paths=[];models={};hashes={};ban={f:set() for f in ('id','word','gloss')};direct=r1.ConceptEncoder(True).to(d);base=r1.ConceptEncoder(True).to(d)
    if a.smoke:
        public,data,teachers=r2.fixture();foundation=r1.foundation(smoke=True);source=dict(kind='synthetic_fixture');memory=dict(r1.ANCHOR_MEMORY);lex=r2.Lexicon(public,teachers,set())
    else:
        oldpath=checked(a.lexical_from,'curriculum.json');priorpath=checked(a.foundation_from,'curriculum.json');lastpath=checked(a.previous,'curriculum.json');lastmanifest=checked(a.previous,'manifest.json');anchorpath=checked(a.previous,'anchor_labels.json');dc=checked(a.previous,'direct_candidate.pt');cp=checked(a.foundation_from,'progressive_hier/composition.pt');old=r2.read_json(oldpath);prior=r2.read_json(priorpath);last=r2.read_json(lastpath);wn.validate(last);ban,teachers=r2.history(old,prior);manifest=r2.read_json(lastmanifest);anchors=r2.read_json(anchorpath)
        for f in ban:ban[f].update(r[f] for rr in last.values() for r in rr)
        ban['id'].update(anchors['synsets']);foundation={l:prior[l] for l in r1.LEVELS[:3]}
        path=a.wordnet or a.lexical_from/'wordnet_source.archive'
        if path.stat().st_size>wn.LIMIT:raise ValueError('archive too large')
        text,lic=wn.archive_data(path.read_bytes());sha=wn.sha(text.encode('ascii'))
        if any(r2.read_json(p/'manifest.json')['source']['data_sha256']!=sha for p in (a.lexical_from,a.foundation_from,a.previous)):raise ValueError('historical WordNet differs')
        rows=wn.parse_nouns(text);public=r2.parse_taxonomy(text);data,eligible=r1.natural(rows,ban,seed=SEED);del rows,text
        source=dict(kind='WordNet 3.0',data_sha256=sha,records=len(public),eligible=eligible);(root/'WORDNET-LICENSE.txt').write_bytes(lic)
        excluded={r['id'] for dd in (old,prior['wordnet'],last) for s in ('dev','exam') for r in dd[s]}|{r['id'] for rr in data.values() for r in rr}
        lex=r2.Lexicon(public,teachers+last['train']+manifest['teacher_roots'],excluded)
        if lex.labels!=anchors['synsets'] or lex.words!=anchors['words']:raise ValueError('R2 lexical memory reconstruction mismatch')
        memory=lex.words;st=load(cp);ds=load(dc)
        if st['level']!='composition' or st['arm']!='progressive_hier' or not st['promoted'] or ds['arm']!='recursive_direct_replay':raise ValueError('unexpected checkpoint type')
        base.load_state_dict(st['state']);direct.load_state_dict(ds['state']);paths=[oldpath,priorpath,lastpath,lastmanifest,anchorpath,dc,cp,path]+[p/f for p in (a.lexical_from,a.foundation_from,a.previous) for f in ('manifest.json','summary.json')]
        if not a.oracle_graphs:models,hashes,_=r9.load_models(a,d);paths.extend(a.checkpoints/v for v in r9.CHECKPOINTS.values())
    before={str(p):file_hash(p) for p in paths};base.requires_grad_(False).eval();direct.requires_grad_(False).eval();ret=retention(base,foundation,d);ret_direct=retention(direct,foundation,d);write_json(root/'curriculum.json',data)
    def prepare(rows,seed):
        texts=[r['gloss'] for r in rows];pp=probabilities(direct,texts,memory,d);fp=probabilities(base,texts,{},d);return collect(texts,lex,models,d,a.oracle_graphs,pp,fp,seed)
    train,ct=prepare(data['train'],SEED+1);print('TRAIN graphs',ct,flush=True);dev,cv=prepare(data['dev'],SEED+2);print('DEV graphs',cv,flush=True)
    ty=[r['label'] for r in data['train']];dy=[r['label'] for r in data['dev']];rp=replay_rows(foundation,'train');rv=replay_rows(foundation,'dev',6);rp_rec,rp_core=prepare(rp,SEED+32);rv_rec,rv_core=prepare(rv,SEED+33);kw=dict(replay=rp_rec,replay_labels=[r['label'] for r in rp],replay_dev=rv_rec,replay_dev_labels=[r['label'] for r in rv]);net,h,step=fit(train,dev,ty,dy,d,a.steps,**kw);ab,ha,sa=fit(train,dev,ty,dy,d,a.steps,False,**kw);del train;del kw;del rp_rec;del rv_rec
    dout=infer(dev,net,ab,d);cfg=calibrate(data['dev'],dev,dout);dm={k:r2.metrics(data['dev'],[o[k] for o in dout]) for k in ('direct','foundation','rule','neural_no_graph','neural')};selected=max(('rule','neural'),key=lambda k:(dm[k]['correct'],k=='neural'))
    save(root/'semantic_verifier.pt',dict(model=r1.snapshot(net),ablation=r1.snapshot(ab),step=step,ablation_step=sa,features=FEATURES,selected=selected,safe=cfg));write_json(root/'training.json',dict(neural=h,no_graph=ha));write_json(root/'selection.json',dict(dev=dm,selected=selected,safe=cfg));write_json(root/'dev_predictions.json',dict(records=dev,outputs=dout));del dev
    results={};cores={};recover={};exam=data['exam'];sets={'normal':exam,'counterfactual':wn.swapped(exam,SEED+3)}
    for name,rows in sets.items():
        rec,core=prepare(rows,SEED+4);cores[name]=core;out=infer(rec,net,ab,d);pri=forced_priors(rec,SEED+5);forced=infer(rec,net,ab,d,pri)
        # Same R2 baseline on fresh test. Target IDs never provided to text arms.
        baseline,bc=r2.evaluate_graphs(rows,[(top(q['direct']),max(q['direct'])) for q in rec],lex,models,d,a.oracle_graphs,False,SEED+6);cores[name+'_r2']=bc
        for q,o,b,f,p in zip(rec,out,baseline,forced,pri):o['r2_hybrid']=b['hybrid'];o['safe']=safe_apply(q,o,cfg);o['forced_direct']=top(p);o['forced_recovered']=f[selected];o['forced_prior']=p;o['forced_safe']=safe_apply(q,f,cfg,features(q,p))
        results[name]={k:r2.metrics(rows,[o[k] for o in out]) for k in ARMS+('forced_direct','forced_recovered','forced_safe')}
        recover[name]=dict(natural_wrong=sum(o['direct']!=r['label'] for o,r in zip(out,rows)),natural_corrected=sum(o['direct']!=r['label'] and o[selected]==r['label'] for o,r in zip(out,rows)),natural_lost=sum(o['direct']==r['label'] and o[selected]!=r['label'] for o,r in zip(out,rows)),forced_wrong=sum(o['forced_direct']!=r['label'] for o,r in zip(out,rows)),forced_corrected=sum(o['forced_direct']!=r['label'] and o['forced_recovered']==r['label'] for o,r in zip(out,rows)),forced_lost=sum(o['forced_direct']==r['label'] and o['forced_recovered']!=r['label'] for o,r in zip(out,rows)),safe_corrected=sum(o['direct']!=r['label'] and o['safe']==r['label'] for o,r in zip(out,rows)),safe_lost_wrong=sum(o['direct']==r['label'] and o['safe'] is not None and o['safe']!=r['label'] for o,r in zip(out,rows)),safe_lost_abstain=sum(o['direct']==r['label'] and o['safe'] is None for o,r in zip(out,rows)))
        write_json(root/(name+'_predictions.json'),dict(records=rec,outputs=out,labels=[r['label'] for r in rows],ids=[r['id'] for r in rows]));print(name,results[name][selected],recover[name],flush=True)
    # Keep controlled role reversals separate from the natural exam and PASS.
    role=role_challenge();rc,role_core=prepare(role,SEED+22);ro=infer(rc,net,ab,d)
    role_metrics={k:r2.metrics(role,[o[k] for o in ro]) for k in ('direct','foundation','rule','neural_no_graph','neural')}
    role_pairs={k:sum(all(ro[i+j][k]==role[i+j]['label'] for j in (0,1)) for i in range(0,len(role),2)) for k in role_metrics}
    write_json(root/'role_challenge.json',dict(rows=role,records=rc,outputs=ro,metrics=role_metrics,pairs_correct=role_pairs,pairs_total=len(role)//2,core=role_core))
    n=results['normal'];c=results['counterfactual'];rr=recover['normal'];criteria=dict(real_wordnet=not a.smoke,trained_core=not a.oracle_graphs,history_excluded=not a.smoke,graph_accuracy=all(v.get('total',0)>0 and v['correct']/v['total']>=.99 for v in list(cores.values())+[ct,cv,rp_core,rv_core,role_core]),negative_probes=all(v.get('negative_total',0)>0 and v['negative_correct']==v['negative_total'] for v in list(cores.values())+[ct,cv,rp_core,rv_core,role_core]),normal_accuracy=n[selected]['accuracy']>=.65,counterfactual_accuracy=c[selected]['accuracy']>=.60,selective_accuracy=n['safe']['selective_accuracy']>=.90,selective_coverage=n['safe']['coverage']>=.30,retention=all(v['accuracy']==1. for v in ret.values()),recovery=rr['natural_corrected']>rr['natural_lost'],forced_recovery=rr['forced_corrected']>rr['forced_lost'],originals_unchanged=before=={str(p):file_hash(p) for p in paths})
    advantage=n['neural']['accuracy']>=max(n['direct']['accuracy'],n['r2_hybrid']['accuracy'],n['rule']['accuracy'],n['neural_no_graph']['accuracy'])+.03 and c['neural']['accuracy']>=c['direct']['accuracy']
    files=[Path(__file__),ROOT/'tests/test_nexus013dar3.py',ROOT/'NEXUS-013DAR3.md',ROOT/'nexus013dar2.py',ROOT/'nexus013dar1.py',ROOT/'nexus009.py',ROOT/'nexus005r7.py',ROOT/'nexus006.py']
    write_json(root/'manifest.json',dict(seed=SEED,source=source,device=str(d),oracle_graphs=a.oracle_graphs,steps=a.steps,counts={s:len(rr) for s,rr in data.items()},replay_counts=dict(train=len(rp),dev=len(rv)),excluded={f:len(v) for f,v in ban.items()},core_hashes=hashes,protected=before,source_hashes={f.relative_to(ROOT).as_posix():file_hash(f) for f in files},heads=HEADS,cap=CAP,depth=DEPTH,params=sum(p.numel() for p in net.parameters())))
    summary=dict(pass_all=all(criteria.values()),advantage=advantage,criteria=criteria,selected=selected,safe=cfg,results=results,core=cores,train_core=ct,dev_core=cv,replay_core=dict(train=rp_core,dev=rv_core),role_challenge=dict(metrics=role_metrics,pairs_correct=role_pairs,pairs_total=len(role)//2,core=role_core),recovery=recover,retention=ret,direct_retention=ret_direct,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(root).as_posix():file_hash(f) for f in root.rglob('*') if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'NEXUS-013DAR3_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for f in files:z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'SELECTED',selected,'REPORT',report,flush=True)
if __name__=='__main__':main()
