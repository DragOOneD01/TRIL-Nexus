"""012R6: recursive premise verification using independent relational observations.
Frozen cognitive graph solver; learned joint world scorer. Certified observations
are a simulated trust contract, not web truth. No live access or training of core.
"""
import argparse, copy, itertools, json, math, random, time, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from dataclasses import asdict
import torch
from torch import nn
import nexus012r5 as prev
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus.config import digest
p=prev.p; r=prev.r; ROOT=Path(__file__).resolve().parent
REF=json.loads((ROOT/'nexus012r6_reference.json').read_text(encoding='utf-8'))
ABSTAIN=p.ABSTAIN; BUDGETS=(0,1,3,4); ARMS=('prior','logical','bayesian','neural','neural_soft','hybrid'); PRIMARY='hybrid'
FAMILIES=('certified','mixed','noisy_only','uninformative'); MODES=('natural','injected'); W=4
THRESHOLDS=(.5,.7,.8,.9,.95,.975,.99,.995,1.01)

def graph_for(cases,seed,ban,i,novel):
    rng=random.Random(seed+i*101)
    for _ in range(1000):
        n=rng.choice((12,16) if novel else (8,12)); nodes=rng.sample(list(r.r7.SYMBOLS),n); spine=nodes[:7]; other=nodes[7:]
        e=set(zip(spine,spine[1:])); e.update(zip(other,other[1:]));
        if novel:
            # Unseen reverse links and alternate detours; no direct target pair.
            e.add((spine[4],spine[2])); e.add((spine[1],other[0])); e.add((other[-1],spine[5]))
        disputed=[(spine[1],spine[3]),(spine[3],spine[5]),(spine[2],spine[5])];rng.shuffle(disputed)
        worlds=[tuple(sorted(e|{edge for j,edge in enumerate(disputed) if mask>>j&1})) for mask in range(8)]
        keys={r.r9.r5.gh(w) for w in worlds}
        if len(keys)==8 and not keys&ban:ban.update(keys);break
    else:raise RuntimeError('graph split exhausted')
    return dict(id=f'{seed}-r6-{i}',cases=[c.id for c in cases],edges=sorted(e),disputed=disputed,worlds=worlds,start=spine[1],goal=spine[5],truth_mask=sum(c.truth<<j for j,c in enumerate(cases)),nodes=nodes)

def witnesses(g,family,rng):
    # Dataset construction only: select auxiliary questions by public candidate
    # world partitions, NOT by the hidden true world. Never ask the target or a
    # disputed edge directly. Truth used later only to simulate observations.
    prohibited={tuple(e) for e in g['disputed']}|{(g['start'],g['goal']),(g['goal'],g['start'])}
    dist={(i,a):r.r7.teacher(w,a) for i,w in enumerate(g['worlds']) for a in g['nodes']}
    candidates=[]
    for a,b in itertools.permutations(g['nodes'],2):
        if (a,b) in prohibited:continue
        sig=tuple(dist[i,a][r.r9.IDX[b]] for i in range(8));candidates.append(((a,b),sig))
    rng.shuffle(candidates); selected=[]; signatures=[()]*8
    for _ in range(W):
        pool=[x for x in candidates if x not in selected]
        if family=='uninformative':pool=[x for x in pool if len(set(x[1]))==1]
        if not pool:raise RuntimeError('not enough witness pairs')
        def gain(x):return len({s+(v,) for s,v in zip(signatures,x[1])})
        pick=max(pool,key=gain);selected.append(pick);signatures=[s+(v,) for s,v in zip(signatures,pick[1])]
    result=[]
    for j,(pair,sig) in enumerate(selected):
        certified=family in ('certified','uninformative') or family=='mixed' and j%2==0
        acc=1. if certified else rng.uniform(.60,.90)
        obs=sig[g['truth_mask']]
        if not certified and rng.random()>acc:obs=rng.choice([x for x in range(17) if x!=obs])
        result.append(dict(pair=pair,certified=certified,accuracy=acc,observed=obs))
    # Order randomized so that source index does not expose certification or utility.
    rng.shuffle(result);return result

