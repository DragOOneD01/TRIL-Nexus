"""013D-A: controlled lexical grounding, not general English understanding.
WordNet noun lexicographer categories; no historical checkpoint writes or network
except explicit --live. Train, Dev and Exam are disjoint by headword and synset.
"""
import argparse, collections, copy, hashlib, io, json, os, random, re, tarfile, time, urllib.request, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from nexus.checkpoint import file_hash, write_json, save
from nexus.learning import setup, device_for

ROOT=Path(__file__).resolve().parent
URL='https://wordnetcode.princeton.edu/3.0/WordNet-3.0.tar.gz'
CLASSES={5:'animal',6:'artifact',8:'body',10:'communication',13:'food',15:'location',18:'person',20:'plant',23:'quantity',27:'substance'}
CODES=tuple(CLASSES); K=len(CODES); SEED=131401; BINS=16384; WORDMAX=64; GLOSSMAX=512; FEATURES=128
ARMS=('word','gloss','joint'); LIMIT=64*1024*1024

def sha(b):return hashlib.sha256(b).hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise ValueError('redirect blocked; use local archive')
def fetch():
    op=urllib.request.build_opener(NoRedirect())
    with op.open(urllib.request.Request(URL,headers={'User-Agent':'TRIL-Nexus/0.13.3'}),timeout=45) as r:
        if r.geturl()!=URL:raise ValueError('unexpected URL')
        data=r.read(LIMIT+1)
    if len(data)>LIMIT:raise ValueError('download too large')
    return data

def archive_data(blob):
    if len(blob)>LIMIT:raise ValueError('archive too large')
    wanted={'data.noun','LICENSE'}; got={}; total=0
    def add(name,size,read):
        nonlocal total
        total+=size
        if total>256*1024*1024:raise ValueError('expanded archive too large')
        name=Path(name.replace('\\','/')).name
        if name not in wanted:return
        if name in got or size>32*1024*1024:raise ValueError('duplicate or oversized member '+name)
        got[name]=read()
        if len(got[name])!=size:raise ValueError('truncated member')
    if zipfile.is_zipfile(io.BytesIO(blob)):
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for i in z.infolist():
                if not i.is_dir():add(i.filename,i.file_size,lambda:z.read(i))
    else:
        with tarfile.open(fileobj=io.BytesIO(blob),mode='r:gz') as t:
            for i in t:
                if i.isfile():add(i.name,i.size,lambda:t.extractfile(i).read())
    if set(got)!=wanted:raise ValueError('need data.noun and LICENSE from WordNet 3.0')
    if b'WordNet 3.0' not in got['LICENSE'] and b'WordNet Release 3.0' not in got['LICENSE']:raise ValueError('expected WordNet 3.0 license')
    return got['data.noun'].decode('ascii'),got['LICENSE']

def parse_nouns(text):
    rows=[]; ids=set()
    for line in text.splitlines():
        if not line or line[0].isspace():continue
        h,sep,g=line.partition('|'); a=h.split()
        if not sep or len(a)<5 or a[2]!='n' or not a[0].isdigit():raise ValueError('bad noun row')
        n=int(a[3],16); code=int(a[1]); offset=a[0]
        if n<1 or len(a)<5+2*n or offset in ids:raise ValueError('bad synset')
        ids.add(offset)
        words=tuple(sorted(set(w.lower().replace('_',' ') for w in a[4:4+2*n:2])))
        gloss=g.strip().split('; "',1)[0].strip()
        rows.append(dict(id=offset,code=code,words=words,gloss=gloss))
    if not rows:raise ValueError('empty noun database')
    return rows

def mask_gloss(gloss,words):
    # Remove explicit self-name mentions; no class labels inserted.
    for w in sorted(words,key=len,reverse=True):
        gloss=re.sub(r'(?<!\w)'+re.escape(w)+r'(?!\w)',' ',gloss,flags=re.I)
    return ' '.join(gloss.lower().split())

