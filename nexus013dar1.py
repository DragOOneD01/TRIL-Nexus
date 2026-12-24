"""013D-A-R1: mastery-gated conceptual education, fresh WordNet examination.
Controlled English -> natural noun glosses. Not general English comprehension.
Historical runs read-only; no network unless --live is specified.
"""
import argparse, collections, hashlib, itertools, json, random, re, time, zipfile
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
import nexus013da as prev
from nexus.checkpoint import file_hash, write_json, save
from nexus.learning import setup, device_for

ROOT=Path(__file__).resolve().parent
SEED=131411; K=prev.K; TOKENS=96; WBINS=8192; CBINS=4096; CHAR=12
SPLITS=('train','dev','exam'); LEVELS=('anchors','relations','composition','wordnet')
ARMS=('direct_hier','progressive_flat','progressive_hier')
# Explicit teacher-provided meanings in the educational senses, not universal word senses.
ANCHORS=(('animal','dog','horse','eagle','fish','cat','lion','rabbit'),
 ('artifact','chair','hammer','table','tool','bottle','engine','spoon'),
 ('body','hand','heart','finger','lung','elbow','knee','tongue'),
 ('communication','message','signal','request','warning','greeting','announcement','reply'),
 ('food','bread','cheese','soup','cake','rice','butter','meal'),
 ('location','city','region','village','island','valley','town','country'),
 ('person','teacher','doctor','farmer','worker','student','sailor','actor'),
 ('plant','oak','grass','rose','tree','fern','moss','shrub'),
 ('quantity','kilogram','litre','dozen','meter','gram','gallon','ton'),
 ('substance','water','iron','oxygen','copper','gold','sand','salt'))
ANCHOR_MEMORY={w:j for j,ws in enumerate(ANCHORS) for w in ws}
assert len(ANCHOR_MEMORY)==sum(map(len,ANCHORS))

def h(s,n):return 1+int.from_bytes(hashlib.blake2b(s.encode('utf-8'),digest_size=8).digest(),'little')%n

def tokenize(s):return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*|[^\w\s]",s.lower(),flags=re.UNICODE)

