"""Locked final exam of the latest and validation-selected checkpoints."""
import argparse, time, zipfile
from pathlib import Path
from dataclasses import asdict
import torch
from nexus.config import ModelConfig
from nexus.curriculum import build,fingerprint,train_probe
from nexus.backbone import Nexus
from nexus.learning import setup,device_for
from nexus.inference import evaluate
from nexus.checkpoint import load,latest,source_hashes,write_json,file_hash

def main(argv=None):
    p=argparse.ArgumentParser(); p.add_argument('--run',required=True,type=Path); p.add_argument('--device',choices=['auto','cpu','cuda'],default='auto'); p.add_argument('--threads',type=int,default=4); a=p.parse_args(argv)
    device=device_for(a.device); end_path=latest(a.run); end=load(end_path)
    if end['step']!=end['train_config']['steps']: raise RuntimeError('Training incomplete; exam is locked until final gate')
    sets=build(end['train_config']['seed']); hashes=source_hashes()
    if end['source_hashes']!=hashes or end['dataset_sha256']!=fingerprint(sets): raise RuntimeError('Source or dataset mismatch')
    setup(end['train_config']['seed'],device,a.threads,end['train_config']['deterministic'])
    chosen={'initial':0,'best':end['best_step'],'final':end['step']}; probe=train_probe(sets,end['train_config']['seed']); history=end['history']; del end
    out=a.run/('exam_'+time.strftime('%Y%m%d_%H%M%S')); out.mkdir(exist_ok=False)
    by_step={}; summary={}
    for label,step in chosen.items():
        if step not in by_step:
            path=a.run/f'step_{step:06d}.pt'; cp=load(path)
            if cp['source_hashes']!=hashes or cp['dataset_sha256']!=fingerprint(sets) or cp['step']!=step: raise RuntimeError('Checkpoint mismatch')
            model=Nexus(ModelConfig(**cp['model_config'])); model.load_state_dict(cp['model']); model.to(device); del cp
            res={k:evaluate(model,rows,device) for k,rows in sets.items() if k!='train'}
            res['train_probe']=evaluate(model,probe,device)
            by_step[step]={'step':step,'checkpoint_sha256':file_hash(path),'sets':res}; del model
            write_json(out/f'predictions_{step:06d}.json',by_step[step])
        summary[label]={'step':step,'checkpoint_sha256':by_step[step]['checkpoint_sha256'],'sets':{k:{j:v[j] for j in ('correct','total','by_family')} for k,v in by_step[step]['sets'].items()}}
        print(label,step,{k:f'{v["correct"]}/{v["total"]}' for k,v in summary[label]['sets'].items()},flush=True)
    write_json(out/'summary.json',summary)
    write_json(out/'history_from_checkpoint.json',history)
    report=a.run.parent/f'{a.run.name}_{out.name}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for path in [a.run/'manifest.json',a.run/'history.json',*sorted(a.run.glob('dev_*.json')),*sorted(out.glob('*.json'))]: z.write(path,path.relative_to(a.run))
        from nexus.checkpoint import ROOT
        for rel in hashes: z.write(ROOT/rel,'source/'+rel)
    print(f'REPORT {report}',flush=True)

if __name__=='__main__': main()
