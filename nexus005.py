"""NEXUS-005: causal 4-2-1 pyramid vs sequential, matched progressive school."""
import argparse
import json
import random
import time
import zipfile
from dataclasses import asdict
from pathlib import Path

import torch
from torch.nn import functional as F

from nexus.growth.model import GrowthConfig, GrowthNexus
from nexus.curriculum import build, Example, SYMBOLS
from nexus.config import digest
from nexus.data import batch, TOK
from nexus.learning import setup, device_for
from nexus.checkpoint import save, load, write_json, file_hash, capture_rng, restore_rng
from nexus.inference import evaluate
from nexus003 import mem, reset_mem, clean
from nexus004 import cpu_state, compact, compare, sync

ROOT = Path(__file__).resolve().parent
HOPS = (1, 2, 4, 8)
ARMS = ('sequential', 'pyramid')


class PyramidNexus(GrowthNexus):
    """Identical eight physical blocks; different DAG, no routing or recurrence."""
    def __init__(self, c):
        if c.layers != 8:
            raise ValueError('Pyramid needs 8 blocks (stem + 4 + 2 + 1)')
        super().__init__(c)

    def hidden(self, ids):
        if ids.ndim != 2 or not 1 <= ids.shape[1] <= self.config.context:
            raise ValueError('Invalid sequence shape/context')
        x = self.token(ids) + self.position(torch.arange(ids.shape[1], device=ids.device))
        stem = self.blocks[0](x)
        a, b, c, d = (self.blocks[i](stem) for i in range(1, 5))
        left = self.blocks[5]((a + b) * .5)
        right = self.blocks[6]((c + d) * .5)
        return self.norm(self.blocks[7]((left + right) * .5))


def make_model(arm, config):
    if arm not in ARMS:
        raise ValueError('Unknown arm')
    return (PyramidNexus if arm == 'pyramid' else GrowthNexus)(config)


def follow(edges, start, n):
    next_node = dict(edges)
    if len(next_node) != len(edges):
        raise ValueError('Ambiguous outgoing edge')
    for _ in range(n):
        start = next_node[start]
    return start


def render(edges, start, n, form):
    e = ' '.join(a + '>' + b for a, b in edges)
    if form == 'canonical':
        return f'{e} | {start} | {n}:'
    return f'From {start} follow {n}: {e}. End:'


def school(seed):
    base = build(seed)
    sets = {'train': list(base['train']), 'dev': base['dev_pairs'] + base['dev_form'],
            'exam': base['exam_pairs'] + base['exam_form'] + base['exam_both']}
    rng = random.Random(seed + 505)
    seen_graphs = set()
    for split, count in (('train', 300), ('dev', 12), ('exam', 32)):
        for n in HOPS:
            for _ in range(count):
                while True:
                    # n+1 main edges plus two decoy edges. Start at offset 0 or 1;
                    # the answer is not necessarily a sink. Shuffle all edges.
                    nodes = rng.sample(list(SYMBOLS), n + 5)
                    main = list(zip(nodes[:n+1], nodes[1:n+2]))
                    decoy = list(zip(nodes[n+2:n+4], nodes[n+3:n+5]))
                    edges = main + decoy
                    sig = tuple(sorted(edges))
                    if sig not in seen_graphs:
                        seen_graphs.add(sig)
                        break
                rng.shuffle(edges)
                start = nodes[rng.randrange(2)]
                answer = follow(edges, start, n)
                for form in (('canonical',) if split == 'train' else ('canonical', 'heldform')):
                    sets[split].append(Example(render(edges, start, n, form), answer,
                                               f'hop_{n}_{form}', repr(sig)))
    prompts = [r.prompt for rows in sets.values() for r in rows]
    if len(prompts) != len(set(prompts)):
        raise RuntimeError('Prompt overlap')
    return sets


def draw(groups, rng, stage, n):
    # Fixed allocation per four positions. First stage: 3 current + 1 foundation.
    # Other stages: 2 current + 1 prior + 1 foundation. Independent of scores.
    rows = []
    for i in range(n):
        slot = i % 4
        if slot == 0:
            key = rng.choice(('copy', 'position'))
        elif slot == 3 and stage:
            key = f'hop_{rng.choice(HOPS[:stage])}_canonical'
        else:
            key = f'hop_{HOPS[stage]}_canonical'
        rows.append(rng.choice(groups[key]))
    return rows


def current_dev(sets, stage):
    return [r for r in sets['dev'] if r.family in ('copy', 'position') or
            any(r.family.startswith(f'hop_{n}_') for n in HOPS[:stage+1])]


def sources():
    files = [ROOT / 'nexus005.py', ROOT / 'nexus004.py', ROOT / 'nexus003.py',
             *sorted((ROOT / 'nexus').rglob('*.py'))]
    return {f.relative_to(ROOT).as_posix(): file_hash(f) for f in files}


