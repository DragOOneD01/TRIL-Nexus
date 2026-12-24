"""NEXUS-005R2: matched L3 contextual binding intervention, no symbolic inference."""
import argparse
import collections
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import random
import time
import zipfile

import torch
from torch.nn import functional as F

import nexus005r as school
from nexus.config import digest
from nexus.curriculum import Example, SYMBOLS
from nexus.data import batch, TOK
from nexus.growth.model import GrowthConfig
from nexus.checkpoint import save, load, write_json, file_hash, capture_rng, restore_rng
from nexus.learning import setup, device_for
from nexus004 import cpu_state, compact
from nexus003 import mem, reset_mem, clean
from nexus.inference import evaluate, generate

ROOT = Path(__file__).resolve().parent
ARMS = ('conventional', 'contrastive', 'explicit')
CATEGORIES = ('base', 'permuted', 'distractor', 'edited')

@dataclass(frozen=True)
class Query:
    group: str
    category: str
    query: str
    edges: tuple
    prompt: str
    answer: str
    @property
    def evidence(self):
        return self.query + '>' + self.answer
    def row(self, explicit=False):
        return Example(self.prompt, self.evidence+';'+self.answer if explicit else self.answer,
                       'binding_'+self.category, repr(graph_key(self.edges)))


def graph_key(edges):
    return ('graph', tuple(sorted(edges)))


def graph_ok(edges, split, banned):
    key=graph_key(edges)
    return school.allowed(key,split) and digest(repr(key)) not in banned


def make_group(rng, split, group, banned=frozenset(), size=None, novel=False):
    """All interventions remain in the same graph split; no answer in prompts.
    Base and permutation share two queries; additions preserve the first query,
    edits replace its answer. All symbols in each edge set are distinct.
    """
    size=size or rng.choice((2,3))
    if size not in (2,3): raise ValueError('invalid edge count')
    for _ in range(10000):
        nodes=rng.sample(SYMBOLS,size*2+3)
        edges=tuple(zip(nodes[:2*size:2],nodes[1:2*size:2]))
        if not graph_ok(edges,split,banned): continue
        spare=[x for x in SYMBOLS if x not in nodes[:size*2]]
        additions=[(a,b) for a in spare for b in spare if a!=b]
        rng.shuffle(additions)
        added=next((edges+(e,) for e in additions if graph_ok(edges+(e,),split,banned)),None)
        rng.shuffle(spare)
        edited=next((((edges[0][0],x),)+edges[1:] for x in spare if graph_ok(((edges[0][0],x),)+edges[1:],split,banned)),None)
        if added is None or edited is None: continue
        # Query pair positions are randomized by the initial edge sampling;
        # random base order and independently rotated order prevent slot cues.
        base=list(edges); rng.shuffle(base); perm=base[1:]+base[:1]
        added=list(added); rng.shuffle(added); edited=list(edited); rng.shuffle(edited)
        q1,q2=edges[0][0],edges[1][0]
        tag=rng.randrange(1000000)
        while not school.allowed(('tag',tag),split): tag=rng.randrange(1000000)
        def make(cat, es, q):
            es=tuple(es); body=' '.join(a+'>'+b for a,b in es)
            prompt=(f'{tag:06d} | From {q}, choose destination: {body}.' if novel else f'{tag:06d} | {body} | {q}:')
            return Query(group,cat,q,es,prompt,dict(es)[q])
        return [make('base',base,q1),make('base',base,q2),make('permuted',perm,q1),make('permuted',perm,q2),make('distractor',added,q1),make('edited',edited,q1)]
    raise RuntimeError('group generation exhausted')