def history():
    ban,seen,audit=p.historical();ban.update(prev.REF['graph_hashes']);ban.update(prev.REF['pilot_graph_hashes']);seen.update(prev.REF['evidence_fingerprints']);seen.update(prev.REF['pilot_evidence_fingerprints'])
    ban.update(REF['r5_exam_graph_hashes']);seen.update(REF['r5_exam_evidence_fingerprints']);ban.update(REF['pilot_graph_hashes']);seen.update(REF['pilot_evidence_fingerprints'])
    # Reconstruct R5 actual train/dev using its original pre-exam exclusions.
    b,s,_=p.historical();b.update(prev.REF['graph_hashes']);b.update(prev.REF['pilot_graph_hashes']);s.update(prev.REF['evidence_fingerprints']);s.update(prev.REF['pilot_evidence_fingerprints'])
    for seed,n,stress in ((1981351,384,False),(1981353,128,True)):
        cs=prev.cases_for(seed,n*3,s,prev.KNOWN,stress);prev.graphs_for(cs,seed+7,b,n,False)
    ban.update(b);seen.update(s);return ban,seen,audit

def split(ev,models,d,bs,seed,n,novel,ban,seen,oracle):
    cases=prev.cases_for(seed,n*3,seen,prev.HELD if novel else prev.KNOWN,novel)
    scores=p.public_scores(ev,cases,d);graphs=[];obs=[];jobs=[]
    for i in range(n):
        g=graph_for(cases[3*i:3*i+3],seed+7,ban,i,novel);family=FAMILIES[i%len(FAMILIES)];w=witnesses(g,family,random.Random(seed+100003+i));graphs.append(g);obs.append(w)
        jobs.append(g)
        for item in w:jobs.append(dict(g,start=item['pair'][0],goal=item['pair'][1]))
    pred,gold=p.solve(models,jobs,d,bs,oracle);out=[]
    for i,g in enumerate(graphs):
        offset=i*(W+1)*8; pp=pred[offset:offset+8];gg=gold[offset:offset+8];wp=[pred[offset+8*(j+1):offset+8*(j+2)] for j in range(W)];wg=[gold[offset+8*(j+1):offset+8*(j+2)] for j in range(W)]
        pri=scores[3*i:3*i+3];n0=[x['neural'][0] for x in pri];b0=[x['bayes'][0] for x in pri]
        out.append(dict(id=g['id'],family=FAMILIES[i%len(FAMILIES)],graph=g,evidence=[asdict(c) for c in cases[3*i:3*i+3]],neural=n0,bayes=b0,preds=pp,gold=gg,witness_predictions=wp,witness_gold=wg,witnesses=obs[i],expected=gg[g['truth_mask']]))
    return out,dict(seed=seed,n=n,novel=novel,solver_correct=sum(a==b for a,b in zip(pred,gold)),solver_total=len(gold))

def inject(row):
    # Evaluation harness only: forced wrong premise on a truth-sensitive bit.
    t=row['graph']['truth_mask'];candidates=[j for j in range(3) if row['gold'][t]!=row['gold'][t^(1<<j)]]
    if not candidates:return None
    j=candidates[0]; n=list(row['neural']);b=list(row['bayes']);bad=.995 if not (t>>j&1) else .005;n[j]=b[j]=bad
    return dict(row,neural=n,bayes=b,injected_bit=j)

def public(row):
    # No truth, hidden witness values, or teacher predictions in policy input.
    return dict(id=row['id'],n=row['neural'],b=row['bayes'],preds=row['preds'],wp=row['witness_predictions'],cards=[{k:w[k] for k in ('pair','certified','accuracy')} for w in row['witnesses']])