@torch.no_grad()
def diagnostics(model, rows, device, bs):
    """Exact greedy plus first answer byte and EOS under teacher forcing."""
    reset_mem(device); sync(device); start = time.perf_counter()
    result = evaluate(model, rows, device, batch_size=bs)
    was = model.training; model.eval()
    try:
        for offset in range(0, len(rows), bs):
            chunk = rows[offset:offset+bs]
            x, y = batch(chunk, model.config.context, device)
            logits = model(x)
            for i, row in enumerate(chunk):
                pos = len(TOK.prompt(row.prompt))-1
                pred = result['predictions'][offset+i]
                first, eos = logits[i, pos:pos+2].argmax(-1).tolist()
                pred['teacher_first_correct'] = first == TOK.encode(row.answer)[0]
                pred['teacher_eos_correct'] = eos == TOK.EOS
                pred['greedy_first_correct'] = bool(pred['bytes']) and pred['bytes'][0] == TOK.encode(row.answer)[0]
                pred['target_nll'] = float(F.cross_entropy(logits[i,pos:pos+2], y[i,pos:pos+2]))
    finally:
        model.train(was)
    for name in ('teacher_first_correct','teacher_eos_correct','greedy_first_correct','eos'):
        result[name] = sum(int(p[name]) for p in result['predictions'])
        for family, group in result['by_family'].items():
            group[name] = sum(int(p[name]) for p in result['predictions'] if p['family']==family)
    result['mean_target_nll'] = sum(p['target_nll'] for p in result['predictions'])/len(rows)
    sync(device); result['elapsed_seconds'] = time.perf_counter()-start; result['memory'] = mem(device)
    return result


def train_arm(root, arm, c, sets, cfg, device, initial, stop_after):
    folder = root / arm; folder.mkdir(exist_ok=True)
    resume, final, done = (folder / n for n in ('resume.pt','selected.pt','outcome.json'))
    if done.exists():
        out = json.loads(done.read_text())
        if file_hash(final) != out['sha256']:
            raise ValueError('Final checkpoint hash mismatch')
        return out
    setup(cfg['seed'], device, cfg['threads'])
    m = make_model(arm, c).to(device); m.load_state_dict(initial, strict=True)
    opt = torch.optim.AdamW(m.parameters(), lr=cfg['lr'], foreach=False, fused=False)
    rng = random.Random(cfg['seed']+606)
    groups = {k:[r for r in sets['train'] if r.family==k] for k in ('copy','position',*(f'hop_{n}_canonical' for n in HOPS))}
    step = examples = target_tokens = 0; history = []; peak = {}; elapsed = 0.; exposures = {k:0 for k in groups}; stream_hash = '0'*64
    if resume.exists():
        cp = load(resume)
        if cp['run_hash'] != cfg['run_hash'] or cp['arm'] != arm:
            raise ValueError('Resume mismatch')
        m.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],rng,device)
        step, examples, target_tokens, history, peak, elapsed, exposures, stream_hash = (cp[k] for k in ('step','examples','target_tokens','history','peak','elapsed','exposures','stream_hash'))
        del cp
    budget = cfg['stage_steps']*4; start = time.perf_counter(); losses = []; reset_mem(device)
    def gate(s, stage):
        nonlocal losses
        mm = mem(device) or {}
        for k,v in mm.items():
            if k.startswith('peak'): peak[k] = max(v,peak.get(k,0))
        opt.zero_grad(set_to_none=True)
        result = diagnostics(m,current_dev(sets,stage),device,cfg['eval_batch'])
        write_json(folder/f'dev_{s:06d}.json',result)
        history.append({'step':s,'stage':stage,'hop':HOPS[stage],'mean_loss':sum(losses)/len(losses) if losses else None,'dev':compact(result),'training_peak':dict(peak),'exposures':dict(exposures)})
        losses=[]; reset_mem(device)
        save(resume,{'run_hash':cfg['run_hash'],'arm':arm,'step':s,'model':cpu_state(m),'optimizer':opt.state_dict(),'rng':capture_rng(rng,device),'history':history,'peak':peak,'elapsed':elapsed+time.perf_counter()-start,'examples':examples,'target_tokens':target_tokens,'exposures':exposures,'stream_hash':stream_hash})
        print(arm,'stage',stage+1,'hop',HOPS[stage],s,'/',budget,'dev',result['correct'],'/',result['total'],'first',result['teacher_first_correct'],flush=True)
    for s in range(step+1,budget+1):
        stage=(s-1)//cfg['stage_steps']; rows=draw(groups,rng,stage,cfg['batch'])
        for r in rows: exposures[r.family]+=1
        stream_hash=digest([stream_hash,[r.prompt for r in rows]])
        x,y=batch(rows,c.context,device); m.train(); opt.zero_grad(set_to_none=True)
        loss=F.cross_entropy(m(x).reshape(-1,c.vocab_size),y.reshape(-1),ignore_index=-100)
        if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss; last checkpoint retained')
        loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True); opt.step()
        losses.append(float(loss.detach())); examples+=len(rows); target_tokens+=int((y!=-100).sum()); del x,y,loss
        if s%cfg['stage_steps']==0 or s%cfg['eval_every']==0:
            gate(s,stage)
            if stop_after is not None and s>=stop_after and s<budget: return None
    save(final,{'model':cpu_state(m),'config':asdict(c),'arm':arm,'run_hash':cfg['run_hash']})
    out={'sha256':file_hash(final),'updates':budget,'examples':examples,'target_tokens':target_tokens,'block_calls_per_batch':8,'stream_hash':stream_hash,'exposures':exposures,'elapsed_seconds_including_dev':elapsed+time.perf_counter()-start,'train_peak':peak,'storage':m.storage(),'history':history}
    write_json(done,out); resume.unlink(); return out