def char_ids(w):
    s='^'+w+'$'; gs=[s[i:i+3] for i in range(max(1,len(s)-2))]
    if len(gs)>CHAR:gs=gs[:CHAR//2]+gs[-CHAR//2:]
    return [h(g,CBINS) for g in gs]+[0]*(CHAR-len(gs))

def foundation(seed=SEED,smoke=False):
    rng=random.Random(seed); out={l:{s:[] for s in SPLITS} for l in LEVELS[:3]}
    def add(l,s,g,y,group):
        rows=out[l][s];rows.append(dict(id=f'{l}:{s}:{len(rows)}',word='unseen name',gloss=g,label=y,group=group))
    # Known words, distinct phrasings. This is anchor retention, not unseen-word mastery.
    forms={'train':('{}','a {}','one {}','the {}','a single {}','this {}','it is a {}','this is the {}'),
           'dev':('one single {}','this is a {}'), 'exam':('the single {}','this is one {}')}
    for y,words in enumerate(ANCHORS):
        for w in words:
            for s,fs in forms.items():
                for f in fs:add('anchors',s,f.format(w),y,w)
    # Split unordered anchor pairs before rendering both semantic orientations.
    # Role reversal and distractors occur in every split. Exam pairs never trained.
    f1=('a {a} near a {b}','near a {b} there is a {a}', 'a {a} with a {b} nearby')
    f2=('a {a} not a {b}', 'not a {b} but a {a}', 'a {a} rather than a {b}', 'rather than a {b} it is a {a}')
    for c,d in itertools.combinations(range(K),2):
        pairs=list(itertools.product(ANCHORS[c],ANCHORS[d]));rng.shuffle(pairs)
        for s,ps in zip(SPLITS,(pairs[:4],pairs[4:5],pairs[5:6]) if smoke else (pairs[:24],pairs[24:30],pairs[30:36])):
            for x,y in ps:
                group='|'.join(sorted((x,y)))
                for a,b,k in ((x,y,c),(y,x,d)):
                    for f in f1:add('relations',s,f.format(a=a,b=b),k,group)
                    for f in f2:add('composition',s,f.format(a=a,b=b),k,group)
    # Additional compositional templates use words already taught in this lesson.
    # Held-out template combinations test more than pair memorization.
    for s,forms2 in [('train',('a {a} but not a {b}', 'it is a {a} rather than a {b}')),
                     ('dev',('it is not a {b} but a {a}',)),
                     ('exam',('it is a {a} but not a {b}',))]:
        base=[r for r in out['composition'][s] if r['gloss'].startswith('a ') and ' not a ' in r['gloss']]
        for r in base:
            a,b=r['gloss'][2:].split(' not a ')
            for f in forms2:add('composition',s,f.format(a=a,b=b),r['label'],r['group'])
    for d in out.values():
        for rr in d.values():rng.shuffle(rr)
    validate_foundation(out);return out

def validate_foundation(out):
    for l,d in out.items():
        seen=set();groups=set()
        for s in SPLITS:
            rr=d[s]; vals={r['gloss'] for r in rr};g={r['group'] for r in rr}
            if len(vals)!=len(rr) or seen&vals:raise ValueError('definition overlap '+l)
            if l!='anchors' and groups&g:raise ValueError('pair overlap '+l)
            seen|=vals;groups|=g

def historical(path):
    data=json.loads(path.read_text(encoding='utf-8'));prev.validate(data)
    if set(data)!=set(SPLITS):raise ValueError('expected 013DA curriculum')
    return {f:{r[f] for rr in data.values() for r in rr} for f in ('id','word','gloss')}

def natural(rows,ban,seed=SEED,smoke=False):
    # Prefer globally monosemous headwords, but allow sense-specific glosses with
    # polysemous lemmas. Each selected headword occurs only once across all splits.
    freq=collections.Counter(w for r in rows for w in r['words']);unique=collections.Counter(prev.mask_gloss(r['gloss'],r['words']) for r in rows)
    groups={c:[] for c in prev.CODES}; candidates={c:[] for c in prev.CODES}
    for r in rows:
        if r['code'] not in groups or r['id'] in ban['id'] or set(r['words'])&ban['word']:continue
        ws=[w for w in r['words'] if w not in ANCHOR_MEMORY and re.fullmatch(r'[a-z][a-z -]*',w) and len(w.encode())<=prev.WORDMAX]
        g=prev.mask_gloss(r['gloss'],r['words'])
        if not ws or g in ban['gloss'] or unique[g]!=1 or not 12<=len(g.encode())<=prev.GLOSSMAX or len(re.findall(r'[a-z]+',g))<3:continue
        if len(tokenize(g))>TOKENS:continue
        candidates[r['code']].append((r,ws,g))
    used=set()
    # Rare categories get first choice of shared lemmas. No test label enters inference.
    for c in sorted(candidates,key=lambda c:(len(candidates[c]),c)):
        for r,ws,g in sorted(candidates[c],key=lambda q:q[0]['id']):
            avail=[w for w in ws if w not in used]
            if not avail:continue
            w=min(avail,key=lambda w:(freq[w],len(w),w));used.add(w)
            groups[c].append(dict(id=r['id'],word=w,gloss=g,label=prev.CODES.index(c)))
    # Balanced, predetermined sizing rule, no result-based adjustment.
    m=min(map(len,groups.values())); n=min(40,m//6) if not smoke else min(4,m//6)
    if n<(24 if not smoke else 1):raise ValueError(f'insufficient fresh concepts per class: {m}; need >=144')
    counts=(4*n,n,n);rng=random.Random(seed);data={s:[] for s in SPLITS}
    for rr in groups.values():
        rr.sort(key=lambda r:r['id']);rng.shuffle(rr);pos=0
        for s,k in zip(SPLITS,counts):data[s].extend(rr[pos:pos+k]);pos+=k
    for rr in data.values():rng.shuffle(rr)
    prev.validate(data)
    for f in ban:
        if ban[f]&{r[f] for rr in data.values() for r in rr}:raise ValueError('historical leakage '+f)
    return data,{prev.CLASSES[c]:len(rr) for c,rr in groups.items()}

def memory_from(train,monosemous=None):
    # Only exact single-token training headwords. No labels from definitions, Dev or Exam.
    mem=dict(ANCHOR_MEMORY)
    for r in train:
        w=r['word']
        if len(tokenize(w))==1 and w not in mem and (monosemous is None or w in monosemous):mem[w]=r['label']
    return mem

def encode(g,memory):
    ts=tokenize(g)
    if not ts or len(ts)>TOKENS:raise ValueError('empty or oversized definition')
    ids=[h('w:'+w,WBINS) for w in ts];ch=[char_ids(w) for w in ts];ev=[memory.get(w,-1)+1 for w in ts];n=TOKENS-len(ts)
    return ids+[0]*n,ch+[[0]*CHAR for _ in range(n)],ev+[0]*n

def tensorize(rows,d,memory,width=TOKENS):
    x,c,e=zip(*(encode(r['gloss'],memory) for r in rows));return tuple(torch.tensor(a,dtype=torch.long,device=d) for a in ([v[:width] for v in x],[v[:width] for v in c],[v[:width] for v in e],[r['label'] for r in rows]))

class ConceptEncoder(nn.Module):
    def __init__(self,hier):
        super().__init__();self.hier=hier
        self.word=nn.Embedding(WBINS+1,48,padding_idx=0);self.char=nn.Embedding(CBINS+1,24,padding_idx=0)
        self.project=nn.Sequential(nn.Linear(72+K,80),nn.GELU(),nn.LayerNorm(80))
        self.position=nn.Embedding(TOKENS,80);self.local=nn.Conv1d(80,80,5,padding=2)
        self.context=nn.TransformerEncoderLayer(80,4,160,dropout=0.,batch_first=True,norm_first=True)
        self.attn=nn.Linear(80,1);self.head=nn.Sequential(nn.Linear(160,96),nn.GELU(),nn.LayerNorm(96),nn.Linear(96,K))
    def forward(self,x,c,e):
        # Crop padding to the longest sentence in this batch (same for both arms).
        n=int(x.ne(0).sum(1).max());x=x[:,:n];c=c[:,:n];e=e[:,:n];mask=x.ne(0)
        cm=c.ne(0);ch=self.char(c).sum(2)/cm.sum(2,keepdim=True).clamp_min(1)
        ev=F.one_hot(e,K+1)[...,1:].to(ch.dtype)
        z=self.project(torch.cat((self.word(x),ch,ev),-1));z=z*mask[...,None]
        if self.hier:
            z=(z+self.position(torch.arange(n,device=x.device))[None])*mask[...,None]
            z=z+F.gelu(self.local(z.transpose(1,2)).transpose(1,2));z=z*mask[...,None]
            z=self.context(z,src_key_padding_mask=~mask)
        # Flat arm has no order features. Same heads and lexical representations.
        scores=self.attn(z).squeeze(-1).masked_fill(~mask,-1e4).softmax(1)
        pool=(z*scores[...,None]).sum(1);mx=z.masked_fill(~mask[...,None],-1e4).amax(1)
        return self.head(torch.cat((pool,mx),-1))

@torch.no_grad()
def predict(model,ts,batch=128):
    model.eval();out=[]
    for x,c,e in zip(*(t.split(batch) for t in ts[:3])):
        p,i=model(x,c,e).softmax(-1).max(-1);out.extend(zip(i.tolist(),p.tolist()))
    return out

def measure(model,rows,ts):return prev.metrics(rows,predict(model,ts))
def mastered(metrics,level):
    return metrics['accuracy']>=(.65 if level=='wordnet' else .90) and min(metrics['per_class'].values())>=(.40 if level=='wordnet' else .80)

def snapshot(m):return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}

def train_arm(arm,data,ts,d,foundation_steps,natural_steps,root):
    setup(SEED,d); model=ConceptEncoder(arm!='progressive_flat').to(d)
    levels=LEVELS if arm.startswith('progressive') else ('wordnet',);history=[];progress=[];seen=[];updates=0
    root.mkdir(); rng=random.Random(SEED); selected=snapshot(model); natural_dev=None
    for level in levels:
        # Reinitialise optimizer at each lesson, not model. Replay uses only prior Train.
        opt=torch.optim.AdamW(model.parameters(),lr=.001,foreach=False);steps=natural_steps if level=='wordnet' else foundation_steps
        every=max(1,steps//8);best=None;streak=0;passed=False
        for step in range(1,steps+1):
            model.train();n=64 if not seen else 48
            chunks=[]
            for l,b in [(level,n)]+([(rng.choice(seen),16)] if seen else []):
                q=ts[l]['train'];idx=torch.tensor([rng.randrange(len(q[-1])) for _ in range(b)],device=d);chunks.append(tuple(t[idx] for t in q))
            x,c,e,y=(torch.cat(v) for v in zip(*chunks));opt.zero_grad(set_to_none=True);loss=F.cross_entropy(model(x,c,e),y);loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step();updates+=1
            if step%every and step!=steps:continue
            results={l:measure(model,data[l]['dev'],ts[l]['dev']) for l in [*seen,level]}
            ok=all(mastered(m,l) for l,m in results.items());streak=streak+1 if ok else 0
            # Prefer retention, then current competence. No Exam access here.
            score=(all(mastered(results[l],l) for l in seen),ok,results[level]['accuracy'],min(m['accuracy'] for m in results.values()))
            history.append(dict(level=level,step=step,updates=updates,loss=float(loss.detach()),dev=results,streak=streak))
            print(arm,level,step,round(results[level]['accuracy'],4),'retained',score[0],'streak',streak,flush=True)
            if best is None or score>best[0]:best=(score,step,snapshot(model))
            if streak>=2:
                # Promote the second consecutively qualifying checkpoint, not a retrospective peak.
                selected=snapshot(model);passed=True;chosen=step;break
        if not passed:
            selected=best[2];chosen=best[1]
        model.load_state_dict(selected)
        progress.append(dict(level=level,promoted=passed,selected_step=chosen,updates=updates))
        save(root/(level+'.pt'),dict(state=selected,arm=arm,level=level,promoted=passed))
        if level=='wordnet':natural_dev=measure(model,data[level]['dev'],ts[level]['dev'])
        if not passed:break
        seen.append(level)
    save(root/'selected.pt',dict(state=selected,arm=arm,progress=progress,classes=prev.CLASSES));write_json(root/'training.json',history);write_json(root/'progress.json',progress)
    return model,progress,natural_dev,updates

def fixture():
    # Different artificial words from 013DA, all glosses unique. No real-language claim.
    rr=[]
    for j,c in enumerate(prev.CODES):
        for i in range(36):
            word=f'zzr{chr(97+j)}{chr(97+i//26)}{chr(97+i%26)}'
            rr.append(dict(id=f'R1-{c}-{i}',code=c,words=(word,),gloss=f'a {ANCHORS[j][i%8]} used in sample context number {i}'))
    return rr

def protected_hashes(root,previous):
    out=prev.checkpoint_hashes(root)
    for name in ('word/selected.pt','gloss/selected.pt','joint/selected.pt','curriculum.json','wordnet_source.archive'):
        p=previous/name;out['previous/'+name]=file_hash(p) if p.is_file() else None
    return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR1'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-013DA'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--foundation-steps',type=int,default=512);p.add_argument('--natural-steps',type=int,default=1024);p.add_argument('--audit-only',action='store_true');g=p.add_mutually_exclusive_group();g.add_argument('--live',action='store_true');g.add_argument('--wordnet',type=Path);g.add_argument('--smoke',action='store_true');a=p.parse_args(argv)
    if not 8<=a.foundation_steps<=4096 or not 8<=a.natural_steps<=8192:p.error('step budgets out of range')
    d=device_for(a.device);setup(SEED,d)
    if a.audit_only:
        print(json.dumps(dict(device=str(d),parameters=sum(p.numel() for p in ConceptEncoder(True).parameters()),foundation={l:{s:len(r) for s,r in x.items()} for l,x in foundation().items()},checkpoint_hashes=protected_hashes(a.checkpoints,a.previous)),indent=2));return
    started=time.perf_counter();before=protected_hashes(a.checkpoints,a.previous);root=a.run.resolve()
    if d.type=='cuda':torch.cuda.reset_peak_memory_stats(d)
    prior=a.previous/'curriculum.json';ban={f:set() for f in ('id','word','gloss')}
    if not a.smoke:
        ban=historical(prior);path=a.wordnet or a.previous/'wordnet_source.archive'
        if not a.live and path.stat().st_size>prev.LIMIT:raise ValueError('archive too large')
        blob=prev.fetch() if a.live else path.read_bytes();text,license=prev.archive_data(blob);rows=prev.parse_nouns(text);source=dict(kind='WordNet 3.0',archive_sha256=prev.sha(blob),data_sha256=prev.sha(text.encode('ascii')),previous_curriculum_sha256=file_hash(prior),records=len(rows))
        # Same release expected; refuse an unverified historical mismatch when manifest is available.
        pm=a.previous/'manifest.json'
        if pm.is_file() and json.loads(pm.read_text(encoding='utf-8'))['source']['data_sha256']!=source['data_sha256']:raise ValueError('WordNet data differs from historical experiment')
    else:rows=fixture();source=dict(kind='synthetic_fixture')
    data=foundation(smoke=a.smoke);data['wordnet'],eligible=natural(rows,ban,smoke=a.smoke);freq=collections.Counter(w for r in rows for w in r['words']);mem=memory_from(data['wordnet']['train'],{w for w,n in freq.items() if n==1})
    root.mkdir(parents=True,exist_ok=False)
    if not a.smoke:(root/'WORDNET-LICENSE.txt').write_bytes(license)
    write_json(root/'curriculum.json',data);write_json(root/'lexical_memory.json',mem)
    # Bounded fixed-size tensors; no checkpoint of the cognitive core is loaded.
    width=max(len(tokenize(r['gloss'])) for dd in data.values() for rr in dd.values() for r in rr)
    ts={l:{s:tensorize(rr,d,mem if l=='wordnet' else {},width) for s,rr in dd.items()} for l,dd in data.items()}
    trained={};status={};dev={}
    for arm in ARMS:
        model,prog,m,u=train_arm(arm,data,ts,d,a.foundation_steps,a.natural_steps,root/arm);trained[arm]=model;status[arm]=dict(progress=prog,updates=u);dev[arm]=m
    eligible_arms=[arm for arm in ARMS if arm.startswith('progressive') and len(status[arm]['progress'])==4 and all(q['promoted'] for q in status[arm]['progress'])]
    selected=max(eligible_arms,key=lambda arm:(dev[arm]['accuracy'],min(dev[arm]['per_class'].values()),arm=='progressive_hier')) if eligible_arms else None
    # Thresholds and selection locked before accessing any Exam prediction.
    thresholds={arm:prev.calibrate(data['wordnet']['dev'],predict(m,ts['wordnet']['dev'])) for arm,m in trained.items()}
    write_json(root/'selection.json',dict(selected=selected,eligible=eligible_arms,dev=dev,thresholds=thresholds,status=status))
    natural_exam=data['wordnet']['exam'];counter=prev.swapped(natural_exam,SEED+2)
    extra={'counterfactual':(counter,tensorize(counter,d,mem)),'no_memory':(natural_exam,tensorize(natural_exam,d,{}))}
    results={};predictions={}
    for arm,m in trained.items():
        results[arm]={};predictions[arm]={}
        evalsets={l:(data[l]['exam'],ts[l]['exam']) for l in LEVELS};evalsets.update(extra)
        for l,(rr,tt) in evalsets.items():
            pp=predict(m,tt);results[arm][l]=prev.metrics(rr,pp);predictions[arm][l]=[dict(id=r['id'],label=r['label'],prediction=i,confidence=c) for r,(i,c) in zip(rr,pp)]
            if l=='wordnet':results[arm]['selective']=prev.metrics(rr,pp,thresholds[arm])
    r=results[selected] if selected else None
    criteria=dict(real_wordnet=not a.smoke,historical_exclusion=not a.smoke,foundation_mastery=selected is not None,foundation_exam=bool(r and all(mastered(r[l],l) for l in LEVELS[:3])),definition_accuracy=bool(r and r['wordnet']['accuracy']>=.65),min_class_accuracy=bool(r and min(r['wordnet']['per_class'].values())>=.40),counterfactual=bool(r and r['counterfactual']['accuracy']>=.60),selective_accuracy=bool(r and r['selective']['selective_accuracy']>=.90),selective_coverage=bool(r and r['selective']['coverage']>=.30),original_checkpoints_unchanged=before==protected_hashes(a.checkpoints,a.previous))
    # Advantage is separate; same natural-step cap, not identical total updates.
    advantage=bool(r and r['wordnet']['accuracy']>=results['direct_hier']['wordnet']['accuracy']+.03 and r['selective']['wrong']<=results['direct_hier']['selective']['wrong'])
    write_json(root/'exam_predictions.json',predictions)
    files=(Path(__file__),ROOT/'tests/test_nexus013dar1.py',ROOT/'NEXUS-013DAR1.md',ROOT/'nexus013da.py')
    write_json(root/'manifest.json',dict(source=source,seed=SEED,device=str(d),foundation_steps=a.foundation_steps,natural_steps=a.natural_steps,eligible_counts=eligible,excluded={f:len(v) for f,v in ban.items()},counts={l:{s:len(rr) for s,rr in dd.items()} for l,dd in data.items()},checkpoints=before,source_hashes={p.relative_to(ROOT).as_posix():file_hash(p) for p in files}))
    summary=dict(pass_all=all(criteria.values()),advantage=advantage,criteria=criteria,selected=selected,status=status,results=results,seconds=time.perf_counter()-started,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,parameters=sum(p.numel() for p in trained['progressive_hier'].parameters()),active_parameters={arm:sum(p.numel() for name,p in m.named_parameters() if m.hier or not name.startswith(('position.','local.','context.'))) for arm,m in trained.items()},output_hashes={p.relative_to(root).as_posix():file_hash(p) for p in root.rglob('*') if p.is_file()})
    write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-013DAR1_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for f in files:z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'SELECTED',selected,'REPORT',report,flush=True)
if __name__=='__main__':main()
