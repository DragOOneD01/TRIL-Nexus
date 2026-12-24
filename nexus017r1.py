"""NEXUS-017R1: native latent semantic learning (bounded directed-road domain).
No new trainable modules, parser, entity extraction, candidate edge enumeration,
or teacher graph in text inference. HRL byte input -> native latent -> frozen
R7 endpoint/Frontier -> distance. Gold only in training/scoring/oracle control.
"""
import argparse, copy, hashlib, json, random, time, traceback, zipfile, math
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from pathlib import Path
from types import SimpleNamespace
import torch
from torch.nn import functional as F

SYMS='ABCDEFGHIJKLMNOP'; N=len(SYMS); H=N-1; U=H+1
STAGE='NEXUS-017R1-NLSL'
# Templates are educational fixtures ONLY, never read by predict().
EDGE={
 'train': ('A road goes from {a} to {b}.','From {a} you can reach {b}.','A road to {b} starts at {a}.','{b} is reachable directly from {a}.','Travel from {a} leads to {b}.','The road ends at {b} and starts at {a}.'),
 'dev': ('A direct route runs from {a} toward {b}.','To {b} leads a road from {a}.'),
 'exam': ('Leaving {a}, the road arrives at {b}.','A road arriving at {b} departs from {a}.','The destination of the road leaving {a} is {b}.','Access to {b} is provided by a road originating at {a}.')}
QUERY={
 'train': ('How many roads from {a} to {b}?','What is the distance from {a} to {b}?','How many steps to {b} from {a}?','Starting at {a}, how far is {b}?'),
 'dev': ('How far to {b} if you start at {a}?','Find the shortest route from {a} to {b}.'),
 'exam': ('What is the minimum number of roads needed to reach {b} from {a}?','Departing from {a}, how many roads must be traversed to arrive at {b}?','Give the shortest travel distance to {b}, starting at {a}.')}

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
def write(p,x):
 p=Path(p);p.write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def require(v,msg):
 if not v: raise RuntimeError(msg)
def batches(xs,n):
 for i in range(0,len(xs),n): yield xs[i:i+n]
def snapshot(m):return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def idx(p):return [SYMS.index(x) for x in p]
def canonical(p):return 'R:'+p[0]+'>'+p[1]
def render(pair,split,kind,rng):return rng.choice((EDGE if kind=='edge' else QUERY)[split]).format(a=pair[0],b=pair[1])
@dataclass(frozen=True)
class Public:
 sentences:tuple
 question:str
@dataclass(frozen=True)
class Case:
 id:str
 edges:tuple
 pair:tuple
 text:Public
 distance:int
 correction:tuple=()
 corrected_text:Public=None
 corrected_distance:int=-1

def distance(edges,pair):
 # Educational environment and evaluator ONLY.
 q=deque([(pair[0],0)]);seen={pair[0]}
 while q:
  a,k=q.popleft()
  if a==pair[1]:return k
  for x,y in edges:
   if x==a and y not in seen:seen.add(y);q.append((y,k+1))
 return U