def assessment(seed,split,count,banned):
    rng=random.Random(seed+(39101 if split=='dev' else 92381)); rows=[]; seen=set(); facts=set()
    for i in range(count):
        # Require disjoint underlying graphs across groups (within-group intentional reuse).
        for _ in range(10000):
            g=make_group(rng,split,f'{split}_{i:04d}',banned,2+i%2)
            keys={graph_key(q.edges) for q in g}
            if keys & facts or any(q.prompt in seen for q in g): continue
            facts.update(keys); seen.update(q.prompt for q in g); rows.extend(g); break
        else: raise RuntimeError('assessment exhausted')
    # Novel wording is diagnostic only, never included in the mastery gate.
    novel=[Query(q.group,q.category,q.query,q.edges,
                 q.prompt.split(' | ',1)[0]+' | From '+q.query+', choose destination: '+' '.join(a+'>'+b for a,b in q.edges)+'.',q.answer) for q in rows]
    return rows,novel


def train_rows(seed,step,banned):
    rng=random.Random(seed+305003+10000019*step)
    queries=make_group(rng,'train',f'train_{step:06d}',banned)
    replay=[school.example((step+i)%3,rng,'train') for i in range(2)]
    return queries,replay


def sources():
    return {**school.sources(),'nexus005r2.py':file_hash(ROOT/'nexus005r2.py'),
            'nexus005r2_previous_graphs.json':file_hash(ROOT/'nexus005r2_previous_graphs.json')}


def contrastive_loss(logits,queries,rows,margin):
    """All observed alternative destinations are hard negatives. Use first-answer
    logits for the same prompts; no auxiliary model or inference-time mask."""
    losses=[]
    for i,q in enumerate(queries):
        pos=len(TOK.prompt(rows[i].prompt))-1
        v=logits[i,pos]
        neg=torch.tensor([ord(b) for a,b in q.edges if a!=q.query],device=v.device)
        losses.append(F.relu(margin-v[ord(q.answer)]+v.index_select(0,neg)).mean())
    return torch.stack(losses).mean()


def update(model,opt,rows,d,queries=(),arm='conventional',weight=.5,margin=1.):
    model.train(); opt.zero_grad(set_to_none=True)
    x,y=batch(rows,model.config.context,d); logits=model(x)
    # Equal weight per example, not per target token. Explicit output is longer.
    tok=F.cross_entropy(logits.transpose(1,2),y,ignore_index=-100,reduction='none')
    ce=(tok.sum(1)/(y!=-100).sum(1)).mean()
    aux=contrastive_loss(logits,queries,rows,margin) if arm=='contrastive' else ce.new_zeros(())
    loss=ce+weight*aux
    if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss')
    loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True); opt.step()
    return float(loss.detach()),float(ce.detach()),float(aux.detach()),int((y!=-100).sum())


@torch.no_grad()
def binding_eval(model,qs,d,bs,explicit=False):
    """Greedy unconstrained decoding. Final answer is scored independently of
    evidence correctness; malformed output or missing EOS is incorrect."""
    was=model.training; model.eval(); preds=[]
    try:
        for i in range(0,len(qs),bs):
            chunk=qs[i:i+bs]
            for q,p in zip(chunk,generate(model,[q.prompt for q in chunk],d,max_new=8)):
                preds.append(score(q,p,explicit))
    finally: model.train(was)
    return summarize(preds)


def score(q,p,explicit):
    text=p['text']; final=None; evidence=None; valid=False
    if p['eos']:
        if not explicit and len(p['bytes'])==1 and text in SYMBOLS: final=text; valid=True
        if explicit and len(p['bytes'])==5 and len(text)==5 and text[1]=='>' and text[3]==';' and all(text[i] in SYMBOLS for i in (0,2,4)):
            evidence=text[:3]; final=text[4]; valid=True
    return {**asdict(q),**p,'expected':q.answer,'final':final,'valid':valid,'correct':valid and final==q.answer,
            'evidence':evidence,'evidence_correct':evidence==q.evidence if explicit else None,
            'joint_correct':(valid and final==q.answer and evidence==q.evidence) if explicit else None,
            'existing_destination':final in [b for a,b in q.edges]}


