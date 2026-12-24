"""Read-only retrospective on actual R4 exam traces. NOT a new exam or training.
Reconstruct R4 prefix features from recorded neural predictions (never exact labels),
verify R4 fixed-prefix prediction parity, then independently measure ablations.
"""
import argparse, hashlib, io, json, zipfile
from pathlib import Path
import torch
import nexus013dalir2 as m
from nexus.checkpoint import write_json


def checked(z,n):
    b=z.read(n);s=json.loads(z.read('summary.json'));expected=s['output_hashes'][n]
    if hashlib.sha256(b).hexdigest()!=expected:raise ValueError('report checksum mismatch '+n)
    return b


def run(r1zip,r2zip,r4zip,out):
    d=torch.device('cpu');m.setup(m.SEED,d,threads=2)
    with zipfile.ZipFile(r1zip) as z:
        f=json.loads(checked(z,'curriculum.json'));base=m.r1.ConceptEncoder(True);base.load_state_dict(torch.load(io.BytesIO(checked(z,'progressive_hier/composition.pt')),weights_only=True,map_location='cpu')['state'])
    with zipfile.ZipFile(r2zip) as z:
        e=m.r1.ConceptEncoder(True);e.load_state_dict(torch.load(io.BytesIO(checked(z,'direct_candidate.pt')),weights_only=True,map_location='cpu')['state']);memory=json.loads(checked(z,'anchor_labels.json'))['words']
    with zipfile.ZipFile(r4zip) as z:
        v=m.r4.PrefixVerifier();v.load_state_dict(torch.load(io.BytesIO(checked(z,'investigation_verifier.pt')),weights_only=True,map_location='cpu')['model']);data=json.loads(checked(z,'curriculum.json'));q=json.loads(checked(z,'normal_predictions.json'))
    rows=data['exam'];assert q['ids']==[r['id'] for r in rows] and q['labels']==[r['label'] for r in rows];xx=[]
    for r,rec in zip(rows,q['fixed_records']):
        if rec['text']!=r['gloss']:raise ValueError('record mismatch')
        for h in rec['heads']:
            for b in h['modes'].values():b['pred']={int(k):p for k,p in b['pred'].items()}
        xx.append([m.r4.evidence(dict(rec,heads=rec['heads'][:b])) for b in m.r4.BUDGETS])
    x=torch.tensor(xx,dtype=torch.float32);t=m.r1.tensorize(rows,d,memory);p,pri,_=m.infer(e,v,(t,x),d);old=[a['fixed16'] for a in q['outputs']];parity=sum(a==b for a,b in zip(p,old));
    if parity!=len(rows):raise ValueError(f'R4 reconstructed output mismatch: {parity}/{len(rows)}')
    part=m.split_groups(rows,m.SEED+5);index={r['id']:i for i,r in enumerate(rows)};packs=[]
    for rr in part:
        i=torch.tensor([index[r['id']] for r in rr]);packs.append((m.subset(t,i),x[i]))
    known={w for r in data['train'] for w in m.r1.tokenize(r['gloss'])}
    ret={l:m.delta([r['label'] for r in f[l]['exam']],[r['label'] for r in f[l]['exam']],m.raw_predictions(base,m.r1.tensorize(f[l]['exam'],d,{}))) for l in m.r1.LEVELS[:3]}
    out.parent.mkdir(parents=True,exist_ok=True);result=dict(scope='historical R4 exam retrospective only; no training or selection; stored neural graph predictions, not new HLR inference',source_sha256={str(p.name):m.file_hash(p) for p in (r1zip,r2zip,r4zip)},n=len(rows),fixed_prediction_parity=parity,foundation=ret,initial_r4=m.r2.metrics(rows,p),initial_r1_r4=m.r2.metrics(rows,m.infer(base,v,(t,x),d)[0]),diagnostic=m.diagnosis(rows,p,pri,x,known),cartography_r4=m.cartography(e,v,*packs,d,m.SEED+9),cartography_r1_r4=m.cartography(base,v,*packs,d,m.SEED+9),diagnostic_n=len(part[0]),confirmation_n=len(part[1]));write_json(out,result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--r1-report',required=True,type=Path);p.add_argument('--r2-report',required=True,type=Path);p.add_argument('--r4-report',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();q=run(a.r1_report,a.r2_report,a.r4_report,a.out);print(json.dumps(q,indent=2))