def curriculum(rows,seed=SEED,counts=(256,64,64)):
    freq=collections.Counter(w for r in rows for w in r['words']); unique=collections.Counter(mask_gloss(r['gloss'],r['words']) for r in rows)
    groups={c:[] for c in CODES}
    for r in rows:
        if r['code'] not in groups:continue
        ws=[w for w in r['words'] if freq[w]==1 and re.fullmatch(r'[a-z][a-z -]*',w) and len(w.encode())<=WORDMAX]
        g=mask_gloss(r['gloss'],r['words'])
        if not ws or unique[g]!=1 or not 12<=len(g.encode())<=GLOSSMAX or len(re.findall(r'[a-z]+',g))<3:continue
        groups[r['code']].append(dict(id=r['id'],word=min(ws,key=lambda w:(len(w),w)),gloss=g,label=CODES.index(r['code'])))
    rng=random.Random(seed); out={s:[] for s in ('train','dev','exam')}
    for c,rr in groups.items():
        rr.sort(key=lambda r:r['id']);rng.shuffle(rr)
        if len(rr)<sum(counts):raise ValueError(f'insufficient eligible {CLASSES[c]}: {len(rr)} < {sum(counts)}')
        pos=0
        for s,n in zip(out,counts):out[s].extend(rr[pos:pos+n]);pos+=n
    for rr in out.values():rng.shuffle(rr)
    validate(out)
    return out

def validate(data):
    for field in ('id','word','gloss'):
        seen=set()
        for rows in data.values():
            v={r[field] for r in rows}
            if len(v)!=len(rows) or seen&v:raise ValueError('split leakage '+field)
            seen|=v

def word_bytes(w):
    b=w.encode('utf-8')
    if len(b)>WORDMAX:raise ValueError('word too long')
    return [x+1 for x in b]+[0]*(WORDMAX-len(b))
def gloss_features(g):
    words=re.findall(r'[a-z]+|\d+|[^\w\s]',g.lower()); feats=['w:'+w for w in words]+['b:'+a+' '+b for a,b in zip(words,words[1:])]
    if len(feats)>FEATURES:feats=feats[:FEATURES]
    ids=[1+int.from_bytes(hashlib.blake2b(f.encode(),digest_size=8).digest(),'little')%BINS for f in feats]
    return ids+[0]*(FEATURES-len(ids))
def tensors(rows,d):
    return (torch.tensor([word_bytes(r['word']) for r in rows],device=d),torch.tensor([gloss_features(r['gloss']) for r in rows],device=d),torch.tensor([r['label'] for r in rows],device=d))

class Lexical(nn.Module):
    def __init__(self,arm):
        super().__init__();self.arm=arm
        self.byte=nn.Embedding(257,32,padding_idx=0);self.conv=nn.Conv1d(32,64,3,padding=1)
        self.gloss=nn.Embedding(BINS+1,64,padding_idx=0)
        self.head=nn.Sequential(nn.Linear(128,96),nn.GELU(),nn.LayerNorm(96),nn.Linear(96,K))
    def forward(self,w,g):
        wm=w.ne(0);gm=g.ne(0)
        x=F.gelu(self.conv(self.byte(w).transpose(1,2)))
        x=x.masked_fill(~wm[:,None,:],-1e4).amax(2);x=torch.where(wm.any(1,keepdim=True),x,torch.zeros_like(x))
        y=self.gloss(g).sum(1)/gm.sum(1,keepdim=True).clamp_min(1).sqrt()
        if self.arm=='word':y=torch.zeros_like(y)
        if self.arm=='gloss':x=torch.zeros_like(x)
        return self.head(torch.cat((x,y),1))

@torch.no_grad()
def predict(model,ts):
    model.eval();out=[]
    for w,g in zip(ts[0].split(128),ts[1].split(128)):
        p,i=model(w,g).softmax(1).max(1);out.extend(zip(i.tolist(),p.tolist()))
    return out

def metrics(rows,pred,threshold=0.):
    n=len(rows); correct=sum(i==r['label'] and p>=threshold for r,(i,p) in zip(rows,pred)); accepted=sum(p>=threshold for i,p in pred)
    per={CLASSES[c]:sum(i==r['label'] and p>=threshold for r,(i,p) in zip(rows,pred) if r['label']==j)/max(1,sum(r['label']==j for r in rows)) for j,c in enumerate(CODES)}
    return dict(n=n,correct=correct,wrong=accepted-correct,abstain=n-accepted,accuracy=correct/n,coverage=accepted/n,selective_accuracy=correct/max(1,accepted),per_class=per)

