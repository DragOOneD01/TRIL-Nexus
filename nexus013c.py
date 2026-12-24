"""013C: bounded candidate education from the verified 013B curriculum.
No network, no self-promotion. Train and select on Train/Dev only. Geographic
questions use learned intent/order, explicit roster binding and integer extraction.
The frozen graph core computes answers; curriculum distances never train parser.
"""
import argparse, copy, itertools, json, random, re, time, zipfile
from collections import Counter
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
import nexus013b as b
from nexus.checkpoint import file_hash, write_json, save
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem
sem=b.sem; r9=b.r9; a13=b.a13; ROOT=b.ROOT
SEED=139013; MAXLEN=sem.MAXLEN; OPS=('reject','distance','reachability','within'); ARMS=('full','replay','expansion')
THRESHOLD=.8
REJECT={'op':'reject'}

def read_json(p):return json.loads(p.read_text(encoding='utf-8'))
def read_rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s]
def plain(x):return json.loads(json.dumps(x))

def load_curriculum(root,memory,diagnostic=False):
    summary=read_json(root/'summary.json'); manifest=read_json(root/'manifest.json'); plan=read_json(root/'curriculum.json')
    if not diagnostic and (not summary['pass_all'] or manifest['diagnostic_oracle'] or plan['action']!='prepare_semantic_candidate'):raise ValueError('013B not approved for candidate education')
    for name,h in summary['output_hashes'].items():
        if Path(name).name!=name or file_hash(root/name)!=h:raise ValueError('curriculum file hash mismatch '+name)
    for name,h in manifest['source_hashes'].items():
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or file_hash(p)!=h:raise ValueError('013B source mismatch '+name)
    known,hashes=b.restore(memory)
    if hashes!=plan['source_hashes'] or hashes!=manifest['memory_hashes']:raise ValueError('013A memory mismatch')
    if b.alias_table(memory)!=plan['aliases']:raise ValueError('roster mismatch')
    expected=b.make_rows(plan['aliases'],manifest['seed']);b.validate_splits(expected);worlds=b.teacher_worlds(known)
    data={}
    for split in ('train','dev','exam'):
        rr=[r for r in expected[split] if split!='train' or r['family'] in plan['selected']]
        inputs=read_rows(root/f'{split}_inputs.jsonl');labels=read_rows(root/f'{split}_labels.jsonl')
        if inputs!=plain([b.public(r) for r in rr]) or labels!=plain([dict(id=r['id'],label=r['label'],program=r['program'],family=r['family'],grounding=b.grounding(r,worlds)) for r in rr]):raise ValueError('curriculum reconstruction mismatch '+split)
        data[split]=(inputs,labels)
    return data,worlds,manifest,summary['output_hashes'],hashes

def tokenize(row):
    names=dict(zip(row['roster'],list(row['entity_codes'])+[None]*(16-len(row['entity_codes']))));text=' | '.join(row['parts']).lower()
    words=re.findall(r'[a-z]+|[0-9]+|[^\w\s]',text)
    if ''.join(words)!=re.sub(r'\s+','',text) or '@' in words:return (),(),()
    ts=[];mentions=[];nums=[]
    for w in words:
        if w in names:ts.append('@');mentions.append(names[w])
        elif w.isdecimal():ts.append('#number');nums.append(int(w) if len(w)<=2 else -1)
        else:ts.append(w)
    return tuple(ts),tuple(mentions),tuple(nums)

def vocabulary(rows):
    voc=dict(sem.VOC);n=len(voc)+2
    for w in sorted({'#unknown','#number'}|{w for r in rows for w in tokenize(r)[0]}-set(voc)):
        if w not in voc:voc[w]=n;n+=1
    return voc

def encode(row,voc):
    ts,ms,nums=tokenize(row)
    if not ts or len(ts)>MAXLEN or len(ms)!=2 or None in ms or ms[0]==ms[1]:return None,ms,nums
    return [voc.get(t,voc['#unknown']) for t in ts]+[0]*(MAXLEN-len(ts)),ms,nums

