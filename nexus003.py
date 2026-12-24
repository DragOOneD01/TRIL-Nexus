"""NEXUS-003: native progressive rank growth, packed consolidation and matched control."""
import argparse, gc, hashlib, json, random, time, zipfile
from dataclasses import asdict
from pathlib import Path
import torch
from nexus.checkpoint import ROOT,save,load,write_json,file_hash,capture_rng,restore_rng
from nexus.factorized.provenance import source_hashes as old_hashes
from nexus.config import TrainConfig
from nexus.learning import setup,device_for,update
from nexus.inference import evaluate
from nexus.data import batch as make_batch
from nexus.growth.model import GrowthConfig,GrowthNexus
from nexus.growth.school import lessons,fingerprint,sample

def hashes():
    out=old_hashes()
    for p in [ROOT/'nexus003.py',*sorted((ROOT/'nexus/growth').glob('*.py'))]:
        out[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out

def cpu_state(m): return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}
def snapshot(m): return {'config':asdict(m.config),'topology':m.topology(),'model':cpu_state(m)}
def restore(s,device):
    m=GrowthNexus(GrowthConfig(**s['config']),**s['topology']); m.load_state_dict(s['model'],strict=True); return m.to(device)
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def clean(device):
    gc.collect()
    if device.type=='cuda': torch.cuda.empty_cache()
def mem(device):
    if device.type!='cuda': return None
    torch.cuda.synchronize(device)
    return {'allocated_bytes':torch.cuda.memory_allocated(device),'reserved_bytes':torch.cuda.memory_reserved(device),
            'peak_allocated_bytes':torch.cuda.max_memory_allocated(device),'peak_reserved_bytes':torch.cuda.max_memory_reserved(device)}
def reset_mem(device):
    if device.type=='cuda': torch.cuda.reset_peak_memory_stats(device)

def parity_inputs(sets,index,device,batch_size,context):
    from nexus.data import TOK
    for j in range(index+1):
        for k in ('dev_pairs','dev_form'):
            rows=sets[j][k]
            for i in range(0,len(rows),batch_size):
                seq=[TOK.prompt(r.prompt) for r in rows[i:i+batch_size]]
                x=torch.full((len(seq),max(map(len,seq))),TOK.PAD,dtype=torch.long,device=device)
                for j0,s in enumerate(seq): x[j0,:len(s)]=torch.tensor(s,device=device)
                if x.shape[1]>context: raise ValueError('Context exceeded')
                yield x

@torch.no_grad()
def capture_logits(model,sets,index,device,batch_size):
    model.eval(); out=[]
    for x in parity_inputs(sets,index,device,batch_size,model.config.context):
        logits=model(x)
        if not torch.isfinite(logits).all(): raise FloatingPointError('Nonfinite parity logits')
        out.append(logits.cpu())
    return out

@torch.no_grad()
def check_parity(before,after,sets,index,device,batch_size):
    # Sequential comparison: reference logits on CPU, not a second model in VRAM.
    maxdiff=0.; exact=True; same=True; n=0; count=0
    after.eval()
    for x in parity_inputs(sets,index,device,batch_size,after.config.context):
        a=before[count]; b=after(x).cpu(); count+=1
        if not torch.isfinite(b).all(): raise FloatingPointError('Nonfinite parity logits')
        maxdiff=max(maxdiff,float((a-b).abs().max())); exact=exact and torch.equal(a,b)
        same=same and torch.equal(a.argmax(-1),b.argmax(-1)); n+=len(x)
    if count!=len(before): raise RuntimeError('Parity batch count mismatch')
    return {'prompts':n,'max_abs_logit_difference':maxdiff,'exact_logits':exact,'all_argmax_equal':same,'pass':same and maxdiff<=1e-6}

def dev(m,sets,index,device,bs):
    return {f'G{j}_{k}':evaluate(m,sets[j][k],device,batch_size=bs) for j in range(index+1) for k in ('dev_pairs','dev_form')}
def score(res,index):
    v=[res[f'G{index}_{k}'] for k in ('dev_pairs','dev_form')]
    return sum(x['correct'] for x in v),sum(x['total'] for x in v)
def old_correct(res,index):
    return {p['prompt'] for k,v in res.items() if not k.startswith(f'G{index}_') for p in v['predictions'] if p['correct']}
def compact(res): return {k:{'correct':v['correct'],'total':v['total'],'by_family':v['by_family']} for k,v in res.items()}
def gate_metrics(res,baseline,index,min_dev,max_losses):
    new,total=score(res,index); base,_=score(baseline,index)
    lost=sorted(old_correct(baseline,index)-old_correct(res,index)); gained=sorted(old_correct(res,index)-old_correct(baseline,index))
    # G0 sets the baseline, not a declaration of conceptual mastery.
    eligible=new/total>=min_dev and (index==0 or new>base) and len(lost)<=max_losses
    return {'new_correct':new,'new_total':total,'baseline_new_correct':base,'lost_old':lost,'gained_old':gained,'eligible':eligible,
            'sets':compact(res)}

