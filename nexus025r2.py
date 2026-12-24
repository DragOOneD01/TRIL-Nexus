"""Frozen bidirectional cartography of the exact 025R1 verbalizer."""
import argparse, json, time, zipfile, hashlib
from pathlib import Path
from collections import defaultdict
import torch
from torch.nn import functional as F
from nexus025 import batch, BOS, EOS, dec
from nexus025r1 import Verbalizer, rank

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

@torch.no_grad()
def generate(model,c,limit=120,initial=None,context=None):
 z=model.condition(c).tanh(); h=(z if initial is None else initial)[None]; ctx=z if context is None else context
 y=torch.full((len(c),1),BOS,device=c.device,dtype=torch.long); done=torch.zeros(len(c),device=c.device,dtype=torch.bool); rows=[[] for _ in c]
 for _ in range(limit):
  o,h=model.rnn(torch.cat([model.emb(y),ctx[:,None]],-1),h); y=model.out(o).argmax(-1)
  for i,v in enumerate(y[:,0].tolist()):
   if not done[i] and v!=EOS: rows[i].append(v)
  done|=y[:,0]==EOS
  if done.all():break
 return [dec(r) for r in rows],done.tolist()

def main():
 p=argparse.ArgumentParser();p.add_argument('--device',default='cuda');p.add_argument('--checkpoint',type=Path);a=p.parse_args();d=torch.device(a.device);torch.set_num_threads(2)
 import nexus023 as prev
 import nexus005r6 as r6
 from nexus.checkpoint import load
 root=Path(__file__).resolve().parent; cp=root/'runs/NEXUS-005R6/soft_corrupt/selected.pt'
 candidates=sorted((root/'runs').glob('NEXUS-025R1-BINDING_report_*.pt'))
 vp=a.checkpoint or (candidates[-1] if candidates else None)
 if vp is None:raise SystemExit('Missing 025R1 .pt checkpoint. No retraining fallback.')
 before={str(x):digest(x) for x in (cp,vp)}
 c=load(cp);arm=c['arm'];m=r6.r3.HLR(r6.GrowthConfig(**c['config'])).to(d);m.load_state_dict(c['model'],strict=True);del c;m.eval().requires_grad_(False)
 study,hold,data=prev.build(250025);g=prev.Grounding(m,arm,study,d)
 edges=sorted(study+hold);queries=list(g.qbank);ec=g.rel.code(g.native_memory(edges));qc=g.query.code(torch.stack([g.qbank[k] for k in queries]));k=max(ec.shape[1],qc.shape[1]);ec=F.pad(ec,(0,k-ec.shape[1]+1));qc=F.pad(qc,(0,k-qc.shape[1]+1));qc[:,-1]=1
 model=Verbalizer(k+1).to(d);model.load_state_dict(torch.load(vp,map_location=d,weights_only=True),strict=True);model.eval().requires_grad_(False)
 report={'checkpoint':str(vp),'limitations':['Exact reference match is conservative, not a general semantic judge.','Roundtrip measures self-consistency, not independent understanding.','Candidate search bounded; no original Typed Binding integration.','Reconstructed chart follows 025R1; original chart was not saved. SVD basis may differ across environments.'],'banks':{},'splits':{}}
 caches=[]
 for t,(bank,keys) in enumerate(((ec,edges),(qc,queries))):
  texts=[];ends=[]
  for b in bank.split(32):
   s,e=generate(model,b);texts+=s;ends+=e
  cache={};caches.append(cache)
  def pick(s):
   if s not in cache:
    v=rank(model,bank,s,d);vv,ii=v.topk(2,largest=False);cache[s]=(int(ii[0]),float(vv[1]-vv[0]))
   return cache[s]
  groups=defaultdict(list);rows=[]
  for i,s in enumerate(texts):
   groups[s].append(i);j,margin=pick(s);rows.append(dict(key=keys[i],text=s,eos=ends[i],recovered=keys[j],correct=i==j,margin=margin,held=t==0 and keys[i] in hold))
  # swap one role while holding the other fixed; transplant initial state and recurrent conditioning separately
  pairs=[(i,j) for i,x in enumerate(keys) for j,y in enumerate(keys) if i!=j and x[0]==y[0] and x[1]!=y[1]][:96]
  interventions=[]
  for i,j in pairs:
   x,y=bank[i:i+1],bank[j:j+1];zx=model.condition(x).tanh();zy=model.condition(y).tanh()
   for name,ini,ctx in [('initial',zy,zx),('context',zx,zy),('both',zy,zy)]:
    s,e=generate(model,x,initial=ini,context=ctx);r,_=pick(s[0]);interventions.append(dict(kind=name,recipient=keys[i],donor=keys[j],text=s[0],recovered=keys[r],donor_recovered=r==j,recipient_recovered=r==i,donor_text=s[0]==texts[j],recipient_text=s[0]==texts[i]))
  report['banks'][str(t)]={'rows':rows,'roundtrip':sum(r['correct'] for r in rows),'total':len(rows),'unique_texts':len(groups),'collisions':[{'text':s,'keys':[keys[i] for i in ids]} for s,ids in groups.items() if len(ids)>1],'interventions':interventions}
  print('bank',t,'roundtrip',report['banks'][str(t)]['roundtrip'],'/',len(rows),flush=True)
 for split in ('train','dev','exam'):
  rows=[];seen=set()
  for pair in data[split]:
   for w in pair:
    for t,key,s in [(0,tuple(e),s) for e,s in zip(w['edges'],w['facts'])]+[(1,(w['start'],w['direction']),w['question'])]:
     if (t,key,s) in seen:continue
     seen.add((t,key,s));bank,keys=(ec,edges) if t==0 else (qc,queries);i=keys.index(key);cache=caches[t]
     if s not in cache:
      v=rank(model,bank,s,d);vv,ii=v.topk(2,largest=False);cache[s]=(int(ii[0]),float(vv[1]-vv[0]))
     j,margin=cache[s];generated=report['banks'][str(t)]['rows'][i]['text'];rows.append(dict(kind=t,key=key,reference=s,generated=generated,exact=generated==s,recovered=keys[j],inverse_correct=i==j,margin=margin))
  report['splits'][split]={'total':len(rows),'direct_exact':sum(r['exact'] for r in rows),'inverse_correct':sum(r['inverse_correct'] for r in rows),'rows':rows};print(split,report['splits'][split]['inverse_correct'],'/',len(rows),flush=True)
 report['protected_unchanged']=all(digest(Path(x))==h for x,h in before.items());report['hashes']=before
 dest=root/'runs'/f'NEXUS-025R2-CARTOGRAPHY_report_{time.time_ns()}.zip'
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('summary.json',json.dumps(report,indent=2));z.write(__file__,'source/nexus025r2.py')
 print(dest)
if __name__=='__main__':main()
