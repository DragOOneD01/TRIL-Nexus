"""NEXUS-005R: bounded mastery school; continuous sampled tasks, three matched models."""
import argparse
import collections
import hashlib
import json
import math
import random
import time
import zipfile
from dataclasses import asdict
from pathlib import Path

import torch
from torch.nn import functional as F

from nexus.config import digest
from nexus.curriculum import Example, SYMBOLS
from nexus.growth.model import GrowthConfig, GrowthNexus, Plastic, product
from nexus.data import batch, TOK
from nexus.checkpoint import save, load, write_json, file_hash, capture_rng, restore_rng
from nexus.learning import setup, device_for
from nexus004 import cpu_state, compact
from nexus003 import mem, reset_mem, clean
from nexus005 import PyramidNexus, diagnostics, follow, sources as previous_sources
from nexus.inference import evaluate

ROOT = Path(__file__).resolve().parent
ARMS = ('sequential_fp32', 'sequential_binary', 'pyramid_binary')
LESSONS = ('copy', 'position', 'relation', 'distractors', 'composition', 'transfer', 'correction')

class ContinuousPlastic(Plastic):
    """Same tensors, scales and gate; no STE or hard sign in forward."""
    def forward(self, x):
        return product(x, self.left, self.right, self.row, self.col,
                       self.latent*self.base_scale)*self.gate


def make_model(arm, config):
    if arm not in ARMS:
        raise ValueError(arm)
    model = (PyramidNexus if arm == 'pyramid_binary' else GrowthNexus)(config)
    if arm == 'sequential_fp32':
        # Preserve parameter identities and initialization; only change factor forward.
        for linear in model.linears():
            linear.plastic.__class__ = ContinuousPlastic
    return model


def bucket(obj):
    return int(hashlib.sha256(repr(obj).encode()).hexdigest()[:16], 16) % 10


def allowed(obj, split):
    b = bucket(obj)
    return b < 8 if split == 'train' else b == (8 if split == 'dev' else 9)


def variants(stage, split):
    if stage == 5:
        # Each transfer form is separately gated; alternate test syntax never trained.
        return ('canonical', 'alternate') if split == 'train' else (('canonical', 'novel', 'unseen_symbols') if split == 'exam' else ('canonical', 'novel'))
    if stage == 6:
        return ('correct_prior', 'wrong_prior')
    return ('canonical',)


def example(stage, rng, split, variant=None):
    """New deterministic draws, with split by semantic unordered fact (except copy).
    Copy reuses the 16 atomic symbols; a random neutral numeric prefix separates prompts.
    Tags are not predictive of answers, nor explicitly split-labelled.
    """
    if split not in ('train','dev','exam') or not 0 <= stage < len(LESSONS):
        raise ValueError('invalid school request')
    variant = variant or rng.choice(variants(stage, split))
    if variant not in variants(stage, split):
        raise ValueError('invalid variant')
    alphabet = 'QRSTUVWXYZ' if variant == 'unseen_symbols' else SYMBOLS
    for _ in range(10000):
        # Independent tag namespace prevents exact prompt overlap even for atomic copy.
        tag = rng.randrange(1000000)
        if not allowed(('tag', tag), split):
            continue
        prefix = f'{tag:06d} | '
        if stage == 0:
            a = rng.choice(alphabet)
            return Example(prefix+f'Copy {a}:', a, 'copy_canonical', a)
        if stage == 1:
            a,b = rng.sample(alphabet,2); pos = rng.randrange(2)
            key = ('pair', tuple(sorted((a,b))))
            if not allowed(key,split): continue
            return Example(prefix+f'{a} {b} | {pos+1}:', (a,b)[pos], 'position_canonical', repr(key))
        # Stage 2 has precisely one directed edge, stage 3 adds unrelated edges,
        # stage 4 has two or three hops. Stage 5 varies length (incl. 4) and wording.
        # Stage 6 checks a proposed answer, with balanced true/false proposals.
        hops = 1 if stage <= 3 else rng.choice((2,3) if stage == 4 else (1,2,3,4))
        decoys = 0 if stage == 2 else rng.choice((1,2))
        nodes = rng.sample(alphabet,hops+1+2*decoys)
        edges = list(zip(nodes[:hops],nodes[1:hops+1]))
        edges += [(nodes[hops+1+2*i],nodes[hops+2+2*i]) for i in range(decoys)]
        # Shared graph partition across all stages, ignoring ordering/wording.
        key = ('graph',tuple(sorted(edges)))
        if not allowed(key,split): continue
        rng.shuffle(edges); start = nodes[0]; answer = follow(edges,start,hops)
        e = ' '.join(a+'>'+b for a,b in edges)
        if stage == 2:
            body = f'{e} | {start}:'
        elif stage == 3:
            body = f'{e} | {start}:'
        elif stage == 6:
            prior = answer if variant == 'correct_prior' else rng.choice([a for a in alphabet if a!=answer])
            body = f'{e} | {start} | {hops} | Guess {prior}. Check:'
        elif variant == 'alternate':
            body = f'From {start} follow {hops}: {e}. End:'
        elif variant == 'novel':
            body = f'Start {start}; {hops} steps; links {e}. Result:'
        else:
            body = f'{e} | {start} | {hops}:'
        return Example(prefix+body,answer,LESSONS[stage]+'_'+variant,repr(key))
    raise RuntimeError('sampling exhausted')