def audit(c,d,seed,threads):
    setup(seed,d,threads); a=make_model('sequential',c).to(d); b=make_model('pyramid',c).to(d)
    b.load_state_dict(a.state_dict(),strict=True)
    assert a.parameter_count()==b.parameter_count()
    x=torch.randint(0,260,(1,12),device=d); x2=x.clone(); x2[:,8:]=(x2[:,8:]+1)%260
    b.eval()
    with torch.no_grad():
        assert torch.allclose(b(x)[:,:8],b(x2)[:,:8],atol=1e-5,rtol=1e-5)
        assert not torch.equal(a.eval()(x),b(x))
    del a; b.train(); b(x).square().mean().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in b.parameters())
    print('AUDIT PASS',b.storage(),mem(d),flush=True)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-005')); p.add_argument('--device',choices=('auto','cuda','cpu'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--stage-steps',type=int,default=384); p.add_argument('--eval-every',type=int,default=384); p.add_argument('--batch',type=int,default=4); p.add_argument('--eval-batch',type=int,default=8); p.add_argument('--seed',type=int,default=42); p.add_argument('--threads',type=int,default=4); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run
    if a.resume:
        cfg=json.loads((root/'manifest.json').read_text()); d=device_for(cfg['device']); c=GrowthConfig(**cfg['model']); sets=school(cfg['seed'])
        if cfg['sources']!=sources() or cfg['dataset']!=digest({k:[asdict(r) for r in v] for k,v in sets.items()}) or cfg['torch']!=str(torch.__version__) or cfg['gpu']!=(torch.cuda.get_device_name(d) if d.type=='cuda' else None): raise ValueError('Resume source/data/environment mismatch')
        if digest({k:v for k,v in cfg.items() if k!='run_hash'})!=cfg['run_hash']: raise ValueError('Manifest modified')
    else:
        if min(a.stage_steps,a.eval_every,a.eval_batch,a.threads)<1 or a.batch<4 or a.batch%4 or a.lr<=0: p.error('Positive budgets; batch must be a positive multiple of 4')
        d=device_for(a.device); c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        if a.audit_only: audit(c,d,a.seed,a.threads); return
        sets=school(a.seed); cfg={'schema':1,'model':asdict(c),'device':str(d),'torch':str(torch.__version__),'gpu':torch.cuda.get_device_name(d) if d.type=='cuda' else None,'seed':a.seed,'threads':a.threads,'lr':a.lr,'stage_steps':a.stage_steps,'eval_every':a.eval_every,'batch':a.batch,'eval_batch':a.eval_batch,'sources':sources(),'dataset':digest({k:[asdict(r) for r in v] for k,v in sets.items()}),'counts':{k:len(v) for k,v in sets.items()}}
        cfg['run_hash']=digest(cfg); root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',cfg)
    setup(cfg['seed'],d,cfg['threads']); initial=cpu_state(make_model('sequential',c)); outcomes={}; errors={}
    for arm in ARMS:
        try: out=train_arm(root,arm,c,sets,cfg,d,initial,a.stop_after)
        except torch.cuda.OutOfMemoryError as e:
            errors[arm]=str(e); write_json(root/'oom.json',errors); out=False
        clean(d)
        if out is None: print('PAUSED',flush=True); return
        if out is not False: outcomes[arm]=out
    # Fixed last checkpoints for both arms; no exam-driven model selection.
    exams={}
    for arm in outcomes:
        try:
            m=make_model(arm,c).to(d); m.load_state_dict(load(root/arm/'selected.pt')['model']); result=diagnostics(m,sets['exam'],d,cfg['eval_batch']); write_json(root/arm/'exam.json',result); exams[arm]=compact(result); del m
        except torch.cuda.OutOfMemoryError as e: errors[arm+'_exam']=str(e)
        clean(d)
    matched=all(k in outcomes for k in ARMS) and all(outcomes[ARMS[0]][k]==outcomes[ARMS[1]][k] for k in ('updates','examples','target_tokens','stream_hash','exposures'))
    paired=compare(*(json.loads((root/a/'exam.json').read_text()) for a in ARMS)) if matched and len(exams)==2 else None
    write_json(root/'summary.json',{'outcomes':outcomes,'exams':exams,'paired_sequential_to_pyramid':paired,'errors':errors,'matched_training_stream':matched})
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in sources(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
