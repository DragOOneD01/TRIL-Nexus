"""NEXUS-025: bounded bidirectional learned translation to native R6 inputs.
No external LLM. RVQ is an NCM-inspired ablation, not full NCM.
"""
import argparse, copy, hashlib, json, random, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
PAD,BOS,EOS=0,1,2
V=259

def enc(s):return [BOS]+[b+3 for b in s.encode('utf-8')]+[EOS]
def dec(xs):return bytes(x-3 for x in xs if x>=3).decode('utf-8',errors='replace')
def batch(ss,d):return nn.utils.rnn.pad_sequence([torch.tensor(enc(s)) for s in ss],batch_first=True).to(d)
class Bridge(nn.Module):
 def __init__(self,quant=False):
  super().__init__();self.quant=quant;self.emb=nn.Embedding(V,96,padding_idx=0);self.encoder=nn.GRU(96,128,batch_first=True,bidirectional=True);self.proj=nn.Linear(256,96);self.decoder=nn.GRU(96+96,192,batch_first=True);self.init=nn.Linear(96,192);self.out=nn.Linear(192,V)
  if quant:self.codes=nn.Parameter(torch.randn(3,64,96)*.1)
 def memory(self,x):
  z=self.proj(self.encoder(self.emb(x))[0]);mask=x!=PAD;loss=z.new_zeros(())
  if self.quant:
   residual=z;total=torch.zeros_like(z)
   for bank in self.codes:
    ids=(residual.detach().unsqueeze(-2)-bank).square().mean(-1).argmin(-1);q=bank[ids];loss=loss+((q-residual.detach()).square().mean(-1)[mask]).mean()+.25*((residual-q.detach()).square().mean(-1)[mask]).mean();total=total+q;residual=residual-q.detach()
   z=z+(total-z).detach()
  h=self.init((z*mask.unsqueeze(-1)).sum(1)/mask.sum(1,keepdim=True)).unsqueeze(0);return z,mask,h,loss
 def step(self,y,h,z,mask):
  # attention from previous recurrent state; no lexical rules
  e=self.emb(y);o,h=self.decoder(torch.cat([e,z.new_zeros(*e.shape[:2],96)],-1),h);return self.logits(o,z,mask),h
 def logits(self,o,z,mask):
  # use first 96 decoder coordinates as attention query, second as residual
  a=(o[:,:,:96]@z.transpose(1,2)/96**.5).masked_fill(~mask[:,None,:],-1e4).softmax(-1);return self.out(torch.cat([o[:,:,:96]+a@z,o[:,:,96:]],-1))
 def forward(self,x,y):
  z,m,h,l=self.memory(x);p,_=self.step(y[:,:-1],h,z,m);return F.cross_entropy(p.flatten(0,1),y[:,1:].flatten(),ignore_index=PAD)+l
 @torch.no_grad()
 def generate(self,ss,d,limit=160):
  z,m,h,_=self.memory(batch(ss,d));y=torch.full((len(ss),1),BOS,device=d);out=[];done=torch.zeros(len(ss),dtype=torch.bool,device=d)
  for _ in range(limit):
   p,h=self.step(y,h,z,m);y=p.argmax(-1);done|=y[:,0]==EOS;out.append(y[:,0].tolist());y=torch.where(done[:,None],torch.full_like(y,EOS),y)
   if done.all():break
  result=[]
  for row in zip(*out):
   row=list(row);result.append(dec(row[:row.index(EOS)] if EOS in row else row))
  return result

def packet(w):return json.dumps([w['edges'],w['start'],w['direction'],w['hops']],separators=(',',':'))
def text(w):return ' '.join(w['facts'])+' '+w['question']+' Steps: '+str(w['hops'])+'.'
def parse(s):
 a,b,c,d=json.loads(s)
 if not isinstance(a,list) or not 1<=len(a)<=8 or any(not isinstance(p,list) or len(p)!=2 or any(not isinstance(v,str) or len(v)!=1 or v not in 'ABCDEFGHIJKLMNOP' for v in p) for p in a):raise ValueError('edges')
 if not isinstance(b,str) or len(b)!=1 or b not in 'ABCDEFGHIJKLMNOP' or c not in ('forward','inverse') or type(d)!=int or not 1<=d<=3:raise ValueError('query')
 return a,b,c,d