def feature(pub,observed):
    n=p.world_mass(pub['n']);b=p.world_mass(pub['b']);xs=[]
    for i in range(8):
        base=[math.log(max(n[i],1e-12))/10,math.log(max(b[i],1e-12))/10,*(float((i>>j)&1) for j in range(3))]
        fs=[]
        for j in range(W):
            v=pub['wp'][j][i];card=pub['cards'][j]
            if j not in observed:fs.append([0.]*7);continue
            o=observed[j];fs.append([1.,float(card['certified']),card['accuracy'],v/16,o/16,float(v==o),float(v==ABSTAIN)])
        xs.append((base,fs))
    return [x[0] for x in xs],[x[1] for x in xs]

class PremiseVerifier(nn.Module):
    def __init__(self):
        super().__init__();self.enc=nn.Sequential(nn.Linear(7,32),nn.SiLU(),nn.Linear(32,32),nn.SiLU());self.score=nn.Sequential(nn.Linear(69,48),nn.SiLU(),nn.Linear(48,1))
    def forward(self,prior,obs):
        h=self.enc(obs)*obs[...,0:1];return self.score(torch.cat((prior,h.sum(-2),h.amax(-2)),-1)).squeeze(-1)

def education(rows):
    a=[];b=[];t=[]
    for row in rows:
        for x in (row,inject(row)):
            if x is None:continue
            pub=public(x)
            for mask in range(1<<W):
                ob={j:x['witnesses'][j]['observed'] for j in range(W) if mask>>j&1};aa,bb=feature(pub,ob);a.append(aa);b.append(bb);t.append(x['graph']['truth_mask'])
    return torch.tensor(a),torch.tensor(b),torch.tensor(t)

def fit(train,dev,d,steps,seed):
    x,y,t=education(train);vx,vy,vt=education(dev);net=PremiseVerifier().to(d);opt=torch.optim.AdamW(net.parameters(),lr=.002);rng=torch.Generator().manual_seed(seed);best=None;logs=[]
    for step in range(1,steps+1):
        net.train();idx=torch.randint(len(t),(128,),generator=rng);opt.zero_grad(set_to_none=True);l=nn.functional.cross_entropy(net(x[idx].to(d),y[idx].to(d)),t[idx].to(d));l.backward();opt.step()
        if step%128==0 or step==steps:
            net.eval()
            with torch.no_grad():loss=sum(float(nn.functional.cross_entropy(net(vx[i:i+512].to(d),vy[i:i+512].to(d)),vt[i:i+512].to(d),reduction='sum')) for i in range(0,len(vt),512))/len(vt)
            logs.append(dict(step=step,dev_loss=loss));
            if best is None or loss<best[0]:best=(loss,copy.deepcopy(net.state_dict()),step)
    net.load_state_dict(best[1]);net.eval().requires_grad_(False);return net,dict(logs=logs,selected=best[2],train_states=len(t),dev_states=len(vt))

def allowed(pub,obs):
    # A missing/abstained solver prediction must not falsify a premise.
    return [i for i in range(8) if all(not pub['cards'][j]['certified'] or pub['wp'][j][i] in (v,ABSTAIN) for j,v in obs.items())]

def normalized(w):
    s=sum(w);return [v/s for v in w] if s>0 else [1/8]*8

def bayes(pub,obs):
    prior=[(x+y)/2 for x,y in zip(p.world_mass(pub['n']),p.world_mass(pub['b']))];out=[]
    for i,w in enumerate(prior):
        for j,v in obs.items():
            card=pub['cards'][j];pred=pub['wp'][j][i];a=card['accuracy'];w*=1 if pred==ABSTAIN else a if pred==v else (1-a)/16
        out.append(w)
    return normalized(out)

@torch.no_grad()
def neural(net,pub,obs,d):
    a,b=feature(pub,obs);return net(torch.tensor([a],device=d),torch.tensor([b],device=d)).softmax(-1)[0].cpu().tolist()

def consensus(pub,inds):
    v={pub['preds'][i] for i in inds};return next(iter(v)) if len(v)==1 and ABSTAIN not in v else ABSTAIN

def dist(pub,weights):
    ds=defaultdict(float)
    for v,w in zip(pub['preds'],weights):ds[v]+=w
    return dict(ds)

