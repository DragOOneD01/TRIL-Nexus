"""NEXUS-079 frozen language-to-memory addressing and isolated evaluation."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import address
from address import parent, memory
from nexus.checkpoint import file_hash
import nexus076r2_validate as retention

HERE = Path(__file__).resolve().parent
ROOT = address.ROOT
REPRODUCED = ROOT/'NEXUS-078/runs/1797698915681534700'
ORIGINAL = ROOT/'NEXUS-078/runs/1797698244973044400'


def write(path,value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,indent=2,ensure_ascii=False)


class Evaluator:
    def __init__(self,accept):
        argv = [sys.executable,'-B',str(HERE/'evaluator.py')]
        if accept:
            argv.append(str(accept.resolve()))
        self.proc = subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')

    def call(self,op,**kwargs):
        self.proc.stdin.write(json.dumps(dict(op=op,**kwargs))+'\n')
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError('Evaluator exited unexpectedly')
        reply=json.loads(line)
        if 'error' in reply:
            raise RuntimeError(reply['error'])
        return reply['reply']

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)
        self.proc.stdout.close()


def rollup(outcomes,grade,fresh):
    by_family=defaultdict(dict)
    for row in outcomes:
        ident=row['id']
        family=grade[ident]['family']
        expected=grade[ident]['expected']
        for arm,result in row['arms'].items():
            count=by_family[family].setdefault(arm,Counter())
            actual=result['value']
            count.update(total=1,correct=int(actual==expected),abstained=int(actual is None),
                         wrong=int(actual is not None and actual!=expected),
                         controller_calls=result.get('controller_calls',0))
            for event in result.get('trace',[]):
                count['retrieval_positions']+=event.get('associative',{}).get('positions',0)
                count['recovery_steps']+=int('recovery' in event)
                run=event.get('investigation',{})
                if isinstance(run,dict):
                    count['observations']+=len(run.get('observations',{}))
                    count['recurrent_trials']+=sum('native' in x for x in run.get('native_predictions',[]))
    for row in fresh:
        case=grade[row['id']]
        for arm in ('committed','empty'):
            count=by_family[case['family']].setdefault('fresh_'+arm,Counter())
            value=row[arm]['value']
            count.update(total=1,correct=int(value==case['expected']),abstained=int(value is None),
                         wrong=int(value is not None and value!=case['expected']))
    return by_family


def sources():
    files = [*HERE.glob('*.py'),*list((ROOT/'NEXUS-078').glob('*.py')),
             REPRODUCED/'summary.json',REPRODUCED/'semantic_memory.jsonl',
             ORIGINAL/'summary.json',ORIGINAL/'semantic_memory.jsonl']
    return {str(p):file_hash(p) for p in files}


def experiment(args,out,report):
    report['source_before']=sources()
    before=json.loads((ORIGINAL/'summary.json').read_text(encoding='utf-8'))
    after=json.loads((REPRODUCED/'summary.json').read_text(encoding='utf-8'))
    report['078_reproduction']=dict(run=REPRODUCED.name,integrity=after['checkpoint_integrity'],
        positive=[after['metrics']['complete'][key] for key in ('positive_correct','positive')],
        reload=[after['metrics']['reload_keyed'][key] for key in ('correct','episodes')],
        baseline_match=all(after['metrics'][key]==before['metrics'][key] for key in
                           ('complete','no_feedback','reload_keyed','unseen_raw_form','counterfactual')))
    if not report['078_reproduction']['baseline_match']:
        raise RuntimeError('078 replay failed to match protected baseline metrics')
    engine=parent.Engine(args.device)
    journal=memory.Journal.restore(REPRODUCED/'semantic_memory.jsonl')
    if file_hash(REPRODUCED/'semantic_memory.jsonl')!=after['memory_sha256']:
        raise RuntimeError('078 acquired memory identity mismatch')
    evaluator=Evaluator(args.accept_file)
    try:
        public=evaluator.call('public')
        write(out/'public.json',public)
        for lesson in public['acquisition']:
            def observe(card):
                return evaluator.call('observe',id=lesson['id'],arm='acquisition',card=card)
            experience=engine.acquire(lesson,observe)
            for row in experience.pop('engram'):
                journal.append(row)
            report['new_acquisition'].append(dict(id=lesson['id'],**experience))
        journal_path=out/'semantic_memory.jsonl'
        empty_path=out/'empty_memory.jsonl'
        journal.save(journal_path)
        memory.Journal().save(empty_path)
        journal_hash=file_hash(journal_path)
        report['memory_sha256']=journal_hash
        recall=address.Addressing(engine,journal)
        empty=address.Addressing(engine,memory.Journal())
        requests={row['id']:row for row in public['requests']}
        stages=public['stages']
        # Stages are only orchestration metadata. No label enters a learner request.
        for family in ('C1','C2','C3','C4','C5','C5-withheld','unknown','invalid-scope','C6','human-acceptance'):
            records=[]
            for ident,req in requests.items():
                if stages[ident]!=family:
                    continue
                arms={}
                if family=='C1':
                    expression=evaluator.call('keyed',id=ident)
                    arms['A_keyed']=engine.apply(dict(req,expression=expression),journal_path)
                else:
                    arms['B_empty_before']=empty.apply(req)
                    arms['C_address']=recall.apply(req,verify=False)
                    def observe(arm):
                        return lambda card:evaluator.call('observe',id=ident,arm=arm,card=card)
                    arms['D_verified']=recall.apply(req,query=observe('D') if req.get('cards') else None)
                    if req.get('cards'):
                        arms['E_feedback']=recall.apply(req,query=observe('E'),feedback=True)
                        arms['E_no_feedback']=recall.apply(req,query=observe('Eoff'),feedback=False)
                    if family=='C2':
                        arms['C_corrupt']=recall.apply(req,verify=False,corrupt=True)
                        arms['D_recovery']=recall.apply(req,corrupt=True)
                records.append(dict(id=ident,arms=arms))
            report['outcomes'].extend(records)
            print(f'{family}: {len(records)} sealed candidate outputs',flush=True)
            if family=='C2' and (not records or not any(row['arms']['D_verified']['value'] is not None for row in records)):
                raise RuntimeError('No autonomous isolated-expression outputs. Stop before contextual expansion.')
        write(out/'sealed_outputs.json',report['outcomes'])
        report['sealed_outputs_sha256']=file_hash(out/'sealed_outputs.json')
        write(out/'public_reload.json',[requests[ident] for ident in public['reload']])
        cmd=[sys.executable,'-B',str(HERE/'address.py'),'--device',args.device,
             '--journal',str(journal_path),'--empty',str(empty_path),
             '--public',str(out/'public_reload.json'),'--out',str(out/'fresh_runtime.json')]
        closed=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',timeout=200)
        (out/'reload_execution.log').write_text(closed.stdout+closed.stderr,encoding='utf-8')
        if closed.returncode:
            raise RuntimeError('Fresh runtime failed; see reload_execution.log')
        fresh=json.loads((out/'fresh_runtime.json').read_text(encoding='utf-8'))
        if fresh['pid']==os.getpid() or file_hash(journal_path)!=journal_hash:
            raise RuntimeError('Fresh-runtime isolation or memory integrity failure')
        evaluator.call('seal')
        grade=evaluator.call('grade')
        write(out/'grader_only.json',grade)
        report['metrics']=rollup(report['outcomes'],grade,fresh['results'])
        report['fresh_integrity']=fresh['integrity']
        causal=Counter()
        for episode in report['outcomes']:
            if 'E_feedback' not in episode['arms']:
                continue
            expected=grade[episode['id']]['expected']
            a,b=(episode['arms'][arm] for arm in ('E_feedback','E_no_feedback'))
            causal.update(total=1,win=int(a['value']==expected and b['value']!=expected),
                          loss=int(a['value']!=expected and b['value']==expected))
            left,right=([n['native'] for event in output['trace'] for n in
                         event.get('investigation',{}).get('native_predictions',[]) if 'native' in n] for output in (a,b))
            for x,y in zip(left,right):
                if 'embedding_hash' in x and 'embedding_hash' in y:
                    causal.update(comparable_routes=1,embedding_changed=int(x['embedding_hash']!=y['embedding_hash']),
                                  chosen_symbol_changed=int(x['chosen_symbol']!=y['chosen_symbol']))
        report['feedback_causal']=causal
    finally:
        evaluator.close()
    if not args.mechanism_only:
        print('Replaying protected 021R1 and integrated 015IR3 suites',flush=True)
        retention.retain(engine.core,out,report)
    report['integrity']=engine.integrity()
    report['source_after']=sources()
    frozen=(report['source_after']==report['source_before'] and report['integrity']['files'] and
            report['integrity']['additional'] and all(report['integrity']['weights'].values()) and
            report['fresh_integrity']['files'] and report['fresh_integrity']['additional'] and
            all(report['fresh_integrity']['weights'].values()))
    report['frozen']=frozen
    report['status']='PARTIAL' if frozen else 'INTEGRITY_FAILURE'


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    cli.add_argument('--accept-file',type=Path)
    cli.add_argument('--mechanism-only',action='store_true')
    args=cli.parse_args()
    out=HERE/'runs'/str(time.time_ns())
    out.mkdir(parents=True,exist_ok=False)
    report=dict(version='NEXUS-079',status='BLOCKED',promotion=False,optimizer_updates=0,
                new_trainable_parameters=0,outcomes=[],new_acquisition=[],retention={},command=sys.argv)
    start=time.perf_counter()
    try:
        experiment(args,out,report)
    except Exception:
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        spec=importlib.util.spec_from_file_location('nexus077_resources',ROOT/'NEXUS-077/reproduce.py')
        resources=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resources)
        report.update(seconds=time.perf_counter()-start,**resources.resource_peak())
        write(out/'summary.json',report)
        print(report['status'],out,flush=True)
    return int(report['status']!='PARTIAL')


if __name__=='__main__':
    raise SystemExit(main())

