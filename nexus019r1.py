"""NEXUS-019R1: read-only factorial cartography of native R6 relation memory.
No language interface, learned parser, model training, or symbolic solver.
Study activations are used for arithmetic composition; exact targets are evaluation-only.
"""
from __future__ import annotations
import argparse, hashlib, json, random, time, zipfile
from pathlib import Path
from collections import defaultdict
import torch
import nexus005r6 as r6
from nexus.checkpoint import load, file_hash

ROOT=Path(__file__).resolve().parent
SYMS='ABCDEFGHIJKLMNOP'
SEED=190191
ARMS=('base','exact','last_add','last_rectangle','block1_add','block1_rectangle','wrong_role_control')

def dump(p,x): p.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def token(x): return chr(x) if 32<=x<127 else f'<{x}>'
def native(edges,q,di,h=2): return r6.Input('019R1',tuple(edges),q,di,h,'base')
def features(p):
    a,b=p; return [1.]+[float(a==s) for s in SYMS]+[float(b==s) for s in SYMS]

def manifest(seed):
    rng=random.Random(seed); perm=list(SYMS);rng.shuffle(perm)
    hold=[(a,perm[(i+k)%16]) for i,a in enumerate(perm) for k in (1,5,9)]
    study=[(a,b) for a in SYMS for b in SYMS if a!=b and (a,b) not in set(hold)]
    st=set(study); cases=[]; donors={}
    for i,(a,b) in enumerate(hold):
        opts=[(u,v) for u in SYMS for v in SYMS if len({a,b,u,v})==4 and {(a,v),(u,b),(u,v)}<=st]
        u,v=rng.choice(opts); donors[(a,b)]=(u,v)
        w,x,y,z=rng.sample([s for s in SYMS if s not in (a,b,u,v)],4)
        for kind,di,base,q,other,expected in (
            ('destination','forward',(a,v),a,(b,w),(b,w)),
            ('source','inverse',(u,b),b,(w,a),(a,w)),
            ('joint_forward','forward',(u,v),a,(b,w),(b,w)),
            ('joint_inverse','inverse',(u,v),b,(w,a),(a,w))):
            # Two genuine paths for single-role edits, and separate distractors.
            extra=(v,x) if di=='forward' else (x,u)
            es=[base,other,extra,(y,z)];ts=[(a,b),other,extra,(y,z)]
            slot=i%4;es[0],es[slot]=es[slot],es[0];ts[0],ts[slot]=ts[slot],ts[0]
            cases.append(dict(id=f'{i:02d}:{kind}',kind=kind,target=(a,b),donors=(u,v),base_edges=es,target_edges=ts,slot=slot,query=q,direction=di,hops=2,expected=expected))
    assert len(hold)==48 and len(study)==192 and not st&set(hold)
    assert all(len(set(c['expected']))==2 for c in cases)
    return study,hold,donors,cases

@torch.no_grad()
def encode(m,pairs,d,bs):
    """Use actual R6 relation-token construction, no independent encoder."""
    out=defaultdict(list)
    for i in range(0,len(pairs),bs):
        pp=pairs[i:i+bs]; rows=[native([p],p[0],'forward',1) for p in pp]
        x,_=r6.r4.pack(rows,d); z=m.embed(x[:,0]); h=m.run_blocks(z,0,1); y=m.run_blocks(h,1,2)
        out['embed'].append(z.cpu());out['block1'].append(h.cpu());out['last'].append(y[:,-1].cpu())
    return {k:dict(zip(pairs,torch.cat(v))) for k,v in out.items()}

def fit_additive(bank,study,hold):
    # Fixed least-squares diagnostic, not a learned HRL module. No target vectors.
    x=torch.tensor([features(p) for p in study],dtype=torch.float64)
    xt=torch.tensor([features(p) for p in hold],dtype=torch.float64)
    y=torch.stack([bank[p] for p in study]); shape=y.shape[1:]
    beta=torch.linalg.pinv(x)@y.reshape(len(study),-1).double()
    return dict(zip(hold,(xt@beta).float().reshape(len(hold),*shape))),int(torch.linalg.matrix_rank(x))