def choose(pub,obs,weights,logical=False):
    # Query consequence expected to reduce uncertainty about the target. For
    # certification-only gate prioritize certified observations, even if noisy
    # sources look persuasive. No unpurchased observed values are passed here.
    candidates=[j for j in range(W) if j not in obs];prior=p.entropy(dist(pub,weights))
    def gain(j):
        groups=defaultdict(list)
        for i,v in enumerate(pub['wp'][j]):groups[v].append(i)
        conditional=0.
        for ids in groups.values():
            mass=sum(weights[i] for i in ids)
            if mass:conditional+=mass*p.entropy(dist(pub,[weights[i]/mass if i in ids else 0. for i in range(8)]))
        return (int(pub['cards'][j]['certified']) if logical else 0, (prior-conditional)*pub['cards'][j]['accuracy'],-j)
    return max(candidates,key=gain) if candidates else None

def trajectory(row,arm,net,d,budget,threshold):
    pub=public(row);obs={};trace=[];initial=max(range(8),key=lambda i:p.world_mass(pub['n'])[i]);v=ABSTAIN
    for step in range(budget+1):
        inds=allowed(pub,obs) if arm not in ('prior','neural_soft') else list(range(8));weights=([1/8]*8 if arm=='logical' else bayes(pub,obs) if arm in ('bayesian','prior') else neural(net,pub,obs,d));
        if arm in ('logical','hybrid','neural','bayesian') and inds:
            masked=[w if i in inds else 0. for i,w in enumerate(weights)]
            weights=normalized(masked) if sum(masked)>0 else [float(i in inds)/len(inds) for i in range(8)]
        best=max(inds,key=lambda i:weights[i]) if inds else None;ds=dist(pub,weights);top=max(ds,key=lambda v:ds[v]);conf=ds[top];certain=consensus(pub,inds)
        # Contradictory certified evidence or solver uncertainty => abstain.
        if not inds:v=ABSTAIN
        elif arm in ('logical','hybrid'):v=certain
        else:v=certain if certain!=ABSTAIN else top if conf>=threshold else ABSTAIN
        trace.append(dict(observed=dict(obs),compatible=inds,top_world=best,top_answer=top,confidence=conf,answer=v,initial_rejected=initial not in inds))
        if v!=ABSTAIN or not inds or arm=='prior' or step==budget:break
        j=choose(pub,obs,weights,arm in ('logical','hybrid'));trace[-1]['query']=j
        obs[j]=row['witnesses'][j]['observed'] # environment reveal only after selection
    return dict(prediction=v,queries=len(obs),trace=trace,initial_world=initial,initial_answer=pub['preds'][initial])

def calibrate(rows,net,d):
    # Separate held-out Dev only; include both natural and injected priors.
    data=[x for row in rows for x in (row,inject(row)) if x is not None];result={}
    for arm in ('prior','bayesian','neural','neural_soft'):
        result[arm]={}
        # Thresholds change only early acceptance, never the query policy.
        paths=[trajectory(x,arm,net,d,W,1.01)['trace'] for x in data]
        for budget in BUDGETS:
            opts=[]
            for t in THRESHOLDS:
                ds=[]
                for path in paths:
                    prefix=path[:budget+1];v=ABSTAIN;cost=len(prefix)-1
                    for j,rec in enumerate(prefix):
                        if rec['answer']!=ABSTAIN:v=rec['answer'];cost=j;break
                        if rec['compatible'] and rec['top_answer']!=ABSTAIN and rec['confidence']>=t:v=rec['top_answer'];cost=j;break
                    ds.append((v,cost))
                wrong=sum(v not in (ABSTAIN,row['expected']) for (v,c),row in zip(ds,data));correct=sum(v==row['expected'] for (v,c),row in zip(ds,data))
                if not wrong:opts.append((correct,-sum(c for v,c in ds),t))
            result[arm][str(budget)]=max(opts)[2] if opts else 1.01
    return result