def assessment(seed, split, count):
    rows = {}; seen=set()
    for stage in range(len(LESSONS)):
        rng = random.Random(seed+1009*(stage+1)+(0 if split=='dev' else 83171))
        groups={}
        for variant in variants(stage,split):
            group=[]
            while len(group)<count:
                r=example(stage,rng,split,variant)
                if stage == 0 and r.answer != SYMBOLS[len(group)%len(SYMBOLS)]:
                    continue
                if r.prompt not in seen:
                    group.append(r); seen.add(r.prompt)
            groups[variant]=group
        rows[stage]=groups
    return rows


def training_rows(seed,stage,local_step,n):
    # Per-stage and per-step seed: common stream prefix regardless of previous mastery times.
    rng=random.Random(seed+71237*(stage+1)+10000019*local_step)
    rows=[]
    for i in range(n):
        lesson=rng.randrange(stage) if stage and i%4==3 else stage
        rows.append(example(lesson,rng,'train'))
    return rows


def eval_rows(sets,stage):
    return [r for s in range(stage+1) for group in sets[s].values() for r in group]


def decision(result,stage,threshold):
    required=[LESSONS[s]+'_'+v for s in range(stage+1) for v in variants(s,'dev')]
    by=result['by_family']
    return all(k in by and by[k]['total']>0 and by[k]['correct']>=math.ceil(threshold*by[k]['total']) for k in required)


def sources():
    return {**previous_sources(),'nexus005r.py':file_hash(ROOT/'nexus005r.py')}


def fingerprint(sets):
    return digest({str(s):{v:[asdict(r) for r in rows] for v,rows in groups.items()} for s,groups in sets.items()})


