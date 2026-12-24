"""Disposable CPU/GPU probe on historical R4 records. No model checkpoints output.
Uses historical Exam as split Train/Probe, intentionally not fresh evaluation.
Never feeds results or weights to main experiment. Real recorded neural graph evidence.
"""
import argparse, copy, json, time, zipfile
from pathlib import Path
import torch
import nexus013dar8r1 as h
m,cart=h.m,h.cart
from nexus.checkpoint import write_json,file_hash

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--out',type=Path,required=True);p.add_argument('--steps',type=int,default=32);p.add_argument('--device',choices=('cpu','cuda'),default='cpu');a=p.parse_args();assert 2<=a.steps<=128
    d=m.device_for(a.device);m.setup(138102,d,threads=2);start=time.perf_counter()
    def path(tag):
        q=sorted(a.reports.rglob(tag+'_report_*.zip'))
        if len(q)!=1:raise ValueError('need exactly one historical report: '+tag)
        return q[0]
    paths=[path('NEXUS-013DAR'+str(k)) for k in (1,2,4)];hashes={str(q):file_hash(q) for q in paths}
    with zipfile.ZipFile(paths[0]) as z:base=cart.encode_model(cart.state(z,'progressive_hier/composition.pt','state'),d);f=json.loads(cart.checked(z,'curriculum.json'))
    with zipfile.ZipFile(paths[1]) as z:reference=cart.encode_model(cart.state(z,'direct_candidate.pt','state'),d);memory=json.loads(cart.checked(z,'anchor_labels.json'))['words']
    with zipfile.ZipFile(paths[2]) as z:
        v=cart.verify_model(cart.state(z,'investigation_verifier.pt','model'),d);natural=json.loads(cart.checked(z,'normal_predictions.json'));roles=json.loads(cart.checked(z,'role_predictions.json'));data=json.loads(cart.checked(z,'curriculum.json'))
    nr=data['exam'];rr=[dict(id=i,gloss=r['text'],label=y,group=f'pair:{j//2}') for j,(i,r,y) in enumerate(zip(roles['ids'],roles['fixed_records'],roles['labels']))]
    pp=[]
    for rows,q in ((nr,natural),(rr,roles)):
        assert q['ids']==[r['id'] for r in rows] and q['labels']==[r['label'] for r in rows]
        pack=cart.pack_records(rows,q['fixed_records'],memory,d);assert cart.forward(reference,v,pack,d)['pred']==[r['fixed16'] for r in q['outputs']];pp.append(pack)
    parts,np=cart.partition(nr,pp[0],138102);rp,rpk=cart.partition(rr,pp[1],138103,True)
    assert not {r['id'] for r in parts[0]}&{r['id'] for r in parts[1]};assert not {r['group'] for r in rp[0]}&{r['group'] for r in rp[1]}
    old=m.r1.tensorize([r for l in m.r1.LEVELS[:3] for r in f[l]['train']],d,{});fd=m.r1.tensorize([r for l in m.r1.LEVELS[:3] for r in f[l]['dev']],d,{});fe=m.r1.tensorize([r for l in m.r1.LEVELS[:3] for r in f[l]['exam']],d,{})
    probe=dict(natural=np[1],roles=rpk[1],foundation=fd);anchor=m.anchor_predictions(base,v,probe,d);fa=m.raw_predictions(base,fe);initial=m.assess(base,v,probe,anchor,d);bd=cart.model_digest(base,v);results={}
    for arm in h.ARMS:
        m.setup(138104,d,threads=2);e=copy.deepcopy(base);n=copy.deepcopy(v);edu=h.Education(e,n,np[0],rpk[0],old,base,d,138105,24);log=[]
        # Fixed budget, no selection based on probe. Probe evaluated after training.
        for step in (a.steps,):log.append(edu.update_arm(arm,step))
        q=m.assess(e,n,probe,anchor,d);q['foundation_exam']=m.delta(fe[-1].tolist(),fa,m.raw_predictions(e,fe));results[arm]=dict(metrics=q,gradient=log[0]);print(arm,q['correct'],q['n'],q['foundation_exam']['lost'],q['roles']['lost'],flush=True)
    assert bd==cart.model_digest(base,v) and hashes=={str(q):file_hash(q) for q in paths};out=dict(scope='Disposable historical R4 Exam split used as training and probe; no new exam, no checkpoints saved, no model promotion, no tuning of main experiment',train_n=len(parts[0]),probe_n=len(parts[1]),role_train_n=len(rp[0]),role_probe_n=len(rp[1]),parity=435,steps=a.steps,initial=initial,results=results,source_reports=hashes,seconds=time.perf_counter()-start)
    write_json(a.out,out)
if __name__=='__main__':main()