def rectangles(bank,hold,donors):
    out={}
    for a,b in hold:
        u,v=donors[(a,b)];out[a,b]=bank[a,v]+bank[u,b]-bank[u,v]
    return out

def geom(pred,target,base):
    p=pred.flatten().double();t=target.flatten().double();b=base.flatten().double()
    return dict(cosine=float(torch.nn.functional.cosine_similarity(p[None],t[None]).item()),rmse=float((p-t).square().mean().sqrt()),relative_to_base=float((p-t).norm()/(b-t).norm().clamp_min(1e-12)))

@torch.no_grad()
def to_last(m,bank,hold,d,bs):
    vals=[]
    for i in range(0,len(hold),bs):
        vals.append(m.run_blocks(torch.stack([bank[p] for p in hold[i:i+bs]]).to(d),1,2)[:,-1].cpu())
    return dict(zip(hold,torch.cat(vals)))

@torch.no_grad()
def rollout(m,rows,d,arm,patch=None,slots=None):
    if patch is None:return r6.rollout(m,rows,d,arm)[1].cpu()
    orig=m.run_blocks; calls=0
    def hooked(x,lo,hi):
        nonlocal calls
        z=orig(x,lo,hi)
        if calls==0:
            if (lo,hi)!=(0,2) or z.shape[0]%len(rows): raise RuntimeError('R6 memory hook mismatch')
            n=z.shape[0]//len(rows)
            if n!=max(len(r.edges) for r in rows):raise RuntimeError('R6 relation slot mismatch')
            z=z.clone(); idx=torch.arange(len(rows),device=z.device)*n+torch.tensor(slots,device=z.device)
            z[idx,-1]=patch.to(device=z.device,dtype=z.dtype)
        calls+=1;return z
    if 'run_blocks' in m.__dict__:raise RuntimeError('Unexpected existing instance hook')
    m.run_blocks=hooked
    try: result=r6.rollout(m,rows,d,arm)[1].cpu()
    finally:del m.run_blocks
    if calls!=1+3*max(r.hops for r in rows):raise RuntimeError(f'Unexpected R6 block calls: {calls}')
    return result

def compare(logits,oracle,expected,base):
    pred=logits.argmax(-1).tolist(); op=oracle.argmax(-1).tolist(); bp=base.argmax(-1).tolist(); gold=list(map(ord,expected))
    return dict(trace=[token(x) for x in pred],correct=pred==gold,final_correct=pred[-1]==gold[-1],matches_oracle=pred==op,logit_parity=bool(torch.allclose(logits,oracle,atol=5e-5,rtol=5e-5)),max_logit_error=float((logits-oracle).abs().max()),changed_from_base=pred!=bp,oracle_correct=op==gold,base_correct=bp==gold,informative=op==gold and bp!=gold)

