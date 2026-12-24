"""NEXUS-082 owner-run Phase A laboratory and historical retention."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import gc
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile,ZIP_DEFLATED

import torch

HERE=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE.parent/'NEXUS-081R1'))
from bridge081 import Cognitive,ROOT,file_hash
from protocol082 import append, read, write, VERSION, MODES, BUDGET, MAX_HYPOTHESES, SEED
from native082 import Researcher
import nexus010 as memory

MANIFEST=read(HERE/'parent_manifest.json')
JOURNALS={'HYPOTHESIS':'HYPOTHESIS_JOURNAL.jsonl','EXPERIMENT':'EXPERIMENT_JOURNAL.jsonl',
          'DISCOVERY':'DISCOVERY_JOURNAL.jsonl'}


class Laboratory:
    def __init__(self):
        self.proc=subprocess.Popen([sys.executable,'-B',str(HERE/'examiner082.py')],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')

    def request(self,op,**payload):
        self.proc.stdin.write(json.dumps(dict(op=op,**payload),allow_nan=False)+'\n')
        self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:
            raise RuntimeError('Isolated laboratory stopped before supplying a receipt')
        result=json.loads(line)
        if 'error' in result:
            raise RuntimeError(result['error'])
        return result['reply']

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=10)
        finally:
            self.proc.stdout.close()
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()


def manifest():
    frozen={}
    for rel,digest in MANIFEST['artifacts'].items():
        path=ROOT/rel
        if not path.is_file() or file_hash(path)!=digest:
            raise ValueError(f'Protected research dependency invalid: {rel}')
        frozen[str(path)]=digest
    return frozen


def check_engine(cognitive,report):
    engine=cognitive.engine
    report['native_weights_unchanged']=all(engine.hash_model(m)==cognitive.rt.before[k]
                                           for k,m in cognitive.rt.allmodels.items())
    report['academy_and_epistemic_unchanged']=engine.extra_before==[
        engine.hash_model(m) for m in (engine.academy.model,engine.verifier)]
    if not (report['native_weights_unchanged'] and report['academy_and_epistemic_unchanged']):
        raise RuntimeError('Inherited native state changed')


def acquisition(cognitive,lab,public,folder):
    for filename in JOURNALS.values():
        (folder/filename).touch(exist_ok=False)
    warm=[]
    calls={}
    for arm in MODES:
        researcher=Researcher(cognitive,arm,random.Random(SEED+1),
                              lambda name,row:append(folder/JOURNALS[name],dict(arm=arm,**row)))
        for scope in public:
            print(arm,scope['id'],flush=True)
            out=researcher.investigate(scope,lambda key:lab.request('observe',arm=arm,world=scope['id'],probe=key))
            warm.append(out)
        researcher.journal.save(folder/f'{arm}-native-memory.jsonl')
        researcher.receipts.save(folder/f'{arm}-observations.jsonl')
        calls[arm]=dict(researcher.calls)
    return warm,calls


def cold(args):
    manifest()
    cognitive=Cognitive(args.device)
    public=read(args.public)
    rows=[]
    for arm in MODES:
        researcher=Researcher(cognitive,arm,random.Random(SEED+1),lambda *_:None)
        journal=memory.Journal.restore(args.journal_root/f'{arm}-native-memory.jsonl')
        for world in public:
            scope=world['id']
            record=researcher.lookup(journal,scope,'supported-program')
            if record and record.graph!=(('scope',scope),('kind','supported-program')):
                raise ValueError('Restored proposal record has mismatched scope')
            program=tuple(v for _,v in sorted(record.typed)) if record else None
            value=[researcher.predict_many(p,[program])[0]['outcome'] if program else None
                   for p in world['holdouts']]
            restored=dict(arm=arm,world=scope,program=program,predictions=value,
                          original_record_id=record.id if record else None)
            rows.append(restored)
    check_engine(cognitive,{})
    write(args.output,rows)


def evaluate(warm,graded,report):
    joined={(x['arm'],x['world']):x for x in warm}
    counts=defaultdict(Counter)
    pairs=defaultdict(list)
    for result in graded['rows']:
        a=result['arm']
        trace=joined[a,result['world']]
        scores=counts[a]
        scores.update(worlds=1,warm_correct=sum(result['warm']),warm_total=len(result['warm']),
                      exact_program=result['exact_program'],cold_retained=result['retained'],
                      cold_transfer=result['cold_transfer'],paid=result['paid'],committed=result['committed'],
                      refuted_proposals=len(trace['refuted']),verified_recovery=result['exact_program'] and trace['recovered'],
                      newly_proposed_correct=result['exact_program'] and trace['discovered_after_probe'],
                      hypothesis_count=len(trace['proposals']),attempted_proposals=trace['attempts'],
                      unsupported_commitments=result['committed'] and not result['exact_program'])
        pairs[a,result['pair']].append(result['exact_program'])
    for (arm,_),values in pairs.items():
        counts[arm]['counterfactual_pairs']+=1
        counts[arm]['counterfactual_correct']+=int(len(values)==2 and all(values))
    alien,plain=counts['alien'],counts['native']
    gates={
        'new_native_hypotheses_after_evidence':alien['newly_proposed_correct']>=1,
        'evidence_driven_choice':any(row['event']=='purchased_observation' and row['predicted_outcome_partitions']>=2
                                     for row in report.get('alien_events',[])),
        'alien_over_native':alien['warm_correct']>=plain['warm_correct']+2,
        'alien_over_control_policies':all(alien['warm_correct']>counts[a]['warm_correct'] for a in ('fixed','random')),
        'unseen_transfer':alien['warm_correct']*4>=alien['warm_total']*3,
        'verified_revision':alien['verified_recovery']>=1,
        'counterfactual':alien['counterfactual_correct']>=2,
        'cold_retrieval_and_transfer':alien['cold_transfer']>=4,
        'no_unsupported_commitment':alien['unsupported_commitments']==0,
        'equal_observation_budget':all(counts[a]['paid']==counts[a]['worlds']*BUDGET for a in MODES),
    }
    report.update(metrics=counts,gates=gates,research_capability='MEASURED_PASS' if all(gates.values()) else 'NOT_DEMONSTRATED',
                  communication_research='PHASE_B_NOT_RUN',
                  phase_b='REQUIRES_RETENTION_REVIEW' if all(gates.values()) else 'BLOCKED_BY_PHASE_A')


def phase_a(folder,args,report):
    lab=Laboratory()
    try:
        public=lab.request('public')
        write(folder/'public_examination.json',public)
        cognitive=Cognitive(args.device)
        live_inputs=dict(cognitive.rt.paths)
        if args.device=='cuda':
            torch.cuda.reset_peak_memory_stats()
        warm,calls=acquisition(cognitive,lab,public,folder)
        report['native_controller_counters']=calls
        check_engine(cognitive,report)
        report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated() if args.device=='cuda' else 0,
                      cuda_peak_reserved=torch.cuda.max_memory_reserved() if args.device=='cuda' else 0)
        del cognitive
        gc.collect()
        if args.device=='cuda':
            torch.cuda.empty_cache()
        sealed=folder/'sealed_warm_predictions.json'
        write(sealed,warm)
        lab.request('seal',predictions=warm)
        cold_path=folder/'sealed_cold_predictions.json'
        command=[sys.executable,'-B',str(HERE/'run.py'),'--mode','cold','--device',args.device,
                 '--public',str(folder/'public_examination.json'),'--journal-root',str(folder),
                 '--output',str(cold_path)]
        completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',
                                 errors='replace',timeout=900)
        with (folder/'cold-process.log').open('x',encoding='utf-8') as fp:
            fp.write(completed.stdout+completed.stderr)
        if completed.returncode:
            raise RuntimeError('Cold researcher failed. See cold-process.log')
        grade=lab.request('grade',cold=read(cold_path))
        write(folder/'sealed_grades.json',grade)
        events=[json.loads(line) for line in (folder/JOURNALS['EXPERIMENT']).read_text(encoding='utf-8').splitlines()]
        report['alien_events']=[row for row in events if row['arm']=='alien' and row['event']=='purchased_observation']
        evaluate(warm,grade,report)
        report.pop('alien_events',None)
        report['status']='MEASURED_PHASE_A'
        return live_inputs
    finally:
        lab.close()


def resources():
    spec=importlib.util.spec_from_file_location('nexus082_resources',ROOT/'NEXUS-077/reproduce.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.resource_peak()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('phase-a','retention','cold'),required=True)
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--public',type=Path)
    parser.add_argument('--journal-root',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.mode=='cold':
        if not all((args.public,args.journal_root,args.output)):
            parser.error('Cold replay requires public probes, journal root and an exclusive output path')
        cold(args)
        return 0
    folder=HERE/'runs'/f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    report=dict(version=VERSION,status='BLOCKED',mode=args.mode,device=args.device,
                optimizer_updates=0,new_parameters=0,promotion='PENDING',command=[sys.executable,*sys.argv])
    begin=time.monotonic()
    frozen={}
    try:
        frozen=manifest()
        if args.mode=='phase-a':
            frozen.update(phase_a(folder,args,report))
        else:
            from native_stages081 import retention
            cognitive=Cognitive(args.device)
            frozen.update(cognitive.rt.paths)
            retention(cognitive,folder,args,report)
            check_engine(cognitive,report)
    except Exception as exc:
        report.update(status='BLOCKED',error=str(exc),traceback=traceback.format_exc(),phase_b='BLOCKED')
        print(report['traceback'],file=sys.stderr)
    finally:
        if frozen:
            changed=[p for p,digest in frozen.items() if not Path(p).is_file() or file_hash(Path(p))!=digest]
            write(folder/'integrity.json',dict(before=frozen,changed=changed))
            report['parent_integrity']='FAIL' if changed else 'UNCHANGED'
            if changed:
                report.update(status='BLOCKED',phase_b='BLOCKED')
        report.update(elapsed_seconds=time.monotonic()-begin,**resources())
        write(folder/'summary.json',report)
        with ZipFile(folder/'report.zip','x',ZIP_DEFLATED,compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name!='report.zip':
                    archive.write(path,'run/'+path.name)
            for path in sorted(HERE.iterdir()):
                if path.is_file() and path.suffix in ('.md','.py','.json'):
                    archive.write(path,'source/'+path.name)
        print(report['status'],folder,flush=True)
    return int(report['status']=='BLOCKED')


if __name__=='__main__':
    sys.exit(main())