def summarize(preds):
    by={}; groups=collections.defaultdict(list)
    for p in preds:
        groups[p['group']].append(p)
        k=p['category']; s=by.setdefault(k,{'correct':0,'total':0,'valid':0,'existing_destination':0,'evidence_correct':0,'joint_correct':0})
        s['total']+=1
        for k in ('correct','valid','existing_destination','evidence_correct','joint_correct'): s[k]+=int(bool(p[k]))
    metrics=collections.Counter(); totals=collections.Counter()
    def add(k,v): totals[k]+=1; metrics[k]+=int(v)
    for g in groups.values():
        if len(g)!=6: raise ValueError('incomplete group')
        a,b,c,e,f,h=g
        add('query_switch_correct',a['correct'] and b['correct']); add('query_switch_distinct',a['valid'] and b['valid'] and a['final']!=b['final'])
        add('permutation_pair_correct',a['correct'] and c['correct']); add('permutation_pair_correct',b['correct'] and e['correct'])
        add('permutation_invariant',a['valid'] and c['valid'] and a['final']==c['final']); add('permutation_invariant',b['valid'] and e['valid'] and b['final']==e['final'])
        add('distractor_pair_correct',a['correct'] and f['correct']); add('edit_pair_correct',a['correct'] and h['correct'])
        add('edit_changes_answer',a['valid'] and h['valid'] and a['final']!=h['final']); add('all_six_correct',all(p['correct'] for p in g))
    return {'correct':sum(p['correct'] for p in preds),'total':len(preds),'by_category':by,
            'paired':{k:{'correct':metrics[k],'total':v} for k,v in totals.items()},
            'random_destination_expected_correct':sum(1/len(p['edges']) for p in preds),'predictions':preds}


def meets(count,threshold): return count['total']>0 and count['correct']>=math.ceil(count['total']*threshold)


def gate(binding,retention,threshold=.9,explicit=False):
    return (all(meets(binding['by_category'][k],threshold) for k in CATEGORIES)
            and meets(binding['paired']['all_six_correct'],threshold)
            and school.decision(retention,2,threshold)
            and (not explicit or all(v['joint_correct']>=math.ceil(threshold*v['total']) for v in binding['by_category'].values())))