def run_stage(root,arm,index,config,sets,device,rank_control=None,stop_after=None):
    path=root/arm/f'G{index}'; path.mkdir(parents=True,exist_ok=True)
    outcome_path=path/'outcome.json'
    if outcome_path.exists():
        out=read(outcome_path)
        for name,digest in out['checkpoint_hashes'].items():
            if file_hash(path/name)!=digest: raise RuntimeError('Committed checkpoint corrupted: '+name)
        return out
    c=GrowthConfig(**config['model']); tc=TrainConfig(steps=config['steps'],batch=config['batch'],lr=config['lr'],seed=config['seed'],eval_every=config['eval_every'])
    bs=config['eval_batch']; sampler=random.Random(tc.seed+1000+index*100)
    resume=path/'resume.pt'; setup(tc.seed+index,device,config['threads'])
    reset_mem(device); start_time=time.perf_counter()
    if resume.exists():
        cp=load(resume)
        if cp['run_hash']!=config['run_hash'] or cp['arm']!=arm or cp['index']!=index or cp['rank_control']!=rank_control: raise RuntimeError('Resume incompatible')
        m=restore(cp['current'],device); opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=tc.lr,weight_decay=tc.weight_decay,foreach=False,fused=False)
        opt.load_state_dict(cp['optimizer']); restore_rng(cp['rng'],sampler,device)
        step=cp['step']; baseline=cp['baseline']; history=cp['history']; best=cp['best']; fallback=cp['fallback']; parity=cp['parity']; elapsed=cp['elapsed']; counters=cp['counters']; peak=cp['peak']; del cp
        print(f'{arm} G{index} RESUME {step}',flush=True)
    else:
        parity=None
        if index==0:
            if arm=='control': c=GrowthConfig(**{**asdict(c),'rank':rank_control})
            m=GrowthNexus(c).to(device)
        else:
            prior=root/arm/f'G{index-1}'/'selected.pt'
            m=restore(load(prior),device)
            if arm=='growth':
                # Preserve exact committed parent, then grow without updating old tensors.
                before=capture_logits(m,sets,index,device,bs); before_dev=dev(m,sets,index,device,bs); m.grow()
                parity=check_parity(before,m,sets,index,device,bs); del before
                parity['greedy_validation_equal']=dev(m,sets,index,device,bs)==before_dev
                parity['pass']=parity['pass'] and parity['greedy_validation_equal']; parity['transition_memory']=mem(device)
                if not parity['pass']: raise RuntimeError('Growth parity failed; parent remains committed')
                del before_dev; clean(device)
        baseline=dev(m,sets,index,device,bs)
        step=0; history=[]; best=None; fallback=None; elapsed=0.; counters={'examples':0,'input_tokens':0,'target_tokens':0}; peak=None
        opt=torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=tc.lr,weight_decay=tc.weight_decay,foreach=False,fused=False)
        write_json(path/'baseline.json',baseline)
        # Reset after temporary parity copy, report train/evaluation peak separately.
        reset_mem(device)
    storage=m.storage()
    print(f'{arm} G{index} rank={storage["rank_total_per_matrix"]} trainable={storage["trainable_parameters"]:,} packed={storage["packed_factor_bytes"]:,}',flush=True)
    losses=[]; norms=[]
    def save_gate(step,res):
        nonlocal best,fallback,peak,losses,norms
        met=gate_metrics(res,baseline,index,config['min_dev'],config['max_losses'])
        key=(met['new_correct'],-len(met['lost_old']),len(met['gained_old']))
        # Step zero is eligible only for diagnostic fallback, never new learning acceptance.
        met['eligible']=met['eligible'] and step>0
        candidate=None
        if fallback is None or key>tuple(fallback['key']):
            candidate={'key':key,'step':step,'metrics':met,'state':snapshot(m)}; fallback=candidate
        if met['eligible'] and (best is None or key>tuple(best['key'])):
            best=candidate if candidate is not None else {'key':key,'step':step,'metrics':met,'state':snapshot(m)}
        mm=mem(device)
        if mm is not None:
            peak={k:max(mm[k],(peak or {}).get(k,0)) for k in mm if k.startswith('peak_')}
        history.append({'step':step,**met,'loss':sum(losses)/len(losses) if losses else None,'grad_norm':sum(norms)/len(norms) if norms else None,'memory':mm})
        losses=[]; norms=[]
        write_json(path/f'dev_{step:06d}.json',res)
        save(resume,{'run_hash':config['run_hash'],'arm':arm,'index':index,'rank_control':rank_control,'step':step,'current':snapshot(m),'optimizer':opt.state_dict(),'rng':capture_rng(sampler,device),'baseline':baseline,'history':history,'best':best,'fallback':fallback,'parity':parity,'elapsed':elapsed+time.perf_counter()-start_time,'counters':counters,'peak':peak})
        print(f'{arm} G{index} {step}/{tc.steps} new={met["new_correct"]}/{met["new_total"]} old_lost={len(met["lost_old"])} eligible={met["eligible"]}',flush=True)
    if not resume.exists(): save_gate(0,baseline)
    for s in range(step+1,tc.steps+1):
        rows=sample(sets,index,sampler,tc.batch)
        loss,norm,targets,inputs=update(m,opt,rows,tc,device)
        losses.append(loss); norms.append(norm); counters['examples']+=len(rows); counters['target_tokens']+=targets; counters['input_tokens']+=inputs
        if s%tc.eval_every==0 or s==tc.steps:
            save_gate(s,dev(m,sets,index,device,bs))
            if stop_after is not None and s>=stop_after and s<tc.steps: return None
    # Selection is locked before any exam. Always save diagnostic candidate, even if rejected.
    chosen=best or fallback; accepted=best is not None
    save(path/'candidate.pt',chosen['state']); del m,opt,best,fallback; clean(device)
    m=restore(chosen['state'],device); compression=None; selected_metrics=chosen['metrics']; selected_step=chosen['step']
    if arm=='growth' and accepted:
        reset_mem(device); before=capture_logits(m,sets,index,device,bs); m.consolidate()
        compression=check_parity(before,m,sets,index,device,bs); del before; clean(device)
        if compression['pass']:
            # Exact greedy validation answers also required, including EOS.
            res=dev(m,sets,index,device,bs); expected=gate_metrics(res,baseline,index,config['min_dev'],config['max_losses'])
            original=read(path/f'dev_{selected_step:06d}.json')
            if res!=original: compression['pass']=False; compression['greedy_validation_equal']=False
            else: compression['greedy_validation_equal']=True
        compression['transition_memory']=mem(device)
        accepted=accepted and compression['pass']
    if arm=='control' or accepted: save(path/'selected.pt',snapshot(m))
    # Rejection leaves earlier selected.pt untouched, and no new accepted checkpoint.
    files=['candidate.pt']+(['selected.pt'] if arm=='control' or accepted else [])
    outcome={'arm':arm,'generation':index,'accepted':accepted,'selected_step':selected_step,'selection':selected_metrics,'baseline':compact(baseline),'growth_parity':parity,'consolidation_parity':compression,'training_storage':storage,'post_selection_storage':m.storage(),'training_memory_peak':peak,'elapsed_seconds':elapsed+time.perf_counter()-start_time,'counters':counters,'history':history,'checkpoint_hashes':{f:file_hash(path/f) for f in files}}
    write_json(outcome_path,outcome); del m; clean(device)
    print(f'{arm} G{index}: {"ACCEPTED" if accepted else "REJECTED"} step={selected_step}',flush=True)
    return outcome

