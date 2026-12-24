"""NEXUS-018: read-only native R6 trace/cartography; no model training or parser."""
import argparse, json, random, time, zipfile
from collections import defaultdict
from pathlib import Path
from dataclasses import asdict
import torch
import nexus005r6 as r6
from nexus.checkpoint import load, file_hash

ROOT=Path(__file__).resolve().parent

def write(path, obj):
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')

def token(i):
    return chr(i) if 32<=i<127 else f'<token:{i}>'

def summary_logits(x):
    p=x.float().softmax(-1); v,i=p.topk(min(5,p.numel()))
    return dict(token=token(int(i[0])),token_id=int(i[0]),prob=float(v[0]),top=[dict(token=token(int(k)),p=float(q)) for k,q in zip(i,v)])

@torch.no_grad()
def trace(m, q, d, arm='soft_corrupt', mode='clean', donor=None, channels=None):
    """Instrument original rollout; intervention only at first coarse read."""
    assert type(q) is r6.Input
    rb, rd=m.run_blocks,m.read
    acts={}; reads=[]; n=0
    def blocks(x,lo,hi):
        y=rb(x,lo,hi); key=f'{lo}_{hi}'
        acts.setdefault(key,[]).append(y[:,-1].detach().cpu().clone())
        return y
    def read(qv,e,mask,uniform=False):
        nonlocal n
        v,w=rd(qv,e,mask,uniform); raw=v.detach().cpu().clone(); alt=None
        if n==0 and mode!='clean':
            # Select an alternative to the model's highest-weight slot, not the gold slot.
            if e.shape[1]<2: raise ValueError('need two slots')
            alt=int(w[0].masked_fill(~mask[0],float('-inf')).topk(2).indices[1])
            v=e[:,alt].clone()
            if mode=='patch':
                ids=channels if channels is not None else list(range(v.shape[-1]))
                v[:,ids]=donor.to(v.device)[:,ids]
        reads.append(dict(weights=w[0].detach().cpu().tolist(),raw=raw,used=v.detach().cpu().clone(),query=qv.detach().cpu().clone(),replacement_slot=alt))
        n+=1
        return v,w
    m.run_blocks=blocks; m.read=read
    try: final,stack=r6.rollout(m,[q],d,arm)
    finally: del m.run_blocks; del m.read
    return dict(final=final[0].cpu(),stack=stack[0].cpu(),reads=reads,acts=acts)

def decoded(t,q):
    hops=[]
    for i,logits in enumerate(t['stack']):
        items=[]
        for phase,r in zip(('coarse','fine'),t['reads'][2*i:2*i+2]):
            ranked=sorted(range(len(q.edges)),key=lambda j:r['weights'][j],reverse=True)
            items.append(dict(phase=phase,top_slots=[dict(edge=list(q.edges[j]),weight=r['weights'][j]) for j in ranked[:3]],replacement_slot=r['replacement_slot']))
        hops.append(dict(hop=i+1,reads=items,output=summary_logits(logits)))
    return dict(hops=hops,final=summary_logits(t['final']))

def render(q,t):
    lines=[f'Given: '+ '; '.join(f'{a} -> {b}' for a,b in q.edges),f'Query: start {q.query}; {q.direction}; {q.hops} step(s).']
    for h in decoded(t,q)['hops']:
        c,f=h['reads']; a,b=c['top_slots'][0],f['top_slots'][0]; out=h['output']
        lines.append(f"Step {h['hop']}: highest coarse read weight: {' -> '.join(a['edge'])} ({a['weight']:.3f}); highest fine read weight: {' -> '.join(b['edge'])} ({b['weight']:.3f}); native output: {out['token']} (softmax {out['prob']:.3f}).")
    lines.append('Final native output: '+summary_logits(t['final'])['token'])
    return '\n'.join(lines)

def correct(t,g): return int(t['final'].argmax())==ord(g.trace[-1])
def path_correct(t,g): return t['stack'].argmax(-1).tolist()==list(map(ord,g.trace))

def metrics(rows):
    return dict(n=len(rows),final_correct=sum(x['correct'] for x in rows),path_correct=sum(x['path_correct'] for x in rows))

def vecs(t):
    # First hop only: comparable across variable-length trajectories.
    return {'coarse_query':t['reads'][0]['query'][0], 'coarse_read':t['reads'][0]['used'][0], 'refined_query':t['reads'][1]['query'][0], 'fine_read':t['reads'][1]['used'][0], 'output_hidden':t['acts']['4_8'][0][0]}

