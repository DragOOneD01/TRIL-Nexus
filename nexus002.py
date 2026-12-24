"""Run independent NEXUS-002 arms with a fixed curriculum and automatic exam archive."""
import argparse,json,time,zipfile,gc
from pathlib import Path
import torch
from nexus.factorized.model import ARMS,arm_config
from nexus.factorized import train_arm,evaluate_arm
from nexus.factorized.provenance import source_hashes
from nexus.checkpoint import write_json,latest,load,file_hash

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-002')); p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto'); p.add_argument('--threads',type=int,default=4)
    p.add_argument('--small',action='store_true'); p.add_argument('--audit-only',action='store_true'); p.add_argument('--resume',action='store_true')
    p.add_argument('--steps',type=int,default=512); p.add_argument('--batch',type=int,default=8); p.add_argument('--eval-every',type=int,default=64); p.add_argument('--seed',type=int,default=42)
    p.add_argument('--stop-after',type=int,help='Planned stop at gate of first incomplete arm')
    a=p.parse_args(argv); root=a.run
    if min(a.steps,a.batch,a.eval_every,a.threads)<1: p.error('Positive configuration required')
    if a.resume and a.audit_only: p.error('Audit cannot resume')
    common=['--device',a.device,'--threads',str(a.threads)]
    cfg={'small':a.small,'steps':a.steps,'batch':a.batch,'eval_every':a.eval_every,'seed':a.seed,'device':a.device,'threads':a.threads,'source_hashes':source_hashes()}
    if a.resume:
        cfg=json.loads((root/'suite.json').read_text(encoding='utf-8'))
        if cfg['source_hashes']!=source_hashes(): raise RuntimeError('Source mismatch')
        common=['--device',cfg['device'],'--threads',str(cfg['threads'])]
    elif not a.audit_only:
        root.mkdir(parents=True,exist_ok=False); write_json(root/'suite.json',cfg)
    for arm in ARMS:
        run=root/arm; print(f'\n=== {arm.upper()} ===',flush=True)
        opts=['--arm',arm,'--steps',str(cfg['steps']),'--batch',str(cfg['batch']),'--eval-every',str(cfg['eval_every']),'--seed',str(cfg['seed'])]+(['--small'] if cfg['small'] else [])
        if a.audit_only: train_arm.main(common+opts+['--audit-only']); continue
        if run.exists():
            if not a.resume: raise RuntimeError('Arm already exists')
            try: cp_path=latest(run)
            except FileNotFoundError: raise RuntimeError(f'No checkpoint in {run}; remove only this incomplete arm directory and resume')
            cp=load(cp_path); completed=cp['step']==cfg['steps']; del cp
            opts=['--resume',str(run)]
        else: completed=False; opts+=['--run',str(run)]
        if not completed:
            if a.stop_after is not None: opts+=['--stop-after',str(a.stop_after)]
            train_arm.main(common+opts)
            cp=load(latest(run)); completed=cp['step']==cfg['steps']; del cp
            if not completed: print('SUITE PAUSED',flush=True); return
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    if a.audit_only: print('ALL FOUR AUDITS PASS',flush=True); return
    # No examination until all arms have completed their training.
    reports={}; summary={}
    for arm in ARMS:
        run=root/arm
        report=evaluate_arm.main(common+['--run',str(run)]); reports[arm]=report
        with zipfile.ZipFile(report) as z:
            key=next(k for k in z.namelist() if k.endswith('/summary.json'))
            summary[arm]={'scores':json.loads(z.read(key)),'manifest':json.loads(z.read('manifest.json'))}
            for k in z.namelist():
                if k.endswith(('/packed_export.json','/rotation_diagnostic.json')): summary[arm][Path(k).stem]=json.loads(z.read(k))
        gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()
    write_json(root/'summary.json',summary)
    out=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}.zip'
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        z.write(root/'suite.json','suite.json'); z.write(root/'summary.json','summary.json')
        for arm,r in reports.items():
            with zipfile.ZipFile(r) as src:
                for k in src.namelist():
                    if not k.startswith('source/'): z.writestr(arm+'/'+k,src.read(k))
        from nexus.checkpoint import ROOT
        for k in source_hashes(): z.write(ROOT/k,'source/'+k)
    print(f'SUITE REPORT {out}',flush=True)

if __name__=='__main__': main()