def train_arm(root,arm,c,dev,cfg,d,initial,stop_after):
    folder=root/arm; folder.mkdir(exist_ok=True)
    resume,final,done=(folder/n for n in ('resume.pt','selected.pt','outcome.json'))
    if done.exists():
        out=json.loads(done.read_text());
        if file_hash(final)!=out['sha256']: raise ValueError('checkpoint integrity failure')
        return out
    setup(cfg['seed'],d,cfg['threads']); m=make_model(arm,c).to(d); m.load_state_dict(initial)
    opt=torch.optim.AdamW(m.parameters(),lr=cfg['lr'],foreach=False,fused=False)
    rng=random.Random(cfg['seed']); step=stage=local=streak=0; history=[]; peak={}; elapsed=0.; exposures={}; stream={}; seen=set(); facts=set(); status='running'
    if resume.exists():
        cp=load(resume)
        if cp['run_hash']!=cfg['run_hash'] or cp['arm']!=arm: raise ValueError('resume mismatch')
        m.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],rng,d)
        step,stage,local,streak,history,peak,elapsed,exposures,stream,status=(cp[k] for k in ('step','stage','local','streak','history','peak','elapsed','exposures','stream','status')); seen=set(cp['seen']); facts=set(cp['facts']); del cp
    start=time.perf_counter(); losses=[]; reset_mem(d)
    while status=='running':
        local+=1; step+=1
        rows=training_rows(cfg['seed'],stage,local,cfg['batch']); key=str(stage)
        stream[key]=digest([stream.get(key,'0'*64),[asdict(r) for r in rows]])
        for r in rows:
            exposures[r.family]=exposures.get(r.family,0)+1; seen.add(digest([r.prompt,r.answer])); facts.add(digest([r.family,r.fact]))
        x,y=batch(rows,c.context,d); m.train(); opt.zero_grad(set_to_none=True)
        loss=F.cross_entropy(m(x).reshape(-1,c.vocab_size),y.reshape(-1),ignore_index=-100)
        if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss; last gate retained')
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True); opt.step(); losses.append(float(loss.detach())); del x,y,loss
        if local%cfg['eval_every'] and local<cfg['stage_steps'] and step<cfg['max_updates']: continue
        for k,v in (mem(d) or {}).items():
            if k.startswith('peak'): peak[k]=max(v,peak.get(k,0))
        opt.zero_grad(set_to_none=True)
        r=diagnostics(m,eval_rows(dev,stage),d,cfg['eval_batch']); write_json(folder/f'dev_{step:06d}.json',r)
        passed=decision(r,stage,cfg['threshold']); streak=streak+1 if passed else 0
        promoted=streak>=cfg['confirmations']; current=stage
        history.append({'step':step,'stage':stage,'local_step':local,'streak':streak,'promoted':promoted,'dev':compact(r),'mean_loss':sum(losses)/len(losses),'training_peak':dict(peak),'stream_hash':stream[key]}); losses=[]
        print(arm,'lesson',LESSONS[stage],local,'/',cfg['stage_steps'],'total',step,'dev',r['correct'],'/',r['total'],'gate',passed,'streak',streak, 'scores', {k:f"{v['correct']}/{v['total']}" for k,v in r['by_family'].items()},flush=True)
        if promoted:
            stage+=1; local=streak=0
            if stage==len(LESSONS): status='mastered'
        elif local>=cfg['stage_steps']: status='lesson_budget_exhausted'
        if status=='running' and step>=cfg['max_updates']: status='arm_budget_exhausted'
        save(resume,{'run_hash':cfg['run_hash'],'arm':arm,'model':cpu_state(m),'optimizer':opt.state_dict(),'rng':capture_rng(rng,d),'step':step,'stage':stage,'local':local,'streak':streak,'history':history,'peak':peak,'elapsed':elapsed+time.perf_counter()-start,'exposures':exposures,'stream':stream,'seen':sorted(seen),'facts':sorted(facts),'status':status})
        reset_mem(d)
        if stop_after is not None and step>=stop_after and status=='running': return None
    save(final,{'model':cpu_state(m),'config':asdict(c),'arm':arm,'run_hash':cfg['run_hash']})
    out={'sha256':file_hash(final),'status':status,'mastered_lessons':stage,'last_evaluated_lesson':history[-1]['stage'],'updates':step,'examples':sum(exposures.values()),'unique_training_prompts':len(seen),'unique_family_facts':len(facts),'history':history,'exposures':exposures,'stage_stream_hashes':stream,'storage':m.storage(),'training_peak':peak,'elapsed_seconds_including_dev':elapsed+time.perf_counter()-start}
    write_json(done,out); resume.unlink(); return out



def recovery_probe(model, exam, device, bs):
    # Model produces its own first answer from the same problem, with no supplied proposal.
    # Only well-formed single-symbol candidates enter the second pass; all others are counted.
    rows=exam[5]['canonical']; first=evaluate(model,rows,device,batch_size=bs)
    selected=[]; earlier=[]
    for r,p in zip(rows,first['predictions']):
        if p['eos'] and len(p['bytes'])==1 and p['text'] in SYMBOLS:
            selected.append(Example(r.prompt[:-1]+f' | Guess {p["text"]}. Check:',r.answer,'self_prior',r.fact)); earlier.append(p)
    after=evaluate(model,selected,device,batch_size=bs) if selected else {'predictions':[],'correct':0,'total':0}
    transitions=collections.Counter(('right' if p['correct'] else 'wrong')+'_to_'+('right' if q['correct'] else 'wrong') for p,q in zip(earlier,after['predictions']))
    return {'total':len(rows),'valid_candidates':len(selected),'invalid_candidates':len(rows)-len(selected),'first_correct':first['correct'],'second_correct_on_valid':after['correct'],'transitions':{k:transitions[k] for k in ('right_to_right','right_to_wrong','wrong_to_right','wrong_to_wrong')},'first':first['predictions'],'second':after['predictions']}