def centroid_report(dis,con):
    # Diagnostic only, uses discovery gold labels; never participates in inference.
    ans={}
    for stage in dis[0][0]:
        classes=sorted({y for _,y in dis}); means=torch.stack([torch.stack([x[stage] for x,y in dis if y==c]).mean(0) for c in classes]); means=torch.nn.functional.normalize(means,dim=-1)
        q=torch.nn.functional.normalize(torch.stack([x[stage] for x,y in con]),dim=-1); pred=[classes[i] for i in (q@means.T).argmax(-1).tolist()]; y=[y for _,y in con]
        ans[stage]=dict(n=len(y),correct=sum(a==b for a,b in zip(pred,y)),unseen_label_count=sum(a not in classes for a in y),classes=classes,majority_baseline=max(sum(a==c for a in y) for c in set(y)))
    return ans

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',default='cuda',choices=['cpu','cuda','auto']);p.add_argument('--checkpoint',type=Path,default=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt');p.add_argument('--groups',type=int,default=2);p.add_argument('--seed',type=int,default=180077);p.add_argument('--channels',type=int,default=16);p.add_argument('--controls',type=int,default=4);p.add_argument('--console',action='store_true');p.add_argument('--smoke',action='store_true');a=p.parse_args(); assert 2<=a.groups<=12 and 1<=a.channels<=64 and 1<=a.controls<=8
    d=r6.device_for(a.device);r6.setup(a.seed,d,threads=2);rng=random.Random(a.seed); before=None
    if a.smoke:
        m=r6.r3.HLR(r6.config(True)).to(d).eval();ban=set();arm='soft_corrupt'
    else:
        before=file_hash(a.checkpoint);cp=load(a.checkpoint);arm=cp['arm'];assert arm in ('soft_corrupt','soft_deep','soft_final'),arm
        m=r6.r3.HLR(r6.GrowthConfig(**cp['config'])).to(d).eval();m.load_state_dict(cp['model'],strict=True);del cp
        # Reconstruct the historical R6 split using R7's existing integrity protocol.
        import nexus005r7 as r7
        ban=r7.historical()
        if a.checkpoint.resolve()==(ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt').resolve():
            assert before==r7.REF['checkpoint_sha256'],'original R6 checkpoint hash mismatch'
    m.requires_grad_(False); width=m.config.width; k=min(a.channels,width); start=time.time_ns();root=ROOT/'runs'/f'NEXUS-018-R6-CARTOGRAPHY-{start}';root.mkdir(parents=True,exist_ok=False)
    cases=r6.dataset(a.seed,'exam',a.groups,ban); groups=sorted({g.group for g in cases});rng.shuffle(groups);disc=set(groups[:len(groups)//2]); print(f'{len(cases)} cases, {len(disc)} discovery groups; native arm {arm}',flush=True)
    rows=[]; dis=[]; con=[]; diffs=[]; cache=[]; parity=0; full_parity=0; texts=[]
    for i,g in enumerate(cases):
        q=r6.public(g); orig,_=r6.rollout(m,[q],d,arm); t=trace(m,q,d,arm); c=trace(m,q,d,arm,'corrupt'); full=trace(m,q,d,arm,'patch',t['reads'][0]['used']); assert torch.allclose(orig[0].cpu(),t['final'],atol=2e-5,rtol=2e-5),'instrumentation parity';parity+=1
        assert torch.allclose(full['stack'],t['stack'],atol=2e-5,rtol=2e-5),'full patch parity';full_parity+=1
        row=dict(id=i,group=g.group,split='discovery' if g.group in disc else 'confirmation',public=asdict(q),gold_trace=list(g.trace),clean=decoded(t,q),corrupt=decoded(c,q),correct=correct(t,g),path_correct=path_correct(t,g),corrupt_correct=correct(c,g),corrupt_path_correct=path_correct(c,g));rows.append(row)
        feat=vecs(t)
        if g.group in disc:
            dis.append((feat,g.trace[0]));
            if correct(t,g) and not correct(c,g): diffs.append((t['reads'][0]['used']-c['reads'][0]['used']).abs()[0])
        else:
            con.append((feat,g.trace[0]));cache.append((g,t['reads'][0]['used'],row))
        if i<6:
            s=render(q,t);texts.append(s);print(s+'\n',flush=True)
        if (i+1)%16==0:print(f'TRACE {i+1}/{len(cases)}',flush=True)
    cmap=centroid_report(dis,con); selected=torch.stack(diffs).mean(0).topk(k).indices.tolist() if diffs else [];random_sets=[rng.sample(range(width),k) for _ in range(a.controls)] if selected else []; interventions=[]
    for g,donor,row in cache:
        if not selected:break
        q=r6.public(g); t=trace(m,q,d,arm,'patch',donor,selected); controls=[trace(m,q,d,arm,'patch',donor,s) for s in random_sets]; interventions.append(dict(id=row['id'],clean=row['correct'],corrupt=row['corrupt_correct'],selected=correct(t,g),random=[correct(c,g) for c in controls]))
    def int_summary():
        if not interventions:return dict(status='insufficient discovery errors',discovery_harmful=len(diffs))
        harmed=[x for x in interventions if x['clean'] and not x['corrupt']]; return dict(status='measured',n=len(interventions),discovery_harmful=len(diffs),confirmation_harmed=len(harmed),selected_recovered=sum(x['selected'] for x in harmed),random_recovered=[sum(x['random'][i] for x in harmed) for i in range(len(random_sets))],selected_net=sum(x['selected']-x['corrupt'] for x in interventions),random_net=[sum(x['random'][i]-x['corrupt'] for x in interventions) for i in range(len(random_sets))])
    interactive=[]
    if a.console:
        print('Structured R6 trace console (NOT free natural-language understanding). Enter edges A>B B>C; start A; direction forward; hops 2. quit to finish.')
        while True:
            try:s=input('edges> ').strip()
            except (EOFError,KeyboardInterrupt):break
            if s.lower()=='quit':break
            try:
                es=tuple(tuple(x.split('>')) for x in s.split());sy=set(r6.r5.SYMBOLS);assert 2<=len(es)<=12 and all(len(e)==2 and set(e)<=sy for e in es);q0=input('start> ').strip();direction=input('direction (forward/inverse)> ').strip();h=int(input('hops> '));assert q0 in sy and direction in ('forward','inverse') and 1<=h<=6
                q=r6.Input('interactive',es,q0,direction,h,'base');t=trace(m,q,d,arm);s=render(q,t);print(s);interactive.append(dict(public=asdict(q),trace=decoded(t,q),text=s))
            except (ValueError,AssertionError) as e:print('Invalid structured input:',e)
            except (EOFError,KeyboardInterrupt):break
    after=file_hash(a.checkpoint) if before else None;assert before==after
    report=dict(experiment='NEXUS-018-R6-CARTOGRAPHY',smoke=a.smoke,arm=arm,checkpoint=str(a.checkpoint),checkpoint_sha256_before=before,checkpoint_sha256_after=after,parameters_updated=0,parity=parity,full_patch_parity=full_parity,clean=metrics(rows),corrupt_final_correct=sum(x['corrupt_correct'] for x in rows),corrupt_path_correct=sum(x['corrupt_path_correct'] for x in rows),probe=cmap,interventions=int_summary(),limitations=['Structured native R6 only; public hop count and direction; no natural language input or general cognition claim.','Text renderer reports real observables, not a learned decoder or faithful explanation of all internal computations.','Attention is descriptive, not proof of causal attribution. Softmax scores not calibrated.','Centroid diagnostic predicts first hop labels on separate groups; no claim of general semantic concepts.','Channel ranking is descriptive, selection uses discovery only; matched random controls on confirmation; no significance claim.','Corruption is first coarse read replacement by second-ranked slot; not autonomous recovery.'])
    write(root/'summary.json',report);write(root/'traces.json',rows);write(root/'cartography.json',dict(probes=cmap,selected_channels=selected,random_channels=random_sets,interventions=interventions));write(root/'interactive.json',interactive);(root/'examples.txt').write_text('\n\n'.join(texts),encoding='utf-8');zpath=root.parent/f'NEXUS-018-R6-CARTOGRAPHY_report_{start}.zip'
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for f in root.iterdir():z.write(f,f.name)
        z.write(Path(__file__),'source/nexus018.py')
    print(json.dumps(report,indent=2));print('REPORT',zpath,flush=True)
if __name__=='__main__':main()