def evaluate(rows,net,d,thresholds):
    stats={m:{a:{str(b):Counter() for b in BUDGETS} for a in ARMS} for m in MODES};out=[]
    for row in rows:
        rec=dict(row,arms={});
        for mode,x in zip(MODES,(row,inject(row))):
            if x is None:continue
            rec['arms'][mode]={};truth=x['graph']['truth_mask'];expected=x['expected']
            for arm in ARMS:
                rec['arms'][mode][arm]={}
                for b in BUDGETS:
                    t=thresholds.get(arm,{}).get(str(b),1.01);z=trajectory(x,arm,net,d,b,t);v=z['prediction'];last=z['trace'][-1];s=stats[mode][arm][str(b)];s['total']+=1;s['correct']+=v==expected;s['wrong']+=v not in (ABSTAIN,expected);s['abstain']+=v==ABSTAIN;s['queries']+=z['queries'];s['budget_violations']+=z['queries']>b;s['true_world_excluded']+=truth not in last['compatible'];s['wrong_initial']+=z['initial_answer'] not in (ABSTAIN,expected);s['wrong_to_right']+=z['initial_answer'] not in (ABSTAIN,expected) and v==expected;s['right_to_wrong']+=z['initial_answer']==expected and v not in (ABSTAIN,expected);s['premise_rejected']+=last['initial_rejected'];s['false_rejection']+=z['initial_world']==truth and last['initial_rejected'];s['uninformative_wrong']+=x['family']=='uninformative' and v not in (ABSTAIN,expected);s['true_world_identified']+=last['compatible']==[truth];s['map_correct']+=last['top_world']==truth;
                    if mode=='injected':s['injected_bit_recovered']+=bool(last['compatible']) and all((i>>x['injected_bit']&1)==(truth>>x['injected_bit']&1) for i in last['compatible']);
                    rec['arms'][mode][arm][str(b)]=z
        out.append(rec)
    return stats,out