def dataset(seed,counts):
 rng=random.Random(seed);seen=set();sets={};lessons={}
 # Hold out unordered pairs (both directions) for direct latent tests; also
 # exclude those pairs from graph training. Every letter remains in training.
 pairs=[(a,b) for i,a in enumerate(SYMS) for b in SYMS[i+1:]];rng.shuffle(pairs)
 part={s:{p for q in ps for p in (q,q[::-1])} for s,ps in zip(('train','dev','exam'),(pairs[:84],pairs[84:102],pairs[102:]))}
 # All self pairs allowed in query training only. No self edges.
 for split,count in zip(('train','dev','exam'),counts):
  rr=[]
  for i in range(count):
   for _ in range(30000):
    n=4+i%3 if split!='exam' else 4+i%5
    nodes=rng.sample(SYMS,n);a,b=nodes[0],nodes[-1];edges=list(zip(nodes,nodes[1:]));
    if i%3==1:edges.pop(len(edges)//2) # disconnected case
    if i%3==2:edges.append((nodes[-1],nodes[-2])) # backward distractor
    if i%4==0 and n>=5:edges.append((nodes[0],nodes[2])) # shortcut
    # Reversed correction must be distinct; score answer-changing cases separately.
    candidates=[j for j,(x,y) in enumerate(edges) if (y,x) not in edges]
    if not candidates:continue
    j=rng.choice(candidates);corrected=edges[:];corrected[j]=corrected[j][::-1]
    pair=(a,b) if i%5!=0 else (b,a)
    if split=='train' and (not all(p in part['train'] for p in edges+corrected) or pair not in part['train']):continue
    if split!='train' and (pair not in part[split] or not any(p in part[split] for p in edges)):continue
    keys={tuple(sorted(edges)),tuple(sorted(corrected))}
    if keys&seen:continue
    seen.update(keys);break
   else:raise RuntimeError('dataset exhausted '+split)
   texts=[render(p,split,'edge',rng) for p in edges];question=render(pair,split,'query',rng)
   update=texts[:];update[j]=render(corrected[j],split,'edge',rng)
   rr.append(Case(f'{split}-{i:04d}',tuple(edges),pair,Public(tuple(texts),question),distance(edges,pair),tuple(corrected),Public(tuple(update),question),distance(corrected,pair)))
  sets[split]=rr
  lessons[split]=[(t.format(a=p[0],b=p[1]),p,kind) for p in sorted(part[split]) for kind in ('edge','query') for t in rng.sample((EDGE if kind=='edge' else QUERY)[split],4 if split=='train' else 2)]
 return sets,lessons,part

class Native:
 """Methods only: all parameters belong to the imported HRL and R7 Head."""
 def __init__(self,core,head,r7,tok,device):self.core=core;self.head=head;self.r7=r7;self.tok=tok;self.d=device
 def encode(self,texts):
  require(bool(texts),'empty text batch')
  ids=[self.tok.prompt(t) for t in texts];length=[len(t) for t in ids];mx=max(length)
  require(mx<=min(self.core.config.context,256),'sentence exceeds 256-byte research limit')
  x=torch.tensor([t+[self.tok.PAD]*(mx-len(t)) for t in ids],device=self.d)
  # Causal attention makes right padding irrelevant at each real SEP.
  h=self.core.run_blocks(self.core.embed(x),0,2)
  return h[torch.arange(len(x),device=self.d),torch.tensor(length,device=self.d)-1]
 def endpoints(self,z):return self.head.endpoints(self.head.encoder(z)).reshape(*z.shape[:-1],2,N)
 def refine(self,z,memory,mask,steps):
  # Reuse R3/R6 read and blocks; train existing weights for this new role.
  # A residual blend is fixed, not a learned adapter. No semantic candidates.
  b,s,w=z.shape
  for _ in range(steps):
   q=z.reshape(b*s,w); mem=memory[:,None].expand(b,s,*memory.shape[1:]).reshape(b*s,memory.shape[1],w)
   valid=mask[:,None].expand(b,s,-1).reshape(b*s,-1)
   coarse,_=self.core.read(q,mem,valid)
   proposal=self.core.run_blocks(torch.stack((coarse,q),1),2,4)[:,-1]
   z=(q+.5*(proposal-q)).reshape(b,s,w)
  return z
 def pack(self,public):
  require(all(type(q) is Public for q in public),'only Public text input accepted')
  n=max(len(q.sentences) for q in public);require(1<=n<=32,'1..32 sentences required')
  texts=[t for q in public for t in (*q.sentences,*([q.sentences[0]]*(n-len(q.sentences))),q.question)]
  z=self.encode(texts).reshape(len(public),n+1,-1)
  mask=torch.tensor([[True]*len(q.sentences)+[False]*(n-len(q.sentences))+[True] for q in public],device=self.d)
  return z,mask
 def solve(self,z,mask,depth=H):
  # R7 endpoint head and exact R7 recurrence. Marginalize all 16 possible
  # start/goal pairs with query endpoint probabilities (no symbol extraction).
  logits=self.endpoints(z);e=logits[:,:-1].softmax(-1);query=logits[:,-1].softmax(-1)
  adj=(e[:,:,0,:,None]*e[:,:,1,None,:]).masked_fill(~mask[:,:-1,None,None],0.).amax(1)
  b=len(z);starts=torch.arange(N,device=self.d).repeat(b)
  reach=self.r7.frontiers(adj[:,None].expand(b,N,N,N).reshape(b*N,N,N),starts,depth).reshape(b,N,depth+1,N)
  # E over start and goal of first-arrival probabilities.
  p=(reach*query[:,0,:,None,None]*query[:,1,None,None,:]).sum((1,3)).clamp(0,1)
  dist=torch.cat((p[:,:1],(p[:,1:]-p[:,:-1]).clamp_min(0),1-p[:,-1:]),1)
  return dist,logits,adj
 def predict(self,public,steps=1,previous=None):
  z,mask=self.pack(public)
  if previous is not None:
   old,om=self.pack(previous);require(torch.equal(mask,om),'aligned revised documents required')
   # Revised document is trusted evidence supplied in full, not an oracle
   # graph or selected semantic candidate. Use its latents as memory.
   # Each old slot reads its corresponding evidence slot via native read.
   b,s,w=z.shape
   z=self.refine(old.reshape(b*s,1,w),z.reshape(b*s,1,w),torch.ones(b*s,1,dtype=torch.bool,device=self.d),steps).reshape(b,s,w) if steps else old
  elif steps:z=self.refine(z,z,mask,steps)
  return self.solve(z,mask),z,mask

def target_vectors(teacher,part):
 with torch.no_grad():
  pairs=[(a,b) for a in SYMS for b in SYMS];out={}
  for batch in batches(pairs,32):
   z=teacher.encode([canonical(p) for p in batch]);out.update({p:t.detach() for p,t in zip(batch,z)})
 return out

def latent_loss(z,y):
 # Per-vector scale-normalized squared error plus angular similarity.
 return ((z-y).square().mean(-1)/(y.square().mean(-1).clamp_min(1e-5))).mean()+(1-F.cosine_similarity(z,y,dim=-1)).mean()
def consequence_loss(p,truth):
 y=F.one_hot(truth,p.shape[-1]).to(p.dtype)
 nll=-p.gather(1,truth[:,None]).clamp_min(1e-8).log().mean()
 return nll+(p-y).square().sum(-1).mean()+(p[:,-1]-(truth==U).to(p.dtype)).square().mean()

def calibration(rows):
 n=len(rows); bins=[]
 for i in range(10):
  rr=[r for r in rows if min(9,int(r['confidence']*10))==i]
  if rr:bins.append(dict(bin=i,count=len(rr),confidence=sum(r['confidence'] for r in rr)/len(rr),accuracy=sum(r['correct'] for r in rr)/len(rr)))
 return dict(multiclass_brier=sum(r['brier'] for r in rows)/n,reachability_brier=sum(r['reach_brier'] for r in rows)/n,nll=sum(r['nll'] for r in rows)/n,ece=sum(x['count']*abs(x['confidence']-x['accuracy']) for x in bins)/n,bins=bins)
def endpoint_loss(native,z,pairs):
 y=torch.tensor([idx(p) for p in pairs],device=native.d);return F.cross_entropy(native.endpoints(z).reshape(-1,N),y.reshape(-1))
def teacher_batch(targets,rows,d):
 n=max(len(q.edges) for q in rows);pairs=[[*q.edges,*([q.edges[0]]*(n-len(q.edges))),q.pair] for q in rows]
 y=torch.stack([torch.stack([targets[p] for p in rr]) for rr in pairs]);labels=torch.tensor([[idx(p) for p in rr] for rr in pairs],device=d)
 return y,labels

def replay_loss(native,teacher,targets,rng,old,typed,r7,step):
 # Structured native latent replay plus actual R6/R7 historical task distillation.
 pairs=rng.sample(list(targets),8);z=native.encode([canonical(p) for p in pairs]);y=torch.stack([targets[p] for p in pairs]);loss=latent_loss(z,y)
 if step%4==0 and old and typed:
  if step%8==0:
   rr=[r7.public(q) for q in rng.sample(typed,min(3,len(typed)))]; student=r7.typed_logits(native.core,rr,native.d)
   with torch.no_grad(): ref=r7.typed_logits(teacher.core,rr,native.d)
  else:
   r6=r7.r6;rr=[r6.public(q) for q in rng.sample(old,min(3,len(old)))];student,_=r6.rollout(native.core,rr,native.d,'soft_corrupt')
   with torch.no_grad():ref,_=r6.rollout(teacher.core,rr,native.d,'soft_corrupt')
  loss=loss+F.kl_div(F.log_softmax(student/2,-1),F.softmax(ref/2,-1),reduction='batchmean')*4
 return loss

@torch.no_grad()
def slot_exam(native,rows,targets,bs):
 native.core.eval();detail=[];vectors=[]
 for chunk in batches(rows,bs):
  z=native.encode([r[0] for r in chunk]);vectors.extend(F.normalize(z,dim=-1).cpu());pred=native.endpoints(z).argmax(-1).cpu().tolist();cos=F.cosine_similarity(z,torch.stack([targets[r[1]] for r in chunk]),dim=-1).cpu().tolist()
  for (text,p,kind),guess,c in zip(chunk,pred,cos):detail.append(dict(text=text,target=p,kind=kind,prediction=[SYMS[i] for i in guess],correct=guess==idx(p),cosine=c))
 groups=defaultdict(list)
 for i,(_,pair,kind) in enumerate(rows):groups[(pair,kind)].append(i)
 exact=[];contrast=[]
 for (pair,kind),ids in groups.items():
  if len(ids)<2:continue
  inverse=groups.get((pair[::-1],kind),[])
  exact.append(all(detail[i]['correct'] for i in ids))
  if inverse:
   for i in ids:
    j=next(j for j in ids if j!=i);positive=float(vectors[i]@vectors[j]);negative=max(float(vectors[i]@vectors[k]) for k in inverse);contrast.append(positive>negative)
 return dict(correct=sum(x['correct'] for x in detail),total=len(detail),mean_cosine=sum(x['cosine'] for x in detail)/len(detail),paraphrase_joint=dict(correct=sum(exact),total=len(exact)),latent_inverse_contrast=dict(correct=sum(contrast),total=len(contrast)),details=detail)

@torch.no_grad()
def exam(native,rows,targets,bs,steps=1,full=True):
 native.core.eval();detail=[]
 for chunk in batches(rows,bs):
  public=[q.text for q in chunk];raw,mask=native.pack(public)
  z=native.refine(raw,raw,mask,steps) if steps else raw
  p,e,adj=native.solve(z,mask);pred=p.argmax(-1).tolist();ep=e.argmax(-1).tolist()
  if full:
   p0,e0,_=native.solve(raw,mask);base=p0.argmax(-1).tolist()
   p2,_,_=native.solve(native.refine(raw,raw,mask,2),mask);two=p2.argmax(-1).tolist()
   y,labels=teacher_batch(targets,chunk,native.d);op,_,_=native.solve(y,mask);oracle=op.argmax(-1).tolist()
   updated=[q.corrected_text for q in chunk];ev,em=native.pack(updated);require(torch.equal(mask,em),'correction alignment')
   b,s,w=raw.shape;valid=torch.ones(b*s,1,dtype=torch.bool,device=native.d)
   def refine_with(old,new,k):return native.refine(old.reshape(b*s,1,w),new.reshape(b*s,1,w),valid,k).reshape(b,s,w) if k else old
   rz=refine_with(raw,ev,steps);pr,er,_=native.solve(rz,mask);revised=pr.argmax(-1).tolist();rev_ep=er.argmax(-1).tolist()
   ez=native.refine(ev,ev,em,steps) if steps else ev;pe,_,_=native.solve(ez,em);evidence=pe.argmax(-1).tolist()
   wrong=[Public(tuple(reversed(q.corrected_text.sentences)),q.corrected_text.question) for q in chunk]
   (po,_,_),_,_=native.predict(wrong,steps);ordered=po.argmax(-1).tolist()
   # Inject reproducible noise in the native state, then provide the original
   # text again as independent perceptual input. No teacher target in repair.
   # CPU generator per case avoids batch-size dependent corruption.
   noisy=raw.clone()
   for i,q in enumerate(chunk):
    g=torch.Generator().manual_seed(int(hashlib.sha256(q.id.encode()).hexdigest()[:15],16))
    noise=torch.randn((len(q.edges),w),generator=g).to(native.d)
    noisy[i,:len(q.edges)]+=noise*raw[i,:len(q.edges)].square().mean(-1,keepdim=True).sqrt().clamp_min(1e-5)*.8
   pn,en,_=native.solve(noisy,mask);damaged=pn.argmax(-1).tolist()
   fixed=refine_with(noisy,raw,steps);pf,ef,_=native.solve(fixed,mask);recovered=pf.argmax(-1).tolist()
   noise_before=F.cosine_similarity(noisy[mask],y[mask],dim=-1).mean().item();noise_after=F.cosine_similarity(fixed[mask],y[mask],dim=-1).mean().item()
  for i,q in enumerate(chunk):
   edges_pred=[tuple(SYMS[j] for j in v) for v in ep[i][:len(q.edges)]];qp=tuple(SYMS[j] for j in ep[i][-1]);r=dict(id=q.id,text=asdict(q.text),expected=q.distance,prediction=pred[i],correct=pred[i]==q.distance,query_expected=q.pair,query_prediction=qp,edges_expected=q.edges,edges_prediction=edges_pred,edge_correct=sum(a==b for a,b in zip(q.edges,edges_pred)),edge_total=len(q.edges),confidence=float(p[i].max()),brier=float((p[i]-F.one_hot(torch.tensor(q.distance,device=native.d),p.shape[-1]).to(p.dtype)).square().sum()),reach_brier=float((p[i,-1]-float(q.distance==U)).square()),nll=-math.log(max(1e-8,float(p[i,q.distance]))))
   if full:
    rev=[tuple(SYMS[j] for j in v) for v in rev_ep[i][:len(q.edges)]];changed=next(j for j,(a,b) in enumerate(zip(q.edges,q.correction)) if a!=b)
    r.update(no_refinement=base[i],two_refinement=two[i],structured_oracle=oracle[i],correction_text=asdict(q.corrected_text),corrected_expected=q.corrected_distance,revised=revised[i],evidence_only=evidence[i],reordered=ordered[i],counterfactual_changes=q.distance!=q.corrected_distance,changed_slot_correct=rev[changed]==q.correction[changed],damaged=damaged[i],recovered=recovered[i],corrupted_cosine=float(F.cosine_similarity(noisy[i,:len(q.edges)],y[i,:len(q.edges)],dim=-1).mean()),recovered_cosine=float(F.cosine_similarity(fixed[i,:len(q.edges)],y[i,:len(q.edges)],dim=-1).mean()))
   detail.append(r)
 out=dict(correct=sum(r['correct'] for r in detail),total=len(detail),query_correct=sum(tuple(r['query_expected'])==tuple(r['query_prediction']) for r in detail),edge_correct=sum(r['edge_correct'] for r in detail),edge_total=sum(r['edge_total'] for r in detail),details=detail)
 for key,sub in [('reachable',[r for r in detail if r['expected']!=U]),('unreachable',[r for r in detail if r['expected']==U])]:out[key]=dict(total=len(sub),correct=sum(r['correct'] for r in sub))
 out['calibration']=calibration(detail)
 out['balanced_accuracy']=sum(out[k]['correct']/max(1,out[k]['total']) for k in ('reachable','unreachable'))/2
 if full:
  for k in ('no_refinement','two_refinement','structured_oracle'):out[k]=sum(r[k]==r['expected'] for r in detail)
  for k in ('revised','evidence_only','reordered'):out[k]=sum(r[k]==r['corrected_expected'] for r in detail)
  sub=[r for r in detail if r['counterfactual_changes']];out['counterfactual']=dict(total=len(sub),joint=sum(r['correct'] and r['revised']==r['corrected_expected'] for r in sub),revised_correct=sum(r['revised']==r['corrected_expected'] for r in sub),evidence_only_correct=sum(r['evidence_only']==r['corrected_expected'] for r in sub),changed_slot_correct=sum(r['changed_slot_correct'] for r in detail),changed_slot_total=len(detail))
  damaged=[r for r in detail if r['correct'] and r['damaged']!=r['expected']]
  out['latent_recovery']=dict(damaged_correct=sum(r['damaged']==r['expected'] for r in detail),recovered_correct=sum(r['recovered']==r['expected'] for r in detail),eligible=len(damaged),recovered_from_error=sum(r['recovered']==r['expected'] for r in damaged),mean_corrupted_cosine=sum(r['corrupted_cosine'] for r in detail)/len(detail),mean_recovered_cosine=sum(r['recovered_cosine'] for r in detail)/len(detail))
  out['refinement_gain']=out['correct']-out['no_refinement']
 return out

def compact(x):return {k:v for k,v in x.items() if k!='details'}

def retention(r9,native,models,rows,bs,seed):
 return r9.r007.assess(native.core,models['head'],models['controller'],rows,native.d,bs,tuple(r9.REF['thresholds']['learned']),seed)
def compare_ret(base,new):
 require(len(base['predictions'])==len(new['predictions']),'retention count mismatch');stats=defaultdict(lambda:dict(total=0,base_correct=0,lost=0,gained=0,trace_lost=0,new_wrong=0))
 for a,b in zip(base['predictions'],new['predictions']):
  require((a['group'],a['keys'],a['expected'],a['order'])==(b['group'],b['keys'],b['expected'],b['order']),'retention alignment')
  k=a['keys'][0];s=stats[k];s['total']+=1;s['base_correct']+=int(a['correct']);s['lost']+=int(a['correct'] and not b['correct']);s['gained']+=int(not a['correct'] and b['correct']);s['trace_lost']+=int(a['trace_correct'] is True and b['trace_correct'] is not True);s['new_wrong']+=int((a['correct'] or a.get('abstained',False)) and not b['correct'] and not b.get('abstained',False))
 return dict(stats)
def safe_ret(s):return all(v['lost']==0 and v['trace_lost']==0 and v['new_wrong']==0 for v in s.values())

def retention_sets(r9,seed,groups,excluded=()):
 # Fresh native task fixtures, no exam examples used for gradient updates.
 r=r9.r007;ban=set(excluded);typed=r.typed_dataset(seed,'exam',groups,ban);ban.update(map(r.gh,typed));old=r.old_rows(seed+1,'exam',groups,ban);ban.update(r9.r5.gh(q.edges) for q in old);graph=r9.r006.dataset(seed+2,'exam',groups,ban)
 # Deterministic bounded stratified sample per category, not full historical certification.
 rng=random.Random(seed);return {k:rng.sample(v,min(len(v),64 if k!='graph' else 96)) for k,v in dict(typed=typed,old=old,graph=graph).items()}

def run(a,report):
 import nexus009 as r9
 from nexus.data import TOK
 from nexus.learning import setup,device_for
 from nexus.checkpoint import save
 d=device_for(a.device);setup(a.seed,d,threads=a.threads)
 print('Loading validated HRL + frozen Frontier...',flush=True)
 models,hashes,c=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
 teacher=Native(models['core'],models['head'],r9.r7,TOK,d);core=copy.deepcopy(teacher.core);native=Native(core,models['head'],r9.r7,TOK,d)
 core.requires_grad_(False)
 for block in core.blocks[:4]:block.requires_grad_(True)
 # Freeze token and position tables, and blocks 4..7, and all external heads.
 trainable=[p for p in core.parameters() if p.requires_grad];count=sum(p.numel() for p in core.parameters());require(count==sum(p.numel() for p in teacher.core.parameters()),'architecture changed')
 objective=getattr(a,'objective','decision'); report.update(objective=objective,device=str(d),checkpoint_hashes=hashes,architecture=dict(core_parameters=count,new_parameters=0,trainable_existing=sum(p.numel() for p in trainable),trainable_names=[k for k,p in core.named_parameters() if p.requires_grad],frozen_frontier=True,teacher_only_in_training_and_oracle=True),limitations=['Directed road reachability, fixed A-P alphabet, explicit sentence boundaries and separate natural-language query. No arbitrary English, new entities or free-form answer generation.','Correction receives a full revised document aligned by sentence position; not autonomous evidence acquisition or unrestricted correction.','Existing HRL refinement blocks are repurposed by learning; no claim that Academy 96-D encoder is reused. Curriculum, distillation, replay and checkpoint selection are adapted to native HRL.','Retention is bounded fresh native task sample, not all historical gates. No promotion.'])
 protected={str(a.checkpoints/path):hashes[k] for k,path in r9.CHECKPOINTS.items()};report['protected_before']=protected
 sets,lessons,part=dataset(a.seed,(a.train_graphs,a.dev_graphs,a.exam_graphs));write(a.run/'dataset.json',{k:[asdict(q) for q in rr] for k,rr in sets.items()});write(a.run/'lessons.json',lessons);report['dataset_hashes']={k:digest([asdict(q) for q in rr]) for k,rr in sets.items()};report['natural_pair_split']={k:sorted(v) for k,v in part.items()};report['replay_note']='Canonical latent replay includes all A-P symbol pairs; only natural-language pairs and templates are held out. No natural exam text is used for training.'
 targets=target_vectors(teacher,part);r=r9.r007
 old=r.old_rows(a.seed+100,'train',2,set());typed=r.typed_dataset(a.seed+101,'train',2,set())
 replay_graph_keys={r9.r5.gh(q.edges) for q in old};replay_graph_keys.update(map(r.gh,typed))
 retdev=retention_sets(r9,a.seed+200,1,replay_graph_keys)
 devkeys={r9.r5.gh(q.edges) for q in retdev['old']+retdev['graph']}|{r.gh(q) for q in retdev['typed']}
 retexam=retention_sets(r9,a.seed+300,2,replay_graph_keys|devkeys)
 # Prevent direct structured replay overlap with retention fixtures.
 examkeys={r9.r5.gh(q.edges) for q in retexam['old']+retexam['graph']}|{r.gh(q) for q in retexam['typed']}
 require(not replay_graph_keys.intersection(devkeys|examkeys) and not devkeys.intersection(examkeys),'replay/retention graph overlap')
 baseline_ret=retention(r9,teacher,models,retdev,a.eval_batch,a.seed+200)
 baseline_testret=retention(r9,teacher,models,retexam,a.eval_batch,a.seed+300)
 baseline=exam(native,sets['dev'],targets,a.eval_batch,steps=0,full=False);slots0=slot_exam(native,lessons['dev'],targets,a.eval_batch)
 print('BEFORE DEV',compact(baseline),'SLOTS',compact(slots0),flush=True)
 opt=torch.optim.AdamW(trainable,lr=a.lr,weight_decay=0.,foreach=False,fused=False);rng=random.Random(a.seed+42);history=[];best=None;best_key=None;best_step=0
 # Select using validation only, prioritizing no regression; preserve best
 # observed candidate even if all regress (mark RETENTION_FAILURE).
 for step in range(1,a.align_steps+a.graph_steps+1):
  core.train();opt.zero_grad(set_to_none=True)
  if step<=a.align_steps:
   rr=rng.choices(lessons['train'],k=a.slot_batch);pairs=[x[1] for x in rr];z=native.encode([x[0] for x in rr]);y=torch.stack([targets[p] for p in pairs]);loss=latent_loss(z,y)+.5*endpoint_loss(native,z,pairs)
   # Self-refinement target plus independent reversed-text correction lesson.
   ref=native.refine(z[:,None],z[:,None],torch.ones(len(z),1,dtype=torch.bool,device=d),1)[:,0]
   wrong=native.encode([render(p[::-1],'train',x[2],rng) for p,x in zip(pairs,rr)])
   fix=native.refine(wrong[:,None],z[:,None],torch.ones(len(z),1,dtype=torch.bool,device=d),1)[:,0]
   noisy=z+torch.randn_like(z)*z.detach().square().mean(-1,keepdim=True).sqrt().clamp_min(1e-5)*.8
   denoised=native.refine(noisy[:,None],z[:,None],torch.ones(len(z),1,dtype=torch.bool,device=d),1)[:,0]
   loss=loss+.25*latent_loss(denoised,y)+.125*endpoint_loss(native,denoised,pairs)+.5*(latent_loss(ref,y)+latent_loss(fix,y))+.25*(endpoint_loss(native,ref,pairs)+endpoint_loss(native,fix,pairs))
  else:
   rr=rng.choices(sets['train'],k=a.graph_batch);pub=[q.text for q in rr];(p,e,_),z,mask=native.predict(pub,1);y,labels=teacher_batch(targets,rr,d);truth=torch.tensor([q.distance for q in rr],device=d)
   loss=latent_loss(z[mask],y[mask])+.5*F.cross_entropy(e[mask].reshape(-1,N),labels[mask].reshape(-1))
   if objective=='decision':loss=loss+consequence_loss(p,truth)
   # Correction is trained through native blocks, no symbolic overwrite.
   if step%2==0:
    updated=[Case(q.id,q.correction,q.pair,q.corrected_text,q.corrected_distance) for q in rr];(pc,ec,_),zc,mc=native.predict([q.text for q in updated],1,pub);yc,lc=teacher_batch(targets,updated,d);tc=torch.tensor([q.distance for q in updated],device=d)
    loss=loss+.5*(latent_loss(zc[mc],yc[mc])+F.cross_entropy(ec[mc].reshape(-1,N),lc[mc].reshape(-1)))
    if objective=='decision':loss=loss+.5*consequence_loss(pc,tc)
  loss=loss+a.replay_weight*replay_loss(native,teacher,targets,rng,old,typed,r,step)
  require(torch.isfinite(loss).item(),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(trainable,1.,error_if_nonfinite=True);opt.step()
  if step==1 or step%20==0:print('TRAIN',step,'/',a.align_steps+a.graph_steps,'loss',round(float(loss.detach()),5),flush=True)
  if step%a.eval_every==0 or step in (a.align_steps,a.align_steps+a.graph_steps):
   dev=exam(native,sets['dev'],targets,a.eval_batch,1,False);slots=slot_exam(native,lessons['dev'],targets,a.eval_batch);ret=compare_ret(baseline_ret,retention(r9,native,models,retdev,a.eval_batch,a.seed+200));key=(safe_ret(ret),dev['balanced_accuracy'],slots['correct'],dev['edge_correct'],dev['query_correct'],-dev['calibration']['multiclass_brier'])
   rec=dict(step=step,loss=float(loss.detach()),dev=compact(dev),slots=compact(slots),retention=ret,selection_key=list(key));history.append(rec);write(a.run/'learning_curves.json',history);print('VALIDATION',rec,flush=True)
   if step>a.align_steps and (best_key is None or key>best_key):best=snapshot(core);best_key=key;best_step=step
 require(best is not None,'no trained checkpoint');core.load_state_dict(best);core.eval();report['selected_step']=best_step;report['validation_selection']=list(best_key)
 # Independent exam opened only after final selection; baseline scored on same set.
 before=exam(teacher,sets['exam'],targets,a.eval_batch,0,True);after=exam(native,sets['exam'],targets,a.eval_batch,1,True);sb=slot_exam(teacher,lessons['exam'],targets,a.eval_batch);sa=slot_exam(native,lessons['exam'],targets,a.eval_batch)
 ret=compare_ret(baseline_testret,retention(r9,native,models,retexam,a.eval_batch,a.seed+300));write(a.run/'exam_before.json',before);write(a.run/'exam_after.json',after);write(a.run/'slots_before.json',sb);write(a.run/'slots_after.json',sa);write(a.run/'retention.json',ret)
 report.update(baseline=compact(before),candidate=compact(after),slot_baseline=compact(sb),slot_candidate=compact(sa),retention=ret,protected_unchanged=all(sha(p)==h for p,h in protected.items()))
 gain=(after['correct']-before['correct'])/after['total'];cf=after['counterfactual'];gates=dict(no_architecture_change=True,structured_oracle=after['structured_oracle']/after['total']>=.95,protected_unchanged=report['protected_unchanged'],retention_sample=safe_ret(ret),independent_accuracy=after['correct']/after['total']>=.8,balanced_accuracy=after['balanced_accuracy']>=.8,improvement=gain>=.2,slot_binding=sa['correct']/sa['total']>=.8,query_binding=after['query_correct']/after['total']>=.8,paraphrase_binding=sa['paraphrase_joint']['total']>0 and sa['paraphrase_joint']['correct']/sa['paraphrase_joint']['total']>=.7,correction=cf['total']>0 and cf['joint']/cf['total']>=.7,refinement_positive=after['refinement_gain']>0,latent_recovery_positive=after['latent_recovery']['eligible']>0 and after['latent_recovery']['recovered_from_error']>0 and after['latent_recovery']['mean_recovered_cosine']>after['latent_recovery']['mean_corrupted_cosine'])
 report['gates']=gates;report['status']='RETENTION_FAILURE' if not gates['retention_sample'] else 'ARCHITECTURAL_VIOLATION' if not gates['protected_unchanged'] else 'EXPERIMENTAL_LIMITATIONS' if not gates['structured_oracle'] else 'PASS_BOUNDED_NLSL' if all(gates.values()) else 'PARTIAL_TRANSFER' if gain>0 else 'NO_TRANSFER'
 save(a.run/'candidate_experimental.pt',dict(model=best,config=asdict(c),parent_sha256=hashes['core'],frontier_sha256=hashes['head'],step=best_step,status=report['status'],promoted=False))
 print('BEFORE',compact(before),flush=True);print('AFTER',compact(after),flush=True);print('GATES',gates,'STATUS',report['status'],flush=True)
 if a.console:
  records=[];print('Interactive: enter one directed-road statement per line; empty line ends document. Then ask a natural-language shortest-distance question. quit exits.',flush=True)
  while True:
   try:
    lines=[]
    while True:
     t=input('road> ').strip()
     if t.lower()=='quit':return
     if not t:break
     lines.append(t)
    if not lines:continue
    question=input('question> ').strip()
    if question.lower()=='quit':return
    with torch.no_grad(): (p,e,_),_,_=native.predict([Public(tuple(lines),question)],1)
    guess=int(p[0].argmax()); rec=dict(sentences=lines,question=question,distance=guess,confidence=float(p[0].max()),latent_endpoint_diagnostic=[[SYMS[i] for i in pair] for pair in e[0].argmax(-1).tolist()]);records.append(rec);write(a.run/'human_session.json',records);print(('unreachable (within 15 steps)' if guess==U else str(guess)+' roads'), 'confidence',round(rec['confidence'],3),'diagnostic',rec['latent_endpoint_diagnostic'],flush=True)
   except (EOFError,KeyboardInterrupt):break
   except (RuntimeError,ValueError) as ex:print('Input rejected:',ex,flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--run',type=Path);p.add_argument('--device',choices=['cpu','cuda','auto'],default='auto');p.add_argument('--seed',type=int,default=171701);p.add_argument('--threads',type=int,default=4);p.add_argument('--align-steps',type=int,default=400);p.add_argument('--graph-steps',type=int,default=160);p.add_argument('--slot-batch',type=int,default=8);p.add_argument('--graph-batch',type=int,default=2);p.add_argument('--eval-batch',type=int,default=4);p.add_argument('--eval-every',type=int,default=100);p.add_argument('--train-graphs',type=int,default=192);p.add_argument('--dev-graphs',type=int,default=48);p.add_argument('--exam-graphs',type=int,default=128);p.add_argument('--lr',type=float,default=2e-4);p.add_argument('--replay-weight',type=float,default=2.);p.add_argument('--console',action='store_true');p.add_argument('--objective',choices=['latent','decision'],default='decision');a=p.parse_args()
 require(min(a.align_steps,a.graph_steps,a.slot_batch,a.graph_batch,a.eval_batch,a.eval_every,a.train_graphs,a.dev_graphs,a.exam_graphs,a.threads)>0 and a.lr>0 and a.replay_weight>=0,'invalid settings');stamp=time.time_ns();a.run=a.run or a.checkpoints/f'{STAGE}_{stamp}';a.run.mkdir(parents=True,exist_ok=False)
 report=dict(stage=STAGE,status='RUNNING',configuration={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},source_sha256=sha(Path(__file__)));start=time.time();error=None
 try:run(a,report)
 except BaseException as ex:
  error=ex;report['status']='INTERRUPTED' if isinstance(ex,KeyboardInterrupt) else 'ERROR';report['error']=traceback.format_exc();print(report['error'],flush=True)
 finally:
  report['seconds']=time.time()-start;write(a.run/'summary.json',report);zpath=a.run.parent/f'{STAGE}_report_{stamp}.zip'
  with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
   for f in sorted(a.run.glob('*.json')):z.write(f,f.name)
   z.write(Path(__file__),'source/nexus017r1.py')
  print('REPORT',zpath,flush=True)
 if error is not None:raise error
if __name__=='__main__':main()