def exam(root,arm,outcomes,sets,device,bs):
    for out in outcomes:
        i=out['generation']; path=root/arm/f'G{i}'
        for f in ('candidate.pt','selected.pt'):
            if f not in out['checkpoint_hashes']: continue
            if file_hash(path/f)!=out['checkpoint_hashes'][f]: raise RuntimeError('Exam checkpoint corrupted')
            m=restore(load(path/f),device); res={f'G{j}_{k}':evaluate(m,sets[j][k],device,batch_size=bs) for j in range(i+1) for k in ('exam_pairs','exam_form','exam_both')}
            write_json(path/f'exam_{Path(f).stem}.json',res); del m; clean(device)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--run',type=Path,default=Path('runs/NEXUS-003')); p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto'); p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true'); p.add_argument('--steps',type=int,default=1024); p.add_argument('--eval-every',type=int,default=128); p.add_argument('--batch',type=int,default=8); p.add_argument('--eval-batch',type=int,default=8); p.add_argument('--generations',type=int,default=4); p.add_argument('--min-dev',type=float,default=.5); p.add_argument('--max-losses',type=int,default=0); p.add_argument('--seed',type=int,default=42); p.add_argument('--lr',type=float,default=3e-4); p.add_argument('--threads',type=int,default=4); p.add_argument('--stop-after',type=int)
    a=p.parse_args(argv); root=a.run
    if a.resume and a.audit_only: p.error('Audit cannot resume')
    if a.resume:
        config=read(root/'manifest.json'); device=device_for(config['environment']['device']); sets=lessons(config['seed'])
        env={'device':str(device),'torch':str(torch.__version__),'gpu':torch.cuda.get_device_name(device) if device.type=='cuda' else None}
        if config['source_hashes']!=hashes() or config['dataset_sha256']!=fingerprint(sets) or config['environment']!=env: raise RuntimeError('Source, dataset or environment changed')
    else:
        if not 1<=a.generations<=4 or min(a.steps,a.eval_every,a.batch,a.eval_batch,a.threads)<1 or a.batch<2 or a.lr<=0 or not 0<=a.min_dev<=1 or a.max_losses<0: p.error('Invalid configuration')
        device=device_for(a.device); sets=lessons(a.seed)
        c=GrowthConfig(width=64 if a.small else 1024,heads=4 if a.small else 16,layers=2 if a.small else 8,context=128 if a.small else 1024,ff_mult=2 if a.small else 4,rank=8 if a.small else 128)
        config={'schema':1,'model':asdict(c),'steps':a.steps,'eval_every':a.eval_every,'batch':a.batch,'eval_batch':a.eval_batch,'generations':a.generations,'min_dev':a.min_dev,'max_losses':a.max_losses,'seed':a.seed,'lr':a.lr,'threads':a.threads,'source_hashes':hashes(),'dataset_sha256':fingerprint(sets),'sets':[{k:len(v) for k,v in s.items()} for s in sets],'environment':{'device':str(device),'torch':str(torch.__version__),'gpu':torch.cuda.get_device_name(device) if device.type=='cuda' else None}}
        from nexus.config import digest
        config['run_hash']=digest(config)
        if a.audit_only:
            setup(a.seed,device,a.threads); m=GrowthNexus(c).to(device); x,_=make_batch(sets[0]['train'][:2],c.context,device); out=m(x); assert torch.isfinite(out).all(); out.square().mean().backward(); m.zero_grad(set_to_none=True); before=capture_logits(m,sets,0,device,a.eval_batch); m.consolidate(); report=check_parity(before,m,sets,0,device,a.eval_batch); assert report['pass'],report; del before; before=capture_logits(m,sets,1,device,a.eval_batch); m.grow(); report=check_parity(before,m,sets,1,device,a.eval_batch); assert report['pass'],report; del before; m(x).square().mean().backward(); print('AUDIT PASS',m.storage(),mem(device),flush=True); return
        root.mkdir(parents=True,exist_ok=False); write_json(root/'manifest.json',config)
    results={'growth':[],'control':[]}; stop='generation_budget'; control_stop='completed'; oom_marker=root/'growth_oom.json'
    for i in range(config['generations']):
        if oom_marker.exists() and read(oom_marker)['generation']==i:
            stop='cuda_oom'; break
        try: out=run_stage(root,'growth',i,config,sets,device,stop_after=a.stop_after)
        except torch.cuda.OutOfMemoryError as e:
            write_json(oom_marker,{'generation':i,'error':str(e),'last_committed_generation':i-1 if i else None}); out=None; stop='cuda_oom'
        if stop=='cuda_oom':
            clean(device); print('CUDA OOM: prior committed generation preserved; reporting completed stages',flush=True); break
        if out is None: print('PAUSED',flush=True); return
        results['growth'].append(out)
        if not out['accepted']: stop='rejected'; break
    # Fixed rank equals highest completed attempted generation. OOM stage has no complete budget.
    control_rank=config['model']['rank']*len(results['growth'])
    for i in range(len(results['growth'])):
        marker=root/'control_oom.json'
        if marker.exists() and read(marker)['generation']==i:
            control_stop='cuda_oom'; break
        try: out=run_stage(root,'control',i,config,sets,device,rank_control=control_rank,stop_after=a.stop_after)
        except torch.cuda.OutOfMemoryError as e:
            write_json(marker,{'generation':i,'error':str(e)}); control_stop='cuda_oom'; out=None
        if control_stop=='cuda_oom': clean(device); break
        if out is None: print('PAUSED',flush=True); return
        results['control'].append(out)
    # No held-out exam accessed by checkpoint selection or growth acceptance.
    for arm,outs in results.items():
        try: exam(root,arm,outs,sets,device,config['eval_batch'])
        except torch.cuda.OutOfMemoryError as e: write_json(root/f'{arm}_exam_oom.json',{'error':str(e)})
        clean(device)
    summary={'control_rank':control_rank,'growth_stop':stop,'control_stop':control_stop,'last_accepted_generation':max((o['generation'] for o in results['growth'] if o['accepted']),default=None),'arms':results}
    for arm,outs in results.items():
        for out in outs:
            path=root/arm/f'G{out["generation"]}'; out['exams']={f.stem:compact(read(f)) for f in sorted(path.glob('exam_*.json'))}
    write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*.json')): z.write(f,f.relative_to(root))
        for k in hashes(): z.write(ROOT/k,'source/'+k)
    print('REPORT',report,flush=True)

if __name__=='__main__': main()