def family_report(rows):
    result={}
    for family in FAMILIES:
        result[family]={}
        for mode in MODES:
            rr=[x for x in rows if x['family']==family and mode in x['arms']];result[family][mode]={}
            for arm in ARMS:
                vs=[(x['arms'][mode][arm]['4'],x['expected']) for x in rr];result[family][mode][arm]=dict(total=len(vs),correct=sum(z['prediction']==g for z,g in vs),wrong=sum(z['prediction'] not in (ABSTAIN,g) for z,g in vs),abstain=sum(z['prediction']==ABSTAIN for z,g in vs),queries=sum(z['queries'] for z,g in vs))
    return result

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-012R6'));ap.add_argument('--checkpoints',type=Path,default=Path('runs'));ap.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');ap.add_argument('--eval-batch',type=int,default=16);ap.add_argument('--steps',type=int,default=768);ap.add_argument('--small',action='store_true');ap.add_argument('--oracle-worlds',action='store_true');ap.add_argument('--audit-only',action='store_true');ap.add_argument('--pilot',action='store_true');a=ap.parse_args(argv)
    if min(a.steps,a.eval_batch)<1:ap.error('invalid steps/batch')
    if a.oracle_worlds and not a.small:ap.error('oracle requires --small')
    if a.pilot and not (a.small and a.oracle_worlds):ap.error('pilot requires --small --oracle-worlds')
    d=device_for(a.device);setup(726219,d);net=PremiseVerifier().to(d)
    if a.audit_only:print('AUDIT',sum(x.numel() for x in net.parameters()),net(torch.zeros(2,8,5,device=d),torch.zeros(2,8,W,7,device=d)).shape);return
    ev=r.EvidenceNet().to(d);hashes={};ep=a.checkpoints/'NEXUS-012R3/candidate.pt'
    if not a.small:
        h=file_hash(ep)
        if h!=prev.REF['checkpoint_sha']:raise ValueError('R3 candidate hash mismatch')
        ev.load_state_dict(load(ep)['model']);hashes['evidence']=h
    else:
        aux=set();rr=r.dataset(77291,512,aux);dd=r.dataset(77292,128,aux);r.train(ev,rr,dd,d,128,77291)
    ev.eval().requires_grad_(False);models=None
    if not a.oracle_worlds:models,hh,_=r.r9.load_models(a,d);hashes.update(hh)
    ban,seen,ha=(set(),set(),[]) if a.small else history();hc=len(ban);ec=len(seen);print('HISTORY',hc,ec,flush=True)
    root=a.run;root.mkdir(parents=True,exist_ok=False);start=time.perf_counter();r.prev.prev.base.reset_mem(d)
    offset=8000000 if a.pilot else 9000000 if a.small else 0
    train,ti=split(ev,models,d,a.eval_batch,726219+offset,192 if not a.small else 64 if a.pilot else 12,False,ban,seen,a.oracle_worlds);print('TRAIN',ti,flush=True)
    dev,di=split(ev,models,d,a.eval_batch,726223+offset,64 if not a.small else 24 if a.pilot else 8,True,ban,seen,a.oracle_worlds);print('DEV',di,flush=True)
    net,training=fit(train,dev,d,a.steps,726219);save(root/'premise_verifier.pt',dict(model=net.state_dict(),training=training));write_json(root/'training.json',dict(train=ti,dev=di,**training));thresholds=calibrate(dev,net,d);write_json(root/'calibration.json',thresholds);summary=dict(exams=[])
    for i in range(2):
        rows,info=split(ev,models,d,a.eval_batch,826229+offset+100003*i,128 if not a.small else 32 if a.pilot else 8,bool(i),ban,seen,a.oracle_worlds);stats,out=evaluate(rows,net,d,thresholds);r.r9.jsonl(root/f'exam_{i+1}.jsonl',out)
        x=stats['injected'][PRIMARY]['4'];base=stats['injected']['prior']['4'];l=stats['injected']['logical']['4'];n=stats['natural'][PRIMARY]['4'];checks=dict(solver_accuracy=info['solver_correct']>=.99*info['solver_total'],zero_wrong=all(s['wrong']==0 and s['true_world_excluded']==0 and s['false_rejection']==0 and s['budget_violations']==0 for m in MODES for s in stats[m][PRIMARY].values()),coverage=n['correct']>=.25*n['total'],injected_recovery=x['wrong_initial']>0 and x['wrong_to_right']>=.25*x['wrong_initial'],gain_over_prior=x['correct']>base['correct']);advantage=x['correct']>=l['correct'] and x['wrong']<=l['wrong'] and x['queries']<l['queries'];summary['exams'].append(dict(**info,metrics=stats,families=family_report(out),checks=checks,pass_all=all(checks.values()),neural_efficiency_advantage=advantage));print('EXAM',i+1,'HYBRID',n,x,'LOGICAL',l,'CHECKS',checks,flush=True)
    for k,h in hashes.items():
        path=ep if k=='evidence' else a.checkpoints/r.r9.CHECKPOINTS[k]
        if file_hash(path)!=h:raise RuntimeError('checkpoint changed')
    sources={f.relative_to(ROOT).as_posix():file_hash(f) for f in itertools.chain(ROOT.glob('*.py'),ROOT.glob('*.json'),(ROOT/'nexus').rglob('*.py'),(ROOT/'tests').rglob('*.py')) if f.is_file()};write_json(root/'manifest.json',dict(sources=sources,checkpoints=hashes,history_audit=ha,historical_graphs=hc,historical_evidence=ec,device=str(d),small=a.small,oracle_worlds=a.oracle_worlds,primary=PRIMARY,params=sum(x.numel() for x in net.parameters()),steps=a.steps,budgets=BUDGETS))
    summary.update(pass_all=not a.small and not a.oracle_worlds and len(hashes)==5 and all(e['pass_all'] for e in summary['exams']),advantage_demonstrated=not a.small and not a.oracle_worlds and all(e['pass_all'] and e['neural_efficiency_advantage'] for e in summary['exams']),seconds=time.perf_counter()-start,memory=r.prev.prev.base.mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():
            if f.is_file():z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('REPORT',report,'PASS',summary['pass_all'],'ADVANTAGE',summary['advantage_demonstrated'],flush=True)
if __name__=='__main__':main()
