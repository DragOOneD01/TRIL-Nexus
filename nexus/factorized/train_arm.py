import argparse, os, random, time
from dataclasses import asdict
from pathlib import Path
import torch
from nexus.config import TrainConfig
from .model import FactorNexus,FactorConfig,arm_config,ARMS
from nexus.curriculum import build,fingerprint,train_probe
from nexus.tokenizer import ByteTokenizer
from nexus.learning import setup,device_for,make_optimizer,sample_rows,update
from nexus.inference import evaluate
from nexus.checkpoint import write_json,save,load,latest
from .provenance import source_hashes


def main(argv=None):
    p=argparse.ArgumentParser(description='NEXUS-002 factorized training')
    p.add_argument('--arm',choices=ARMS); p.add_argument('--small',action='store_true'); p.add_argument('--device',choices=['auto','cuda','cpu'],default='auto')
    p.add_argument('--steps',type=int); p.add_argument('--batch',type=int); p.add_argument('--lr',type=float)
    p.add_argument('--seed',type=int); p.add_argument('--eval-every',type=int); p.add_argument('--threads',type=int,default=4)
    p.add_argument('--run',type=Path); p.add_argument('--resume',type=Path); p.add_argument('--audit-only',action='store_true')
    p.add_argument('--stop-after',type=int,help='Stop at first saved gate >= this step (for planned interruption)')
    a=p.parse_args(argv); device=device_for(a.device)
    if a.threads<1: p.error('threads must be positive')
    if a.resume and any(v is not None for v in (a.arm,a.steps,a.batch,a.lr,a.seed,a.eval_every,a.run)):
        p.error('Resume restores original settings; do not pass fresh-run options')
    if a.resume and (a.audit_only or a.small): p.error('Audit is for a fresh configuration')
    hashes=source_hashes()
    if a.resume:
        run=a.resume; cp=load(latest(run)); mc=FactorConfig(**cp['model_config']); tc=TrainConfig(**cp['train_config'])
    else:
        mc=arm_config(a.arm or 'control',a.small); tc=TrainConfig(**{k:v for k,v in {'steps':a.steps,'batch':a.batch,'lr':a.lr,'seed':a.seed,'eval_every':a.eval_every}.items() if v is not None})
        run=a.run or Path('runs')/time.strftime('nexus002_%Y%m%d_%H%M%S')
    setup(tc.seed,device,a.threads,tc.deterministic)
    sets=build(tc.seed); ds=fingerprint(sets); tok=ByteTokenizer()
    longest=max(len(tok.sequence(r.prompt,r.answer)) for rows in sets.values() for r in rows)
    if longest+4>mc.context: raise ValueError('Insufficient model context')
    model=FactorNexus(mc).to(device); count=model.parameter_count()
    environment={'torch':str(torch.__version__),'device':str(device),'threads':a.threads,'gpu':torch.cuda.get_device_name(device) if device.type=='cuda' else None}
    info={'schema':2,'storage':model.storage(),'model_config':asdict(mc),'train_config':asdict(tc),'parameter_count':count,'dataset_sha256':ds,
          'set_counts':{k:len(v) for k,v in sets.items()},'train_probe_count':64,'source_hashes':hashes,'environment':environment,'max_example_tokens':longest}
    print(f'NEXUS-002 | {device} | {count:,} parameters | sets={info["set_counts"]} | longest={longest}',flush=True)
    if a.audit_only:
        from nexus.data import batch
        x,y=batch(sets['train'][:2],mc.context,device)
        with torch.no_grad(): logits=model(x)
        assert logits.shape==(*x.shape,260) and torch.isfinite(logits).all() and (y!=-100).sum()==4
        print('AUDIT PASS: dataset, tokenizer, model forward, device',flush=True); return
    opt=make_optimizer(model,tc); sampler=random.Random(tc.seed+1000)
    start=0; history=[]; counters={'examples':0,'input_tokens':0,'target_tokens':0}; best_step=0; best_key=(-1,-1); losses=[]; norms=[]; elapsed=0.0
    if a.resume:
        if cp['schema']!=2 or cp['source_hashes']!=hashes or cp['dataset_sha256']!=ds or cp['environment']!=environment:
            raise RuntimeError('Resume incompatible: source, dataset, environment or schema changed')
        model.load_state_dict(cp['model']); opt.load_state_dict(cp['optimizer']); from nexus.checkpoint import restore_rng
        restore_rng(cp['rng'],sampler,device); start=cp['step']; history=cp['history']; counters=cp['counters']; best_step=cp['best_step']; best_key=tuple(cp['best_key']); elapsed=cp['elapsed_seconds']
        del cp
        write_json(run/'history.json',history)
        print(f'RESUME step={start} best={best_step}',flush=True)
    else:
        run.mkdir(parents=True,exist_ok=False); write_json(run/'manifest.json',info)
    start_time=time.perf_counter(); train_rows=([r for r in sets['train'] if r.family=='copy'],[r for r in sets['train'] if r.family=='position'])
    if device.type=='cuda': torch.cuda.reset_peak_memory_stats(device)
    probe=train_probe(sets,tc.seed)
    def gate(step):
        nonlocal best_key,best_step,losses,norms
        results={k:evaluate(model,sets[k],device,batch_size=16) for k in ('dev_pairs','dev_form')}
        score=sum(v['correct'] for v in results.values()); total=sum(v['total'] for v in results.values())
        # Prefer better worst-set normalized accuracy in ties, then earliest checkpoint.
        key=(score,min(results[k]['correct']/results[k]['total'] for k in results))
        if key>best_key: best_key=key; best_step=step
        rec={'step':step,'dev':{k:{j:v[j] for j in ('correct','total','by_family')} for k,v in results.items()},'dev_correct':score,'dev_total':total,
             'mean_loss_since_gate':sum(losses)/len(losses) if losses else None,'mean_grad_norm_since_gate':sum(norms)/len(norms) if norms else None,
             'counters':dict(counters),'best_step':best_step,'peak_cuda_allocated_bytes':torch.cuda.max_memory_allocated(device) if device.type=='cuda' else None,
             'peak_cuda_reserved_bytes':torch.cuda.max_memory_reserved(device) if device.type=='cuda' else None,
             'elapsed_seconds':elapsed+time.perf_counter()-start_time}
        pr=evaluate(model,probe,device,batch_size=16)
        rec['train_probe']={k:pr[k] for k in ('correct','total','by_family')}
        results['train_probe']=pr
        history.append(rec); losses=[]; norms=[]
        from nexus.checkpoint import capture_rng
        state={**info,'step':step,'model':model.state_dict(),'optimizer':opt.state_dict(),'rng':capture_rng(sampler,device),'history':history,
               'counters':dict(counters),'best_step':best_step,'best_key':list(best_key),'elapsed_seconds':rec['elapsed_seconds']}
        write_json(run/f'dev_{step:06d}.json',results)
        save(run/f'step_{step:06d}.pt',state)
        write_json(run/'history.json',history)
        print(f'GATE {step}/{tc.steps} dev={score}/{total} best={best_step} train_probe={pr["correct"]}/{pr["total"]} loss={rec["mean_loss_since_gate"]}',flush=True)
    if not a.resume: gate(0)
    for step in range(start+1,tc.steps+1):
        rows=sample_rows(train_rows,sampler,tc.batch)
        loss,norm,targets,inputs=update(model,opt,rows,tc,device)
        losses.append(loss); norms.append(norm); counters['examples']+=len(rows); counters['target_tokens']+=targets; counters['input_tokens']+=inputs
        if step%16==0: print(f'UPDATE {step}/{tc.steps} loss={loss:.5f}',flush=True)
        if step%tc.eval_every==0 or step==tc.steps:
            gate(step)
            if a.stop_after is not None and step>=a.stop_after and step<tc.steps:
                print(f'PLANNED STOP: {run}',flush=True); return
    print(f'TRAIN COMPLETE | {run} | best={best_step} | run suite exam for "{run}"',flush=True)

if __name__=='__main__': main()