def summarize(rows):
    groups={'all':rows,**{k:[r for r in rows if r['kind']==k] for k in sorted({r['kind'] for r in rows})}}
    out={}
    for k,rr in groups.items():
        out[k]={}
        for arm in ('oracle',*ARMS):
            v=[r['results'][arm] for r in rr]; informative=[r for r in v if r['informative']]
            out[k][arm]=dict(total=len(v),correct=sum(r['correct'] for r in v),matches_oracle=sum(r['matches_oracle'] for r in v),logit_parity=sum(r['logit_parity'] for r in v),informative_total=len(informative),informative_success=sum(r['correct'] for r in informative),mean_max_logit_error=sum(r['max_logit_error'] for r in v)/max(1,len(v)))
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=('auto','cuda','cpu'),default='cuda');p.add_argument('--checkpoint',type=Path,default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt');p.add_argument('--batch',type=int,default=8);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--smoke',action='store_true',help='random tiny model; tests wiring only');a=p.parse_args()
    if not 1<=a.batch<=32:p.error('batch must be 1..32')
    d=r6.device_for(a.device);r6.setup(a.seed,d,threads=2)
    study,hold,donors,cases=manifest(a.seed)
    if a.smoke:cases=cases[:8]
    tag=time.time_ns(); root=ROOT/'runs'/f'NEXUS-019R1-COMPOSITIONAL-CARTOGRAPHY-{tag}';root.mkdir(parents=True,exist_ok=False)
    dump(root/'manifest.json',dict(seed=a.seed,study=study,heldout=hold,cases=cases,donors=[dict(target=k,base=v) for k,v in donors.items()],arms=ARMS))
    before=None;error=None;results=[];geometry=[];summary={}
    try:
        if a.smoke:m=r6.r3.HLR(r6.config(True)).to(d);arm='soft_corrupt'
        else:
            before=file_hash(a.checkpoint);cp=load(a.checkpoint);arm=cp['arm']
            if arm not in ('soft_corrupt','soft_deep','soft_final'):raise ValueError('Not a soft-feedback R6 checkpoint')
            if a.checkpoint.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():
                import nexus005r7 as r7
                if before!=r7.REF['checkpoint_sha256']:raise ValueError('Native R6 checkpoint hash mismatch')
            m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(d);m.load_state_dict(cp['model'],strict=True);del cp
        m.eval().requires_grad_(False)
        # Hash all in-memory weights as well as file, without saving changes.
        def model_hash():
            h=hashlib.sha256()
            for k,v in m.state_dict().items():h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
            return h.hexdigest()
        mh=model_hash();print(f'R6 {arm}; {d}; study={len(study)} heldout={len(hold)}; frozen; smoke={a.smoke}',flush=True)
        bank=encode(m,study,d,a.batch);maps={};ranks={}
        for stage in ('embed','block1','last'):
            aa,rank=fit_additive(bank[stage],study,hold);rr=rectangles(bank[stage],hold,donors);maps[stage]={'add':aa,'rectangle':rr};ranks[stage]=rank
        # All synthetic vectors produced before ever encoding held-out targets.
        patch={f'last_{k}':v for k,v in maps['last'].items()}
        patch.update({f'block1_{k}':to_last(m,v,hold,d,a.batch) for k,v in maps['block1'].items()})
        # A diagnostic positive control: embedding is already position-factorized.
        embed_composed=maps['embed']['rectangle'];
        for i in range(0,len(hold),a.batch):
            pp=hold[i:i+a.batch];z=m.run_blocks(torch.stack([embed_composed[p] for p in pp]).to(d),0,2)[:,-1].detach().cpu()
            for p0,v in zip(pp,z):patch.setdefault('embed_rectangle',{})[p0]=v
        # Reverse the two roles. Reverse pairs are all in study by construction.
        wrong={(a0,b0):bank['last'][b0,a0] for a0,b0 in hold}
        patch['wrong_role_control']=wrong
        target=encode(m,hold,d,a.batch)
        for p0 in hold:
            base=donors[p0]; row={'target':p0,'donors':base,'stages':{},'last_behavior_input':{}}
            for stage in maps:
                row['stages'][stage]={k:geom(v[p0],target[stage][p0],bank[stage][base]) for k,v in maps[stage].items()}
            row['last_behavior_input']={k:geom(v[p0],target['last'][p0],bank['last'][base]) for k,v in patch.items()}
            geometry.append(row)
        dump(root/'geometry.json',geometry)
        print('Geometry: mean relative error to unedited donor (lower is better)',flush=True)
        for k in patch:print(k,round(sum(r['last_behavior_input'][k]['relative_to_base'] for r in geometry)/len(geometry),4),flush=True)
        for i in range(0,len(cases),a.batch):
            cc=cases[i:i+a.batch];br=[native(c['base_edges'],c['query'],c['direction'],c['hops']) for c in cc]; tr=[native(c['target_edges'],c['query'],c['direction'],c['hops']) for c in cc]
            bl=rollout(m,br,d,arm); oracle=rollout(m,tr,d,arm); slots=[c['slot'] for c in cc]; ps={'base':bl,'oracle':oracle}
            for name in ARMS[1:]:
                vals=target['last'] if name=='exact' else patch[name]
                ps[name]=rollout(m,br,d,arm,torch.stack([vals[tuple(c['target'])] for c in cc]),slots)
            # Trivial embedding positive control is diagnostic only; not a latent discovery.
            ps['embed_rectangle']=rollout(m,br,d,arm,torch.stack([patch['embed_rectangle'][tuple(c['target'])] for c in cc]),slots)
            for j,c in enumerate(cc):
                row=dict(c,results={k:compare(v[j],oracle[j],c['expected'],bl[j]) for k,v in ps.items()});results.append(row)
                if i==0:print(c['id'],'expected', ''.join(c['expected']),{k:''.join(v['trace']) for k,v in row['results'].items()},flush=True)
            if (i//a.batch)%4==0 or i+len(cc)==len(cases):print(f'Native causal tests {i+len(cc)}/{len(cases)}',flush=True)
        stats=summarize(results);s=stats['all'];n=len(results);inf=s['oracle']['informative_total']
        emb=sum(r['results']['embed_rectangle']['correct'] for r in results)
        # Gate fixed before observation; exact patch must match native logits.
        controls=(s['oracle']['correct']>=.9*n and s['exact']['logit_parity']==n and inf>=n//2)
        # Exploratory gates per arm, no automatic promotion / multiple-comparison claim.
        passing=[k for k in ('last_add','last_rectangle','block1_add','block1_rectangle') if controls and s[k]['correct']>=.85*n and s[k]['informative_success']>=.8*inf and s[k]['correct']>=s['wrong_role_control']['correct']+.2*n and all(stats[g][k]['correct']>=.75*stats[g][k]['total'] for g in stats if g!='all')]
        mh2=model_hash();after=file_hash(a.checkpoint) if before else None
        status='SMOKE_ONLY' if a.smoke else 'CONTROL_FAILURE' if not controls else 'COMPOSITIONAL_TRANSFER' if passing else 'NO_GATE_PASS'
        if mh!=mh2 or before!=after:status='INTEGRITY_FAILURE'
        summary=dict(status=status,arm=arm,device=str(d),smoke=a.smoke,study=len(study),holdout=len(hold),behavior_cases=n,metrics=stats,passing_arms=passing,control_gate=controls,embedding_control_correct=emb,fit_rank=ranks,checkpoint_before=before,checkpoint_after=after,model_hash_before=mh,model_hash_after=mh2,parameters_modified=0,limitations=['Holdout relative to cartography, not historical R6 training.','Only directed native relation roles A-P; no natural language.','Linear additive diagnostic and donor arithmetic; no new model module.','Block1 interventions reconstruct the whole token-state sequence then run native block 2. Last interventions replace only the relation memory vector.','Exact target used solely for control and evaluation. Embedding control is trivial position-factorized composition, not a semantic discovery.','Wrong-role control uses the reversed relation, which is in study. Single-role baselines have a valid competing two-hop path; joint-edit baselines lack a supported first step.','No claim that latent coordinates are independent or human-readable, or that all HRL competencies are tested.'])
    except BaseException as e:
        error=f'{type(e).__name__}: {e}';summary.update(status='ERROR',error=error);raise
    finally:
        dump(root/'causal_results.json',results);dump(root/'summary.json',summary)
        zpath=root.parent/f'NEXUS-019R1-COMPOSITIONAL-CARTOGRAPHY_report_{tag}.zip'
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(root.iterdir()):z.write(f,f.name)
            z.write(Path(__file__),'source/nexus019r1.py')
        print('SUMMARY',summary.get('status'),flush=True)
        for k,v in summary.get('metrics',{}).get('all',{}).items():print(k, v['correct'],'/',v['total'],'informative',v['informative_success'],'/',v['informative_total'],flush=True)
        print('REPORT',zpath,flush=True)
    if summary.get('status')=='INTEGRITY_FAILURE':raise RuntimeError('Integrity failure')
if __name__=='__main__':main()