def calibrate(rows,pred):
    options=[(t,metrics(rows,pred,t)) for t in (0.,.5,.6,.7,.8,.85,.9,.95,.97,.99,1.01)]
    valid=[(t,m) for t,m in options if m['coverage']>=.30 and m['selective_accuracy']>=.90]
    return max(valid,key=lambda x:(x[1]['correct'],-x[1]['wrong'],x[0]))[0] if valid else 1.01

def renamed(rows,seed):
    # Same evidence under arbitrary new names; names independent of labels.
    rng=random.Random(seed);return [dict(r,word='zq'+''.join(rng.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(13))) for r in rows]
def swapped(rows,seed):
    rng=random.Random(seed);by={j:[r for r in rows if r['label']==j] for j in range(K)}
    return [dict(r,gloss=(q:=rng.choice(by[(r['label']+1)%K]))['gloss'],label=q['label']) for r in rows]

def train(arm,data,ts,d,steps,root):
    setup(SEED,d); model=Lexical(arm).to(d);opt=torch.optim.AdamW(model.parameters(),lr=.002,foreach=False); gen=torch.Generator().manual_seed(SEED); best=None; history=[]
    w,g,y=ts['train'];freq=max(1,steps//8)
    for step in range(1,steps+1):
        model.train();idx=torch.randint(len(y),(64,),generator=gen).to(d);x=w[idx];v=g[idx]
        if arm=='joint':
            # Definition-supported learning; independent masking prevents spelling shortcut.
            mask=torch.rand(64,generator=gen).to(d)<.5;x=x.masked_fill(mask[:,None],0)
        opt.zero_grad(set_to_none=True);loss=F.cross_entropy(model(x,v),y[idx]);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%freq==0 or step==steps:
            p=predict(model,ts['dev']);m=metrics(data['dev'],p);score=m['correct'];history.append(dict(step=step,loss=float(loss.detach()),dev=m));print(arm,step,score,'/',len(data['dev']),flush=True)
            if best is None or score>best[0]:best=(score,step,{k:v.detach().cpu().clone() for k,v in model.state_dict().items()})
    model.load_state_dict(best[2]); pred=predict(model,ts['dev']);t=calibrate(data['dev'],pred);root.mkdir();save(root/'selected.pt',dict(arm=arm,state=best[2],threshold=t,classes=CLASSES,step=best[1]));write_json(root/'training.json',history)
    return model,t,history

def fixture():
    # Explicitly artificial; cannot pass a real WordNet examination.
    return [dict(id=str(c*10000+i),code=c,words=(f'zz{chr(97+j)}{chr(97+i//26)}{chr(97+i%26)}',),gloss=f'{CLASSES[c]} sample educational description number {i}') for j,c in enumerate(CODES) for i in range(16)]

def lookup_without_evidence(word,known):
    return known.get(word)

def checkpoint_hashes(root):
    names=['NEXUS-007/replay/selected.pt','NEXUS-005R7/frontier_deep/selected.pt','NEXUS-006/controller.pt','NEXUS-008/verifier.pt','NEXUS-011/factorized/selected.pt']
    return {n:file_hash(root/n) if (root/n).is_file() else None for n in names}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DA'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--steps',type=int,default=1024);p.add_argument('--audit-only',action='store_true');g=p.add_mutually_exclusive_group();g.add_argument('--live',action='store_true');g.add_argument('--wordnet',type=Path);g.add_argument('--smoke',action='store_true');a=p.parse_args(argv)
    if not 1<=a.steps<=4096:p.error('steps must be 1..4096')
    d=device_for(a.device);setup(SEED,d)
    if a.audit_only:
        model=Lexical('joint').to(d);print(json.dumps(dict(device=str(d),parameters=sum(x.numel() for x in model.parameters()),byte_distinct=word_bytes('boundaries')!=word_bytes('borders'),checkpoint_hashes=checkpoint_hashes(a.checkpoints))));return
    if not (a.live or a.wordnet or a.smoke):p.error('choose --live, --wordnet or --smoke')
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False);started=time.perf_counter();before=checkpoint_hashes(a.checkpoints)
    if d.type=='cuda':torch.cuda.reset_peak_memory_stats(d)
    if a.smoke:rows=fixture(); counts=(8,4,4); source={'kind':'synthetic_fixture'}
    else:
        if not a.live and a.wordnet.stat().st_size>LIMIT:raise ValueError('archive too large')
        blob=fetch() if a.live else a.wordnet.read_bytes(); text,license=archive_data(blob);rows=parse_nouns(text);counts=(256,64,64);source={'kind':'WordNet 3.0','url':URL if a.live else None,'archive_sha256':sha(blob),'data_sha256':sha(text.encode('ascii')),'records':len(rows)}
        (root/'WORDNET-LICENSE.txt').write_bytes(license);(root/'wordnet_source.archive').write_bytes(blob)
    data=curriculum(rows,counts=counts);ts={k:tensors(v,d) for k,v in data.items()};write_json(root/'curriculum.json',data)
    trained={};dev={}
    for arm in ARMS:
        model,t,h=train(arm,data,ts,d,a.steps,root/arm);trained[arm]=(model,t);dev[arm]=metrics(data['dev'],predict(model,ts['dev']))
    # Candidate chosen only on Dev, never on Exam; word-only is a diagnostic control.
    selected=max(('gloss','joint'),key=lambda a:(dev[a]['correct'],a=='gloss'));write_json(root/'selection.json',dict(selected=selected,dev=dev))
    known={r['word']:r['label'] for r in data['train']};exam=data['exam'];nonce=renamed(exam,SEED+1);counter=swapped(exam,SEED+2)
    testsets={'exam':exam,'nonce':nonce,'counterfactual':counter,'train_recall':data['train']};tt={k:tensors(v,d) for k,v in testsets.items()};results={};predictions={}
    for arm,(model,t) in trained.items():
        results[arm]={};predictions[arm]={}
        for name,rr in testsets.items():
            pp=predict(model,tt[name]);results[arm][name]=metrics(rr,pp);predictions[arm][name]=[dict(id=r['id'],label=r['label'],prediction=i,confidence=conf) for r,(i,conf) in zip(rr,pp)]
            if name=='exam':results[arm]['selective']=metrics(rr,pp,t)
        results[arm]['threshold']=t
    # No evidence -> abstention for every unknown word, not a neural achievement.
    unknown_rejected=sum(lookup_without_evidence(r['word'],known) is None for r in exam);r=results[selected]; word=results['word']['exam']['accuracy']
    criteria={'real_wordnet':not a.smoke,'split_integrity':True,'open_bytes':word_bytes('borders')!=word_bytes('boundaries'),'definition_accuracy':r['exam']['accuracy']>=.65,'min_class_accuracy':min(r['exam']['per_class'].values())>=.40,'evidence_advantage':r['exam']['accuracy']>=word+.15,'renaming':r['nonce']['accuracy']>=.60,'counterfactual':r['counterfactual']['accuracy']>=.60,'selective_accuracy':r['selective']['selective_accuracy']>=.90,'selective_coverage':r['selective']['coverage']>=.30,'unknown_without_evidence':unknown_rejected==len(exam),'original_checkpoints_unchanged':before==checkpoint_hashes(a.checkpoints)}
    write_json(root/'exam_predictions.json',predictions);write_json(root/'manifest.json',dict(source=source,seed=SEED,steps=a.steps,device=str(d),checkpoints=before,counts={k:len(v) for k,v in data.items()},source_hashes={p.name:file_hash(p) for p in (Path(__file__),ROOT/'tests/test_nexus013da.py')}))
    summary=dict(pass_all=all(criteria.values()),criteria=criteria,selected=selected,results=results,unknown_no_evidence_abstain=unknown_rejected,lookup_train_correct=len(known),lookup_exam_abstain=len(exam),seconds=time.perf_counter()-started,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,parameters=sum(p.numel() for p in trained[selected][0].parameters()),output_hashes={p.relative_to(root).as_posix():file_hash(p) for p in root.rglob('*') if p.is_file() and p.name!='wordnet_source.archive'})
    write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-013DA_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file() and f.name!='wordnet_source.archive':z.write(f,f.relative_to(root).as_posix())
        for f in (Path(__file__),ROOT/'tests/test_nexus013da.py',ROOT/'NEXUS-013DA.md'):z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'SELECTED',selected,'REPORT',report)
if __name__=='__main__':main()