class Candidate(nn.Module):
    def __init__(self,old,voc,expansion=False):
        super().__init__();self.old=copy.deepcopy(old);self.old.requires_grad_(not expansion)
        self.branch=copy.deepcopy(old).requires_grad_(True) if expansion else None
        self.extra=nn.Embedding(len(voc)-len(sem.VOC),64);self.intent=nn.Sequential(nn.LayerNorm(64),nn.Linear(64,len(OPS)));self.order=nn.Sequential(nn.LayerNorm(64),nn.Linear(64,2))
        self.voc=voc
    def forward(self,x):
        e=self.old if self.branch is None else self.branch;v=len(sem.VOC)+2;new=x>=v;mask=x==0
        h=torch.where(new.unsqueeze(-1),self.extra((x-v).clamp_min(0)),e.syn(e.syntax_map[x.masked_fill(new,0)]))
        h=e.net(h+e.pos,src_key_padding_mask=mask);h=(h*~mask.unsqueeze(-1)).sum(1)/(~mask).sum(1,keepdim=True).clamp_min(1)
        return self.intent(h),self.order(h)

def tensorize(rows,voc,d):
    enc=[encode(r,voc)[0] for r in rows];idx=[i for i,x in enumerate(enc) if x is not None];return idx,torch.tensor([enc[i] for i in idx],device=d,dtype=torch.long).reshape(-1,MAXLEN)

def compile_program(op,order,ms,nums):
    if op=='reject' or len(ms)!=2 or None in ms or ms[0]==ms[1]:return dict(REJECT)
    if op not in OPS or order not in (0,1):return dict(REJECT)
    if op=='within' and (len(nums)!=1 or not 1<=nums[0]<=4):return dict(REJECT)
    if op!='within' and nums:return dict(REJECT)
    out=dict(op=op,start=ms[order],goal=ms[1-order])
    if op=='within':out['limit']=nums[0]
    return out

@torch.no_grad()
def predict(model,rows,d):
    model.eval();inds,x=tensorize(rows,model.voc,d);out=[(dict(REJECT),0.) for _ in rows]
    for off in range(0,len(inds),256):
        a,b0=model(x[off:off+256]);p,i=a.softmax(-1).max(-1);q,j=b0.softmax(-1).max(-1)
        for k,op,order,pc,qc in zip(inds[off:off+256],i.tolist(),j.tolist(),p.tolist(),q.tolist()):
            conf=pc if op==0 else pc*qc
            _,ms,nums=encode(rows[k],model.voc)
            out[k]=(compile_program(OPS[op],order,ms,nums) if conf>=THRESHOLD else dict(REJECT),conf)
    return out

def metrics(labels,preds):
    out={f:Counter(total=0,correct=0,wrong_accept=0,rejected=0) for f in ('all',*b.FAMILIES)}
    for l,(p,_) in zip(labels,preds):
        for f in ('all',l['family']):
            s=out[f];s['total']+=1;s['correct']+=p==l['program'];s['wrong_accept']+=p['op']!='reject' and p!=l['program'];s['rejected']+=p['op']=='reject'
    return {f:dict(s) for f,s in out.items()}

def retention(rows,base,pred):
    return dict(total=len(rows),correct=sum(p[0]==r.label for r,p in zip(rows,pred)),baseline_correct=sum(p[0]==r.label for r,p in zip(rows,base)),lost=sum(x[0]==r.label and y[0]!=r.label for r,x,y in zip(rows,base,pred)),wrong_accept=sum(p[0]!='reject' and p[0]!=r.label for r,p in zip(rows,pred)))

def rank(m,ret):
    # Select exclusively on Dev; prioritize no loss and no wrong acceptance.
    coverage=min(m[f]['correct']/max(1,m[f]['total']) for f in b.FAMILIES)
    return (ret['lost']==0,m['all']['wrong_accept']==0,coverage,m['all']['correct'],-ret['lost'],-m['all']['wrong_accept'])

def train(arm,old,data,legacy_train,legacy_dev,legacy_base,voc,d,steps,root):
    torch.manual_seed(SEED);model=Candidate(old,voc,arm=='expansion').to(d);opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=.0008,foreach=False,fused=False);rng=random.Random(SEED);rr=random.Random(SEED+1)
    rows,labels=data['train'];idx,x=tensorize(rows,voc,d)
    if len(idx)!=len(rows):raise ValueError('unencodable training example')
    y=torch.tensor([OPS.index(l['program']['op']) for l in labels],device=d);order=torch.tensor([int(l['label'].endswith('21')) for l in labels],device=d)
    _,lx=sem.tensorize(legacy_train,d);ly=torch.tensor([sem.LABELS.index(r.label) for r in legacy_train],device=d)
    best=None;key=None;log=[];selected=0
    for step in range(1,steps+1):
        model.train();inds=rng.choices(range(len(rows)),k=64);a,o=model(x[inds]);t=y[inds];mask=t!=0;loss=F.cross_entropy(a,t)+(F.cross_entropy(o[mask],order[inds][mask]) if mask.any() else o.sum()*0)
        if arm=='replay':
            ii=rr.choices(range(len(legacy_train)),k=32);loss=loss+model.old.loss(lx[ii],ly[ii])
        opt.zero_grad(set_to_none=True);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%128==0 or step==steps:
            dm=metrics(data['dev'][1],predict(model,data['dev'][0],d));ret=retention(legacy_dev,legacy_base,sem.predict(model.old,legacy_dev,d,.8));rk=rank(dm,ret);log.append(dict(step=step,loss=float(loss.detach()),geo=dm,retention=ret));print('TRAIN',arm,step,dm['all'],ret,flush=True)
            if key is None or rk>key:key=rk;selected=step;best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best);model.eval();p=root/arm;p.mkdir();save(p/'selected.pt',dict(schema=1,arm=arm,vocab=voc,ops=list(OPS),threshold=THRESHOLD,selected_step=selected,model=best,original_parser_sha=b.PARSER_SHA,promotion_authorized=False));write_json(p/'training.json',log)
    return model,selected,log[-1]['step']