def main():
 p=argparse.ArgumentParser();p.add_argument('--device',default='cuda');p.add_argument('--steps',type=int,default=2000);p.add_argument('--seed',type=int,default=250025);p.add_argument('--smoke',action='store_true');a=p.parse_args();d=torch.device(a.device);torch.manual_seed(a.seed);torch.set_num_threads(2)
 import nexus023 as prev
 import nexus005r6 as r6
 import nexus019r1 as cart
 from nexus.checkpoint import load,file_hash
 root=Path(__file__).resolve().parent;cp=root/'runs/NEXUS-005R6/soft_corrupt/selected.pt';before=None
 if a.smoke:m=r6.r3.HLR(r6.config(True)).to(d);arm='soft_corrupt';a.steps=2
 else:
  before=file_hash(cp);c=load(cp);arm=c['arm'];m=r6.r3.HLR(r6.GrowthConfig(**c['config'])).to(d);m.load_state_dict(c['model'],strict=True);del c
 m.eval().requires_grad_(False);_,_,data=prev.build(a.seed);rng=random.Random(a.seed);train=[w for pair in data['train'] for w in pair];dev=[w for pair in data['dev'] for w in pair];exam=[w for pair in data['exam'] for w in pair];
 if a.smoke:dev=dev[:2];exam=exam[:2]
 def samples(w):return [('T '+text(w),packet(w)),('R '+packet(w),text(w)),('A '+json.dumps(w['trace']), 'The path is '+', '.join(w['trace'])+'.')]
 rows=[r for w in train for r in samples(w)];report={'smoke':a.smoke,'arms':{},'limitations':['Only controlled A-P relational language; no general vocabulary, recovery, or math.','Learned byte transducer is new; does not reuse Academy weights or native memory for translation.','RVQ is inspired by NCM, not next-concept prediction or historical NCM implementation.','Step count supplied in text. Reverse reference is educational text; exact match is conservative.','No automatic promotion.']}
 def assess(model,worlds,native=False):
  model.eval();out=[]
  for i in range(0,len(worlds),16):
   ws=worlds[i:i+16];pred=model.generate(['T '+text(w) for w in ws],d);rev=model.generate(['R '+packet(w) for w in ws],d);ans=model.generate(['A '+json.dumps(w['trace']) for w in ws],d)
   for w,s,r,v in zip(ws,pred,rev,ans):
    row={'id':w['id'],'text':text(w),'prediction':s,'expected':packet(w),'reverse':r,'answer':v,'exact':False,'native_correct':False,'valid':False,'reverse_exact':r==text(w),'answer_exact':v==samples(w)[2][1]}
    try:
     e,b,c,h=parse(s);row['valid']=True;row['exact']=sorted(e)==sorted(w['edges']) and (b,c,h)==(w['start'],w['direction'],w['hops'])
     if native:
      with torch.no_grad():z=r6.rollout(m,[cart.native(e,b,c,h)],d,arm)[1];row['trace']=prev.trace(z)[0];row['native_correct']=row['trace']==w['trace'];row['actual_answer']=model.generate(['A '+json.dumps(row['trace'])],d)[0]
    except (ValueError,TypeError,KeyError):pass
    if native:
     with torch.no_grad():gold=r6.rollout(m,[cart.native(w['edges'],w['start'],w['direction'],w['hops'])],d,arm)[1];row['native_gold_correct']=prev.trace(gold)[0]==w['trace']
    out.append(row)
  return {'total':len(out),**{k:sum(r[k] for r in out) for k in ('valid','exact','native_correct','reverse_exact','answer_exact')},'native_gold_correct':sum(r.get('native_gold_correct',False) for r in out),'pairs_exact':sum(x['exact'] and y['exact'] for x,y in zip(out[::2],out[1::2])),'rows':out}
 for quant in (False,True):
  torch.manual_seed(a.seed);rng.seed(a.seed);model=Bridge(quant).to(d);opt=torch.optim.AdamW(model.parameters(),lr=.001);best=(-1,-1,-1);state=None;curve=[]
  for step in range(1,a.steps+1):
   model.train();rr=rng.sample(rows,16);x=batch([r[0] for r in rr],d);y=batch([r[1] for r in rr],d);opt.zero_grad();loss=model(x,y);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1);opt.step()
   if step%200==0 or step==a.steps:
    v=assess(model,dev);score=(v['exact'],v['valid'],-float(loss.detach()));curve.append({'step':step,'loss':float(loss.detach()),'dev_exact':score[0]});print(quant,curve[-1],flush=True)
    if score>best:best=score;state=copy.deepcopy(model.state_dict())
  model.load_state_dict(state);report['arms']['rvq' if quant else 'continuous']={'curve':curve,'exam':assess(model,exam,True)}
 report['checkpoint_unchanged']=before is None or before==file_hash(cp);out=root/'runs'/f'NEXUS-025-NATIVE-COMPOSITIONAL_report_{time.time_ns()}.zip';out.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('summary.json',json.dumps(report,indent=2));z.write(__file__,'source/nexus025.py')
 print(out)
if __name__=='__main__':main()
