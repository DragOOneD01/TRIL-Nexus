"""Inverse translation by likelihood under a native-conditioned verbalizer."""
import argparse, json, time, zipfile, random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from nexus025 import batch,V,PAD
class Verbalizer(nn.Module):
 def __init__(self,k):
  super().__init__();self.emb=nn.Embedding(V,64,padding_idx=PAD);self.condition=nn.Linear(k,128);self.rnn=nn.GRU(192,128,batch_first=True);self.out=nn.Linear(128,V)
 def scores(self,c,y):
  z=self.condition(c).tanh();o,_=self.rnn(torch.cat([self.emb(y[:,:-1]),z[:,None].expand(-1,y.shape[1]-1,-1)],-1),z[None]);loss=F.cross_entropy(self.out(o).transpose(1,2),y[:,1:],reduction='none',ignore_index=PAD);return loss.sum(1)/(y[:,1:]!=PAD).sum(1)
@torch.no_grad()
def rank(model,c,text,d):
 y=batch([text],d);return torch.cat([model.scores(x,y.expand(len(x),-1)) for x in c.split(32)])
def main():
 p=argparse.ArgumentParser();p.add_argument('--device',default='cuda');p.add_argument('--steps',type=int,default=2000);p.add_argument('--smoke',action='store_true');a=p.parse_args();d=torch.device(a.device);torch.manual_seed(250025);torch.set_num_threads(2);rng=random.Random(250025)
 import nexus023 as prev
 import nexus019r1 as cart
 import nexus005r6 as r6
 from nexus.checkpoint import load,file_hash
 root=Path(__file__).resolve().parent;cp=root/'runs/NEXUS-005R6/soft_corrupt/selected.pt';before=None
 if a.smoke:m=r6.r3.HLR(r6.config(True)).to(d);arm='soft_corrupt';a.steps=2
 else:
  before=file_hash(cp);c=load(cp);arm=c['arm'];m=r6.r3.HLR(r6.GrowthConfig(**c['config'])).to(d);m.load_state_dict(c['model'],strict=True);del c
 m.eval().requires_grad_(False);study,hold,data=prev.build(250025);g=prev.Grounding(m,arm,study,d)
 edges=sorted(study+hold);queries=list(g.qbank);ec=g.rel.code(g.native_memory(edges));qc=g.query.code(torch.stack([g.qbank[k] for k in queries]));k=max(ec.shape[1],qc.shape[1]);ec=F.pad(ec,(0,k-ec.shape[1]+1));qc=F.pad(qc,(0,k-qc.shape[1]+1));qc[:,-1]=1
 rows=list({(0,edges.index(tuple(e)),s) for pair in data['train'] for w in pair for e,s in zip(w['edges'],w['facts'])}|{(1,queries.index((w['start'],w['direction'])),w['question']) for pair in data['train'] for w in pair});rows.sort();model=Verbalizer(k+1).to(d);opt=torch.optim.AdamW(model.parameters(),lr=.001)
 for step in range(a.steps):
  rr=rng.sample(rows,min(32,len(rows)));c=torch.stack([(ec,qc)[t][i] for t,i,s in rr]);y=batch([s for t,i,s in rr],d);opt.zero_grad();loss=model.scores(c,y).mean();loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1);opt.step()
  if (step+1)%200==0:print(step+1,float(loss),flush=True)
 model.eval();report={'smoke':a.smoke,'steps':a.steps,'splits':{},'limitations':['New native-conditioned verbalizer, not reuse of 025 weights (025 did not save them).','Exhaustive bounded candidate search; not original Typed Binding module.','Public fact/question segmentation and hop count; no free-form language.','No semantic recovery or general vocabulary.']}
 for split in ('dev','exam'):
  out=[];cache={};pairs=data[split][:1] if a.smoke else data[split]
  def pick(t,s):
   key=t,s
   if key not in cache:
    v=rank(model,(ec,qc)[t],s,d);vv,ii=v.topk(2,largest=False);cache[key]=(int(ii[0]),float(vv[1]-vv[0]))
   return cache[key]
  for pair in pairs:
   for w in pair:
    pp=[pick(0,s) for s in w['facts']];qi,margin=pick(1,w['question']);es=[edges[i] for i,_ in pp];q,di=queries[qi];exact=es==[tuple(e) for e in w['edges']] and (q,di)==(w['start'],w['direction']);
    with torch.no_grad():
     native=prev.trace(r6.rollout(m,[cart.native(w['edges'],w['start'],w['direction'],w['hops'])],d,arm)[1])[0];pred=prev.trace(g.rollout([w],g.native_memory(es),g.qbank[q,di][None]))[0]
    out.append(dict(id=w['id'],edges=es,expected_edges=w['edges'],query=[q,di],expected_query=[w['start'],w['direction']],exact=exact,trace=pred,expected=w['trace'],native=native,correct=pred==w['trace'],margins=[v for _,v in pp]+[margin]))
  report['splits'][split]=dict(total=len(out),exact=sum(r['exact'] for r in out),correct=sum(r['correct'] for r in out),native_correct=sum(r['native']==r['expected'] for r in out),pairs_exact=sum(x['exact'] and y['exact'] for x,y in zip(out[::2],out[1::2])),rows=out)
 report['checkpoint_unchanged']=None if before is None else before==file_hash(cp);dest=root/'runs'/f'NEXUS-025R1-BINDING_report_{time.time_ns()}.zip';dest.parent.mkdir(exist_ok=True);torch.save(model.state_dict(),dest.with_suffix('.pt'))
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('summary.json',json.dumps(report,indent=2));z.write(__file__,'source/nexus025r1.py')
 print(dest)
if __name__=='__main__':main()