def execute(rows,preds,worlds,models,d,bs,oracle):
    jobs=[];keys={};out=[]
    for r,(p,_) in zip(rows,preds):
        if p['op']=='reject':continue
        scope=r['scope'];m,lo,hi=worlds[scope];key=(scope,p['start'],p['goal'])
        if key not in keys:
            keys[key]=len(jobs)
            for es in (lo,hi):jobs.append(r9.r7.Input(scope,es,m[p['start']],m[p['goal']],'curriculum',len(m),'base'))
    values=a13.solve(models,jobs,d,bs,oracle)
    if len(values)!=len(jobs):raise RuntimeError('incomplete inference')
    for r,(p,_) in zip(rows,preds):
        if p['op']=='reject':out.append({'status':'unsupported'});continue
        i=keys[(r['scope'],p['start'],p['goal'])];out.append(b.answer(p['op'],tuple(values[i:i+2]),p.get('limit')))
    return out

def evaluate(rows,labels,preds,answers):
    stats=metrics(labels,preds);details=[];wrong=0;joint=0
    for r,l,(p,c),a in zip(rows,labels,preds,answers):
        ok=p==l['program'] and a==l['grounding'];bad=not ok and p['op']!='reject' and a['status']!='unknown';joint+=ok;wrong+=bad
        details.append(dict(id=r['id'],scope=r['scope'],parts=r['parts'],family=l['family'],program=p,expected=l['program'],confidence=c,answer=a,expected_answer=l['grounding'],joint_correct=ok,wrong=bad))
    return dict(semantic=stats,joint_correct=joint,wrong=wrong,total=len(rows)),details

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-013C'));ap.add_argument('--curriculum-from',type=Path,default=Path('runs/NEXUS-013B'));ap.add_argument('--replay-from',type=Path,default=Path('runs/NEXUS-013A'));ap.add_argument('--checkpoints',type=Path,default=Path('runs'));ap.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');ap.add_argument('--eval-batch',type=int,default=8);ap.add_argument('--audit-only',action='store_true');ap.add_argument('--diagnostic-oracle',action='store_true');ap.add_argument('--steps',type=int,default=768);a=ap.parse_args(argv);a.small=False
    if a.steps<1 or a.eval_batch<1 or (not a.diagnostic_oracle and a.steps!=768):ap.error('production requires 768 updates and positive batch')
    d=device_for(a.device);setup(SEED,d);reset_mem(d);start=time.perf_counter()
    if a.audit_only:
        aliases={c:'country'+c.lower() for c in set(itertools.chain.from_iterable(a13.SCOPES.values()))};rows=b.make_rows(aliases);voc=vocabulary([b.public(r) for r in rows['train']]);old=b.parser_load(None,d,True);m=Candidate(old,voc,True).to(d);assert len(predict(m,[b.public(r) for r in rows['dev'][:8]],d))==8;print('AUDIT PASS');return
    data,worlds,manifest,input_hashes,memory_hashes=load_curriculum(a.curriculum_from,a.replay_from,a.diagnostic_oracle)
    models,hashes=(None,{}) if a.diagnostic_oracle else r9.load_models(a,d)[:2];old=b.parser_load(a.checkpoints/b.PARSER_PATH,d,a.diagnostic_oracle)
    if not a.diagnostic_oracle:
        hashes['semantic']=file_hash(a.checkpoints/b.PARSER_PATH)
        if hashes!=manifest['checkpoints']:raise ValueError('013B checkpoint mismatch')
    root=a.run;root.mkdir(parents=True,exist_ok=False);voc=vocabulary(data['train'][0]);lt=sem.examples(SEED+1,'train',4096);ld=sem.examples(SEED+2,'dev',1040);lb=sem.predict(old,ld,d,.8)
    candidates={};steps={}
    for arm in ARMS:candidates[arm],steps[arm],_=train(arm,old,data,lt,ld,lb,voc,d,a.steps,root)
    # Select strategy on Dev BEFORE exam evaluation. No promotion without approval.
    dev={arm:dict(geo=metrics(data['dev'][1],predict(m,data['dev'][0],d)),retention=retention(ld,lb,sem.predict(m.old,ld,d,.8))) for arm,m in candidates.items()}
    selected=max(ARMS,key=lambda k:rank(dev[k]['geo'],dev[k]['retention']));write_json(root/'selection.json',dict(selected=selected,steps=steps,dev=dev,promotion_authorized=False))
    rows,labels=data['exam'];legacy=sem.examples(SEED+3,'exam',2080)+sem.unsupported_probes(SEED+4)+sem.examples(SEED+1000003,'exam',2080)+sem.unsupported_probes(SEED+1000004);base=sem.predict(old,legacy,d,.8)
    results={};logs=[];retlogs=[]
    for arm,m in [('base',None),*candidates.items()]:
        pred=b.old_parse(old,rows,d) if m is None else predict(m,rows,d)
        if m is None:pred=[(p,min([x['confidence'] for x in det],default=0.)) for p,det in pred]
        answers=execute(rows,pred,worlds,models,d,a.eval_batch,a.diagnostic_oracle);s,detail=evaluate(rows,labels,pred,answers);lp=base if m is None else sem.predict(m.old,legacy,d,.8);s['retention']=retention(legacy,base,lp);results[arm]=s;logs.extend(dict(arm=arm,**x) for x in detail);retlogs.extend(dict(arm=arm,text=r.text,roster=r.roster,expected=r.label,prediction=p[0],confidence=p[1],baseline=q[0]) for r,p,q in zip(legacy,lp,base));print('EXAM',arm,s,flush=True)
    r9.jsonl(root/'exam_predictions.jsonl',logs);r9.jsonl(root/'legacy_predictions.jsonl',retlogs)
    for name,h in input_hashes.items():
        if file_hash(a.curriculum_from/name)!=h:raise RuntimeError('curriculum changed')
    if b.restore(a.replay_from)[1]!=memory_hashes:raise RuntimeError('memory changed')
    for k,h in hashes.items():
        if file_hash(a.checkpoints/(b.PARSER_PATH if k=='semantic' else r9.CHECKPOINTS[k]))!=h:raise RuntimeError('checkpoint changed '+k)
    chosen=results[selected];sm=chosen['semantic'];checks=dict(all_families_95=all(sm[f]['correct']>=.95*sm[f]['total'] for f in b.FAMILIES),zero_wrong_program=sm['all']['wrong_accept']==0,integrated_95=chosen['joint_correct']>=.95*chosen['total'],zero_wrong_answer=chosen['wrong']==0,zero_legacy_loss=chosen['retention']['lost']==0,legacy_98=chosen['retention']['correct']>=.98*chosen['retention']['total'],originals_unchanged=True,dev_only_selection=True)
    sources={f.relative_to(ROOT).as_posix():file_hash(f) for f in itertools.chain(ROOT.glob('*.py'),ROOT.glob('*.json'),(ROOT/'nexus').rglob('*.py'),(ROOT/'tests').rglob('*.py')) if f.is_file()}
    write_json(root/'manifest.json',dict(seed=SEED,device=str(d),checkpoints=hashes,curriculum_hashes=input_hashes,memory_hashes=memory_hashes,source_hashes=sources,diagnostic_oracle=a.diagnostic_oracle,network_requests=0))
    write_json(root/'summary.json',dict(pass_all=not a.diagnostic_oracle and len(hashes)==5 and all(checks.values()),selected=selected,checks=checks,results=results,parameters={k:sum(p.numel() for p in m.parameters()) for k,m in candidates.items()},trainable={k:sum(p.numel() for p in m.parameters() if p.requires_grad) for k,m in candidates.items()},seconds=time.perf_counter()-start,memory=mem(d),promotion_authorized=False,output_hashes={f.relative_to(root).as_posix():file_hash(f) for f in root.rglob('*') if f.is_file()}))
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('SELECTED',selected,'CHECKS',checks,'REPORT',report,'PASS',not a.diagnostic_oracle and len(hashes)==5 and all(checks.values()),flush=True)
if __name__=='__main__':main()
