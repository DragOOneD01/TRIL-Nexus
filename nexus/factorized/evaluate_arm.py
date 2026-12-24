"""Locked final exam of the latest and validation-selected checkpoints."""
import argparse, time, zipfile
from pathlib import Path
from dataclasses import asdict
import torch
from .model import FactorConfig,FactorNexus,packed_state,restore_packed
from nexus.curriculum import build,fingerprint,train_probe
from nexus.learning import setup,device_for
from nexus.inference import evaluate
from nexus.checkpoint import load,latest,write_json,file_hash,save
from .provenance import source_hashes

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
            model=FactorNexus(FactorConfig(**cp['model_config'])); model.load_state_dict(cp['model']); model.to(device); del cp
            res={k:evaluate(model,rows,device) for k,rows in sets.items() if k!='train'}
            res['train_probe']=evaluate(model,probe,device)
            if step==chosen['final'] and model.config.mode=='binary':
                packed=a.run/'final_packed.pt'; save(packed,packed_state(model))
                # Verify roundtrip using all final evaluation prompts, not just a synthetic tensor.
                del model
                if device.type=='cuda': torch.cuda.empty_cache()
                model=restore_packed(load(packed)).to(device)
                for k,rows in {**{k:v for k,v in sets.items() if k!='train'},'train_probe':probe}.items():
                    if evaluate(model,rows,device)!=res[k]: raise RuntimeError('Packed prediction mismatch: '+k)
                write_json(out/'packed_export.json',{'file':packed.name,'sha256':file_hash(packed),'file_bytes':packed.stat().st_size,'storage':model.storage(),'all_predictions_equal':True,'runtime':'unpacked FP32 factors; no bitwise GEMM'})
            if step==chosen['final'] and model.config.mode=='dense':
                from .geometry import rotation_probe
                block=model.blocks[0]; report={}
                for name,layer in [('qkv',block.attn.qkv),('out',block.attn.out),('ff_up',block.ff[0]),('ff_down',block.ff[2])]:
                    report[name]=rotation_probe(layer.weight,model.config.rank)
                write_json(out/'rotation_diagnostic.json',report)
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
    return report

if __name__=='__main__': main()