def audit(c,d,seed,threads):
    setup(seed,d,threads); a=make_model(ARMS[0],c); b=make_model(ARMS[1],c); b.load_state_dict(a.state_dict()); p=make_model(ARMS[2],c); p.load_state_dict(a.state_dict())
    assert a.parameter_count()==b.parameter_count()==p.parameter_count()
    x=torch.randint(0,260,(1,12),device=d); outputs=[]
    for m in (a,b,p):
        m.to(d); logits=m(x); assert torch.isfinite(logits).all(); logits.square().mean().backward(); assert all(v.grad is not None and torch.isfinite(v.grad).all() for v in m.parameters()); outputs.append(logits.detach().cpu()); m.cpu()
    assert not torch.equal(outputs[0],outputs[1]); print('AUDIT PASS',a.parameter_count(),flush=True)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005R')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--stage-steps',type=int,default=768); p.add_argument('--max-updates',type=int,default=2048); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--batch',type=int,default=8); p.add_argument('--eval-batch',type=int,default=16); p.add_argument('--dev-count',type=int,default=48); p.add_argument('--exam-count',type=int,default=64); p.add_argument('--seed',type=int,default=42); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model'])
        if cfg['sources']!=sources() or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None) or digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('resume source/environment/manifest mismatch')
    else:
        if min(a.stage_steps,a.max_updates,a.eval_every,a.eval_batch,a.threads,a.dev_count,a.exam_count)<1 or a.batch<4 or a.batch%4 or not math.isfinite(a.lr) or a.lr<=0: p.error('Positive budgets; batch multiple of 4')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        cfg={k:getattr(a,k) for k in ('seed','threads','lr','stage_steps','max_updates','eval_every','batch','eval_batch','dev_count','exam_count')}; cfg.update(schema=1,model=asdict(c),device=str(d),torch=str(torch.__version__),gpu=torch.cuda.get_device_name(d) if d.type=='cuda' else None,sources=sources(),threshold=.9,confirmations=2)
    dev=assessment(cfg['seed'],'dev',cfg['dev_count']); exam=assessment(cfg['seed'],'exam',cfg['exam_count']); hashes={'dev':fingerprint(dev),'exam':fingerprint(exam)}
    if a.resume:
        if hashes!=cfg['dataset']: raise ValueError('dataset mismatch')
    else:
        cfg['dataset']=hashes; cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    setup(cfg['seed'],d,cfg['threads']); initial=cpu_state(make_model(ARMS[1],c)); outcomes={}; errors={}
    for arm in ARMS:
        try: out=train_arm(root,arm,c,dev,cfg,d,initial,a.stop_after)
        except torch.cuda.OutOfMemoryError as e: errors[arm]=str(e); out=False
        clean(d)
        if out is None: print('PAUSED',flush=True); return
        if out is not False: outcomes[arm]=out
    # No exam selection. Every arm gets all lessons, including those not reached (labelled).
    exams={}
    for arm,out in outcomes.items():
        m=None
        try:
            m=make_model(arm,c).to(d); m.load_state_dict(load(root/arm/'selected.pt')['model']); r=diagnostics(m,eval_rows(exam,len(LESSONS)-1),d,cfg['eval_batch']); r['trained_through']=out['last_evaluated_lesson']; write_json(root/arm/'exam.json',r); exams[arm]=compact(r)
            if out['last_evaluated_lesson']==6:
                recovery=recovery_probe(m,exam,d,cfg['eval_batch']); write_json(root/arm/'self_recovery.json',recovery); exams[arm]['self_recovery']={k:v for k,v in recovery.items() if k not in ('first','second')}
        except torch.cuda.OutOfMemoryError as e: errors[arm+'_exam']=str(e)
        finally:
            del m; clean(d)
    common={}
    for stage in range(len(LESSONS)):
        # Compare only exact matched gate steps and stage-local stream hashes.
        h={arm:{e['local_step']:e for e in out['history'] if e['stage']==stage} for arm,out in outcomes.items()}
        if len(h)!=len(ARMS): continue
        for s in sorted(set.intersection(*(set(v) for v in h.values()))):
            rows=[h[arm][s] for arm in ARMS]; same=len({e['stream_hash'] for e in rows})==1
            common[f'{stage}:{s}']={'same_stage_stream':same,'prior_updates':{arm:h[arm][s]['step']-s for arm in ARMS},'dev':{arm:h[arm][s]['dev']['by_family'] for arm in ARMS}}
    write_json(root/'summary.json',{'outcomes':outcomes,'exams':exams,'errors':errors,'matched_stage_gates':common,'note':'Independent promotion; equal initialization and stage-local stream, not equal cumulative training after divergence. Exam includes untrained lessons for diagnostic only.'})
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
