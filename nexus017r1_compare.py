"""Run matched NLSL and consequence/calibration experiments in separate processes."""
import argparse, json, subprocess, sys, time, zipfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',choices=['cpu','cuda','auto'],default='cuda');p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--console',action='store_true');a,extra=p.parse_known_args()
 if any(x.split('=')[0] in ('--objective','--run','--checkpoints','--console','--device') for x in extra):p.error('reserved option')
 stamp=time.time_ns();root=a.checkpoints/f'NEXUS-017R1-COMPARE_{stamp}';root.mkdir(parents=True,exist_ok=False)
 script=Path(__file__).with_name('nexus017r1.py');results={}
 for name in ('latent','decision'):
  print('\n=== EXPERIMENT',name.upper(),'===',flush=True)
  args=[sys.executable,str(script),'--device',a.device,'--checkpoints',str(a.checkpoints),'--run',str(root/name),'--objective',name,*extra]
  if name=='decision' and a.console:args.append('--console')
  code=subprocess.call(args);summary=root/name/'summary.json';results[name]=json.loads(summary.read_text(encoding='utf-8')) if summary.is_file() else {'status':'ERROR','returncode':code};results[name]['returncode']=code
  if code!=0:break
 out={'arms':results,'status':'COMPLETE' if len(results)==2 and all(r['returncode']==0 for r in results.values()) else 'INCOMPLETE'}
 if out['status']=='COMPLETE':
  b,c=(results[k] for k in ('latent','decision'))
  out['matched_dataset']=b['dataset_hashes']==c['dataset_hashes'];out['matched_checkpoint']=b['checkpoint_hashes']==c['checkpoint_hashes'];out['matched']=out['matched_dataset'] and out['matched_checkpoint']
  if out['matched']:
   x,y=b['candidate'],c['candidate'];out['decision_minus_latent']={k:y[k]-x[k] for k in ('correct','balanced_accuracy','refinement_gain')};out['decision_minus_latent']['brier']=y['calibration']['multiclass_brier']-x['calibration']['multiclass_brier'];out['decision_minus_latent']['ece']=y['calibration']['ece']-x['calibration']['ece']
  else:out['status']='UNMATCHED'
 (root/'comparison.json').write_text(json.dumps(out,indent=2,allow_nan=False),encoding='utf-8')
 dest=a.checkpoints/f'NEXUS-017R1-COMPARE_report_{stamp}.zip'
 with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
  for f in root.rglob('*.json'):z.write(f,f.relative_to(root))
  for f in (script,Path(__file__)):z.write(f,'source/'+f.name)
 print('COMPARISON',out.get('decision_minus_latent',out['status']),flush=True);print('REPORT',dest,flush=True)
 if out['status']!='COMPLETE':sys.exit(1)
if __name__=='__main__':main()
