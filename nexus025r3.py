"""Frozen Academy episodic assimilation over the 025R1 native language bridge."""
import argparse,json,time,zipfile,hashlib
from pathlib import Path
import torch
from torch.nn import functional as F
from nexus025r1 import Verbalizer,rank
from nexus025r2 import generate
import nexus023 as prev
import nexus019r1 as cart
import nexus005r6 as r6
import nexus013dar1 as lang
import nexus014br3 as academy
from nexus.checkpoint import load
ROOT=Path(__file__).resolve().parent
# Teacher-only examples. No template matching or runtime extraction.
LESSONS=['{a} connects directly to {b}.','The connection ending at {b} begins at {a}.','A directed connection joins {a} to {b}.']
QUESTIONS={'forward':['Starting from {a}, take the outgoing connections.','Which nodes can be reached along the forward connections from {a}?'], 'inverse':['Starting from {a}, take the incoming connections.','Which nodes can be reached along the reverse connections from {a}?']}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
@torch.no_grad()
def encode(m,texts,d):
 return F.normalize(torch.cat([academy.vectors(m,academy.pack(lang,texts[i:i+32],d))[1] for i in range(0,len(texts),32)]),dim=-1)
def main():
 p=argparse.ArgumentParser();p.add_argument('--device',default='cuda');p.add_argument('--checkpoint',type=Path);a=p.parse_args();d=torch.device(a.device);torch.set_num_threads(2)
 cp=ROOT/'runs/NEXUS-005R6/soft_corrupt/selected.pt';ap=ROOT/'runs/NEXUS-014-ACADEMY-LEARN/selected_structured.pt';ps=sorted((ROOT/'runs').glob('NEXUS-025R1-BINDING_report_*.pt'));vp=a.checkpoint or (ps[-1] if ps else None)
 if vp is None:raise SystemExit('Missing R1 checkpoint')
 hashes={str(x):digest(x) for x in (cp,ap,vp)}
 c=load(cp);arm=c['arm'];m=r6.r3.HLR(r6.GrowthConfig(**c['config'])).to(d);m.load_state_dict(c['model'],strict=True);del c;m.eval().requires_grad_(False)
 c=load(ap);teacher=lang.ConceptEncoder(True).to(d);teacher.load_state_dict(c['model'],strict=True);del c;teacher.eval().requires_grad_(False)
 study,hold,data=prev.build(250025);g=prev.Grounding(m,arm,study,d);edges=sorted(study+hold);queries=list(g.qbank);ec=g.rel.code(g.native_memory(edges));qc=g.query.code(torch.stack([g.qbank[k] for k in queries]));k=max(ec.shape[1],qc.shape[1]);ec=F.pad(ec,(0,k-ec.shape[1]+1));qc=F.pad(qc,(0,k-qc.shape[1]+1));qc[:,-1]=1; banks=[ec,qc];keys=[edges,queries]
 model=Verbalizer(k+1).to(d);model.load_state_dict(torch.load(vp,map_location=d,weights_only=True));model.eval().requires_grad_(False)
 canonical=[];mem=[[],[]];support=[[],[]];cache={}
 for t,bank in enumerate(banks):
  texts=[s for b in bank.split(32) for s in generate(model,b)[0]];canonical.append(texts)
  for i,s in enumerate(texts):mem[t].append((i,s))
  for i,(x,y) in enumerate(keys[t]):
   if t==0 and (x,y) not in study:continue
   for fmt in LESSONS if t==0 else QUESTIONS[y]:support[t].append((i,fmt.format(a=x,b=y)))
  for pair in data['train']:
   for w in pair:
    if t==0:mem[t].extend((edges.index(tuple(e)),s) for e,s in zip(w['edges'],w['facts']))
    else:mem[t].append((queries.index((w['start'],w['direction'])),w['question']))
  mem[t]=sorted(set(mem[t]));support[t]=sorted(set(support[t]))
 def make_memory(rows,t):
  ids=torch.tensor([i for i,s in rows],device=d);v=encode(teacher,[s for i,s in rows],d);return ids,v
 memories=[[make_memory(mem[t],t) for t in range(2)],[make_memory(sorted(set(mem[t]+support[t])),t) for t in range(2)]]
 def scores(t,s):
  key=t,s
  if key not in cache:
   base=rank(model,banks[t],s,d);z=encode(teacher,[s],d)[0];out=[base]
   for ids,v in [mm[t] for mm in memories]:
    sim=v@z;best=torch.full_like(base,-2.);best.scatter_reduce_(0,ids,sim,reduce='amax',include_self=True);out.append(-best)
   cache[key]=out
  return cache[key]
 def pick(t,s,mode,weight):
  b,old,new=scores(t,s)
  if mode=='baseline':v=b
  elif mode=='memory_before':v=old
  elif mode=='memory_after':v=new
  else:
   norm=lambda x:(x-x.mean())/x.std().clamp_min(1e-6)
   v=norm(b)+weight*norm(new)
  return int(v.argmin())
 def items(split):
  for pair in data[split]:
   for w in pair:
    yield w,[(0,edges.index(tuple(e)),s) for e,s in zip(w['edges'],w['facts'])]+[(1,queries.index((w['start'],w['direction'])),w['question'])]
 # Support never contains held-out relation labels or dev/exam wording.
 evaltexts={s for split in ('dev','exam') for w,rr in items(split) for t,i,s in rr};assert not evaltexts.intersection(s for rows in support for i,s in rows)
 weights=[0.25,0.5,1.,2.,4.];dev=list(items('dev'));quality={str(w):sum(pick(t,s,'fusion',w)==i for _,rr in dev for t,i,s in rr) for w in weights};weight=max(weights,key=lambda w:quality[str(w)])
 report={'dev_fusion_selection':quality,'weight':weight,'support_counts':[len(x) for x in support],'splits':{},'limitations':['Frozen Academy embedding episodic nearest-neighbor memory, not original persistent associative-memory implementation.','Teacher-labelled support; no autonomous learning or new vocabulary.','Bounded candidate search, public segmentation and hop count.','No parameter training; reconstructed SVD chart as R2.']}
 for split in ('dev','exam'):
  report['splits'][split]={}
  for mode in ('baseline','memory_before','memory_after','fusion'):
   rows=[]
   for w,rr in items(split):
    pred=[pick(t,s,mode,weight) for t,i,s in rr];es=[edges[i] for i in pred[:-1]];q,di=queries[pred[-1]]
    with torch.no_grad():
     native=prev.trace(r6.rollout(m,[cart.native(w['edges'],w['start'],w['direction'],w['hops'])],d,arm)[1])[0];trace=prev.trace(g.rollout([w],g.native_memory(es),g.qbank[q,di][None]))[0]
    rows.append(dict(id=w['id'],exact=all(j==i for j,(t,i,s) in zip(pred,rr)),atoms=sum(j==i for j,(t,i,s) in zip(pred,rr)),total_atoms=len(rr),native=native==w['trace'],correct=trace==w['trace'],trace=trace,expected=w['trace'],predicted=[keys[t][j] for j,(t,i,s) in zip(pred,rr)]))
   report['splits'][split][mode]=dict(total=len(rows),exact=sum(r['exact'] for r in rows),correct=sum(r['correct'] for r in rows),native=sum(r['native'] for r in rows),atoms=sum(r['atoms'] for r in rows),total_atoms=sum(r['total_atoms'] for r in rows),pairs_exact=sum(x['exact'] and y['exact'] for x,y in zip(rows[::2],rows[1::2])),rows=rows);print(split,mode,report['splits'][split][mode]['exact'],flush=True)
 report['retention']={mode:sum(pick(t,s,mode,weight)==i for t in range(2) for i,s in enumerate(canonical[t])) for mode in ('baseline','memory_before','memory_after','fusion')};report['protected_unchanged']=all(digest(Path(x))==h for x,h in hashes.items());report['hashes']=hashes
 dest=ROOT/'runs'/f'NEXUS-025R3-ASSIMILATION_report_{time.time_ns()}.zip'
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('summary.json',json.dumps(report,indent=2));z.write(__file__,'source/nexus025r3.py');z.writestr('support.json',json.dumps(support,indent=2))
 print(dest)
if __name__=='__main__':main()