def phase(root,name,c,cfg,d,initial,prior,dev,ban,stop_after):
    """Shared warmup or one matched intervention. Atomic resume each gate."""
    folder=root/name; folder.mkdir(exist_ok=True)
    final=folder/'selected.pt'; resume=folder/'resume.pt'; done=folder/'outcome.json'
    if done.exists():
        out=json.loads(done.read_text());
        if file_hash(final)!=out['sha256']: raise ValueError('checkpoint integrity failure')
        return out
    foundation=name=='foundation'; explicit=name=='explicit'; setup(cfg['seed'],d,cfg['threads'])
    m=school.make_model('sequential_binary',c).to(d); m.load_state_dict(initial,strict=True)
    opt=torch.optim.AdamW(m.parameters(),lr=cfg['lr'],foreach=False,fused=False); rng=random.Random(cfg['seed'])
    stage=0 if foundation else 3; local=step=streak=tokens=0; history=[]; peak={}; elapsed=0.; stream='0'*64; status='running'; first_pass=None
    if resume.exists():
        cp=load(resume)
        if cp['run_hash']!=cfg['run_hash'] or cp['name']!=name: raise ValueError('resume mismatch')
        m.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],rng,d)
        stage,local,step,streak,tokens,history,peak,elapsed,stream,status,first_pass=(cp[k] for k in ('stage','local','step','streak','tokens','history','peak','elapsed','stream','status','first_pass')); del cp
    start=time.perf_counter(); losses=[]; reset_mem(d)
    while status=='running':
        step+=1; local+=1
        if foundation:
            rows=school.training_rows(cfg['seed'],stage,local,8); qs=[]
        else:
            qs,replay=train_rows(cfg['seed'],step,ban); rows=[q.row(explicit) for q in qs]+replay
            # Hash semantic input stream, intentionally excludes arm-specific target format.
            stream=digest([stream,[asdict(q) for q in qs],[asdict(r) for r in replay]])
        v=update(m,opt,rows,d,qs,name,cfg['contrast_weight'],cfg['margin']); losses.append(v[:3]); tokens+=v[3]
        budget=cfg['foundation_steps'] if foundation else cfg['steps']
        if local%cfg['eval_every'] and local<budget: continue
        for k,v in (mem(d) or {}).items():
            if k.startswith('peak'): peak[k]=max(peak.get(k,0),v)
        opt.zero_grad(set_to_none=True)
        ret=evaluate(m,school.eval_rows(prior,stage if foundation else 2),d,batch_size=cfg['eval_batch'])
        result=None if foundation else binding_eval(m,dev,d,cfg['eval_batch'],explicit)
        passed=school.decision(ret,stage,.9) if foundation else gate(result,ret,.9,explicit)
        streak=streak+1 if passed else 0
        history.append({'step':step,'stage':stage,'local':local,'streak':streak,'pass':passed,'retention':compact(ret),'binding':compact(result) if result else None,'loss':[sum(x[i] for x in losses)/len(losses) for i in range(3)],'stream_hash':stream,'target_tokens':tokens}); losses=[]
        write_json(folder/f'dev_{step:06d}.json',{'retention':ret,'binding':result})
        print(name,'step',step,'lesson',stage,'retention',ret['correct'],ret['total'],'binding',None if result is None else (result['correct'],result['total']),'gate',passed,'streak',streak,flush=True)
        if foundation:
            if streak>=2:
                stage+=1; local=streak=0
                if stage==3: status='mastered'
            elif local>=budget: status='foundation_budget_exhausted'
        else:
            if streak>=2 and first_pass is None: first_pass=step
            if local>=budget: status='mastered_at_final' if streak>=2 else 'budget_exhausted'
        save(resume,{'run_hash':cfg['run_hash'],'name':name,'model':cpu_state(m),'optimizer':opt.state_dict(),'rng':capture_rng(rng,d),'stage':stage,'local':local,'step':step,'streak':streak,'tokens':tokens,'history':history,'peak':peak,'elapsed':elapsed+time.perf_counter()-start,'stream':stream,'status':status,'first_pass':first_pass})
        reset_mem(d)
        if stop_after is not None and step>=stop_after and status=='running': return None
    save(final,{'model':cpu_state(m),'config':asdict(c),'name':name,'run_hash':cfg['run_hash']})
    out={'sha256':file_hash(final),'status':status,'mastered_foundation_lessons':stage if foundation else 3,'updates':step,'examples':step*8,'target_tokens':tokens,'history':history,'training_peak':peak,'elapsed_seconds_including_dev':elapsed+time.perf_counter()-start,'first_mastery_step':first_pass,'stream_hash':stream,'initial_checkpoint_sha256':None if foundation else file_hash(root/'foundation'/'selected.pt') if (root/'foundation'/'selected.pt').exists() else None,'storage':m.storage()}
    write_json(done,out); resume.unlink(); return out


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R2')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--foundation-steps',type=int,default=768); p.add_argument('--steps',type=int,default=1536); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--eval-batch',type=int,default=16); p.add_argument('--dev-groups',type=int,default=32); p.add_argument('--exam-groups',type=int,default=64); p.add_argument('--seed',type=int,default=42); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--contrast-weight',type=float,default=.5); p.add_argument('--margin',type=float,default=1.); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model'])
        if cfg['sources']!=sources() or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None) or digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('resume source/environment/manifest mismatch')
    else:
        if min(a.foundation_steps,a.steps,a.eval_every,a.eval_batch,a.threads,a.dev_groups,a.exam_groups)<1 or any(not math.isfinite(v) or v<=0 for v in (a.lr,a.contrast_weight,a.margin)): p.error('Positive budgets and hyperparameters required')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        cfg={k:getattr(a,k) for k in ('seed','threads','lr','foundation_steps','steps','eval_every','eval_batch','dev_groups','exam_groups','contrast_weight','margin')}; cfg.update(schema=1,model=asdict(c),device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,sources=sources(),threshold=.9,confirmations=2)
    ban=frozenset(json.loads((ROOT/'nexus005r2_previous_graphs.json').read_text())['hashes'])
    prior={k:v for k,v in school.assessment(cfg['seed'],'dev',48).items() if k<=2}; prior_exam={k:v for k,v in school.assessment(cfg['seed']+84531,'exam',64).items() if k<=2}
    dev,_=assessment(cfg['seed'],'dev',cfg['dev_groups'],ban); exam,novel=assessment(cfg['seed'],'exam',cfg['exam_groups'],ban)
    hashes={'prior_dev':school.fingerprint(prior),'prior_exam':school.fingerprint(prior_exam),'binding_dev':digest([asdict(q) for q in dev]),'binding_exam':digest([asdict(q) for q in exam]),'novel_exam':digest([asdict(q) for q in novel])}
    if a.resume:
        if hashes!=cfg['dataset']: raise ValueError('dataset mismatch')
    else:
        cfg['dataset']=hashes; cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    setup(cfg['seed'],d,cfg['threads']); initial=cpu_state(school.make_model('sequential_binary',c)); outcomes={}; errors={}; exams={}
    try: base=phase(root,'foundation',c,cfg,d,initial,prior,dev,ban,a.stop_after)
    except torch.cuda.OutOfMemoryError as e: base=False; errors['foundation']=str(e)
    del initial; clean(d)
    if base is None: print('PAUSED',flush=True); return
    if base and base['status']=='mastered':
        initial=load(root/'foundation'/'selected.pt')['model']
        for arm in ARMS:
            try: out=phase(root,arm,c,cfg,d,initial,prior,dev,ban,a.stop_after)
            except torch.cuda.OutOfMemoryError as e: out=False; errors[arm]=str(e)
            clean(d)
            if out is None: print('PAUSED',flush=True); return
            if out: outcomes[arm]=out
        del initial
    # Exam only after training arms finish or are recorded as failed; no selection on exam.
    for name in (['foundation'] if base else [])+list(outcomes):
        m=None
        try:
            m=school.make_model('sequential_binary',c).to(d); m.load_state_dict(load(root/name/'selected.pt')['model'])
            ret=evaluate(m,school.eval_rows(prior_exam,2),d,batch_size=cfg['eval_batch']); r=binding_eval(m,exam,d,cfg['eval_batch'],name=='explicit'); n=binding_eval(m,novel,d,cfg['eval_batch'],name=='explicit')
            write_json(root/name/'exam.json',{'retention':ret,'canonical':r,'novel':n}); exams[name]={'retention':compact(ret),'canonical':compact(r),'novel':compact(n)}
        except torch.cuda.OutOfMemoryError as e: errors[name+'_exam']=str(e)
        finally: del m; clean(d)
    common=len(outcomes)==3 and len({v['stream_hash'] for v in outcomes.values()})==1
    write_json(root/'summary.json',{'foundation':base,'outcomes':outcomes,'exams':exams,'errors':errors,'same_final_training_stream':common,'note':'All interventions use same binary foundation and fixed matched update/example budget. Contrastive adds margin loss; explicit adds target tokens and changes output format. No symbolic inference. Exam novel wording diagnostic only.'})
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)


def audit(c,d,seed,threads):
    setup(seed,d,threads); m=school.make_model('sequential_binary',c).to(d); opt=torch.optim.AdamW(m.parameters(),lr=3e-4,foreach=False,fused=False)
    qs,replay=train_rows(seed,1,frozenset()); initial=cpu_state(m)
    for arm in ARMS:
        m.load_state_dict(initial); opt.state.clear(); result=update(m,opt,[q.row(arm=='explicit') for q in qs]+replay,d,qs,arm)
        print(arm,'AUDIT',result,flush=True)
    print('AUDIT PASS',m.parameter_count(),flush=True)

if __name__=='__main__': main()
