"""NEXUS-089R1 device-isolated pilot and examination."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile,ZIP_DEFLATED


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
VERSION='NEXUS-089R1'
PARENT=ROOT/'NEXUS-089'
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-089','NEXUS-088','NEXUS-087','NEXUS-086R2','NEXUS-086R1','NEXUS-085','NEXUS-083R2-E','')]
DATA=PARENT/'dataset'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(path,expected):
    if digest(path)!=expected:
        raise ValueError(f'Seal mismatch at {path}')
    return path


def write(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2,ensure_ascii=True,allow_nan=False)
        stream.write('\n')


def seal_output(path,data):
    write(path,data)
    write(path.with_suffix('.seal.json'),dict(sha256=digest(path)))


def read_sealed(path):
    return read(check(path,read(path.with_suffix('.seal.json'))['sha256']))


def pins():
    for path,sha in read(HERE/'manifest.json')['sources'].items():
        check(ROOT/path,sha)


def dataset(partition,private=False):
    manifest=read(DATA/'manifest.json')
    name=f'{"custodian" if private else "public"}/{partition}.jsonl'
    source=check(DATA/name,manifest['sha256'][name])
    rows=[json.loads(line) for line in source.read_bytes().splitlines()]
    if len(rows)!=manifest['counts'][partition] or len({r['id'] for r in rows})!=len(rows):
        raise ValueError(f'Invalid partition cardinality: {name}')
    if not private and any(set(r)!={'id','text'} for r in rows):
        raise ValueError('Inference inputs require raw English and opaque IDs only.')
    return rows


def emit_to(path):
    started=time.monotonic()

    def emit(stage,result):
        row=dict(event=stage,elapsed=round(time.monotonic()-started,3),**result)
        line=json.dumps(row,ensure_ascii=True,separators=(',',':'),allow_nan=False)
        with path.open('a',encoding='utf-8',newline='\n') as stream:
            stream.write(line+'\n')
        print(line,flush=True)

    return emit


def runtime(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    from bridge089 import Bridge
    return Bridge(device)


def worker_fit(args):
    from fit089 import fit
    core=runtime(args.device)
    output=args.folder
    emit=emit_to(output/'training.jsonl')
    result=fit(core,dataset('study'),dataset('study',private=True),dataset('dev'),
               dataset('dev',private=True),output,args.max_updates,emit,write)
    for item in result['selection'].values():
        item['sha256']=digest(output/item['checkpoint'])
    result.update(version=VERSION,device=args.device,experiment='PILOT')
    seal_output(output/'selection.json',result)


def worker_predict(args):
    core=runtime(args.device)
    from fit089 import ARMS,SEED,channel
    from encoder089 import batch,decode,new_model
    import torch

    selection=read_sealed(args.fit/'selection.json')
    rows=dataset('exam')
    observed={row['id']:record for row,record in zip(rows,core.native.observe(rows),strict=True)}
    # 085 and 088 compare CPU Academy activations with CPU journal cues.
    # Move only the encoder inputs. Preserve the native observation record.
    encoder_inputs={key:dict(tokens=record['tokens'],
                             contextual=record['contextual'].to(core.rt.d),
                             ordered_lexical=record['ordered_lexical'].to(core.rt.d))
                    for key,record in observed.items()}
    emit=emit_to(args.folder/'prediction.jsonl')
    arms={}
    for arm in ARMS:
        choice=selection['selection'][arm]
        artifact=check(args.fit/choice['checkpoint'],choice['sha256'])
        state=torch.load(artifact,map_location='cpu',weights_only=True)
        if (state['arm'],state['step'])!=(arm,choice['step']):
            raise ValueError('Selected checkpoint identity mismatch')
        model=new_model(state['width'],arm,SEED,core.rt.d)
        model.load_state_dict(state['state'],strict=True)
        model.eval().requires_grad_(False)
        items=[]
        with torch.no_grad():
            for offset in range(0,len(rows),12):
                group=rows[offset:offset+12]
                x,pad=batch([encoder_inputs[r['id']] for r in group],channel(arm),core.rt.d)
                out=model(x,pad)
                for i,row in enumerate(group):
                    record=observed[row['id']]
                    graph=decode(out,i,len(record['tokens']))
                    before=core.execute_graph(record['tokens'],graph)
                    revised,evidence=core.correct(record,graph)
                    after=(core.execute_graph(record['tokens'],revised,feedback=True) if evidence['status']=='REVISED'
                           else before)
                    injected=None
                    if arm=='D' and graph['edges'] and all(k=='route' for k,_,_ in graph['edges']):
                        vectors=model.native(out['pair'][i,[a for _,a,_ in graph['edges']],
                                                        [b for _,_,b in graph['edges']]]).cpu()
                        injected=core.execute_graph(record['tokens'],graph,vectors)
                    item=dict(id=row['id'],text=row['text'],tokens=record['tokens'],graph=graph,
                              native=before,corrected_graph=revised,corrected_native=after,
                              independent_evidence=evidence,surrogate_injection=injected)
                    emit('PREDICTION',dict(arm=arm,status=before['status'],**item))
                    items.append(item)
        arms[arm]=items
    if not core.unchanged():
        raise RuntimeError('Historical in-memory weights changed during prediction')
    seal_output(args.folder/'predictions.json',dict(arms=arms,selection_sha=digest(args.fit/'selection.json'),
                                                   historical_weights_unchanged=True))


def native_metrics(output,refs,oracle,field):
    r={x['id']:x for x in refs}
    native={x['id']:x for x in oracle}
    applicable=[row for row in output if r[row['id']]['native'] is not None]
    correct=sum((row.get(field) or {}).get('behavior')==r[row['id']]['native'] for row in applicable)
    eligible=[row for row in applicable if native[row['id']]['correct']]
    conditional=sum((row.get(field) or {}).get('behavior')==r[row['id']]['native'] for row in eligible)
    unsupported=sum((row.get(field) or {}).get('status')=='EXECUTED' and r[row['id']]['native'] is None for row in output)
    total=len(applicable)
    return dict(correct=correct,total=total,accuracy=correct/total if total else 0.,
                same_on_oracle_success=[conditional,len(eligible)],unsupported=unsupported,
                executed=sum((row.get(field) or {}).get('status')=='EXECUTED' for row in output))


def retention(core,path):
    from native085 import module
    old=module('nexus089_088_retention',ROOT/'NEXUS-088/run.py')
    core.learned=core.transform
    direct=old.retention(core,path)
    preserved=old.retained(direct)
    prior=read(ROOT/'NEXUS-088/runs/1797871399427487700/cold-predictions.json')['D']
    raw=[*old.raw(ROOT/'NEXUS-088/public/exam.jsonl',40),*old.raw(ROOT/'NEXUS-088/public/known.jsonl',3)]
    current=[old.inference(core,core.base,row) for row in raw]
    fields=('id','semantic','native','epistemic')
    same=sum(all(p[k]==q[k] for k in fields) for p,q in zip(current,prior,strict=True))
    preserved['transformations']=[same,len(prior)]
    write(path/'retention-replay.json',dict(previous_088=current,retention=direct))
    return preserved


def worker_assess(args):
    core=runtime(args.device)
    from encoder089 import graph_of
    from scoring089 import cases,structural
    emit=emit_to(args.folder/'custodian.jsonl')
    data=read_sealed(args.folder/'predictions.json')
    truth=dataset('exam',private=True)
    raw_rows={r['id']:r['text'] for r in dataset('exam')}
    refs={row['id']:row for row in truth}
    oracle=[]
    for ref in truth:
        result=core.execute_graph(ref['tokens'],graph_of(ref))
        correct=ref['native'] is not None and result.get('behavior')==ref['native']
        record=dict(id=ref['id'],correct=correct,native=result)
        oracle.append(record)
        emit('REFERENCE_GRAPH',dict(text=raw_rows[ref['id']],expected=ref['native'],
                                    graph=graph_of(ref),status='PASS' if correct else result['status'],**record))
    write(args.folder/'reference-native.json',oracle)
    metrics={}
    for arm,rows in data['arms'].items():
        structure=structural(rows,truth)
        corrected=[dict(row,graph=row['corrected_graph']) for row in rows]
        corrected_structure=structural(corrected,truth)
        accuracy=native_metrics(rows,truth,oracle,'native')
        recovery=native_metrics(rows,truth,oracle,'corrected_native')
        extra=native_metrics(rows,truth,oracle,'surrogate_injection') if arm=='D' else None
        native_before={r['id']:r for r in rows}
        running=[0,0]
        type_correct={r['id']:r for r in cases(rows,truth)}
        type_revise={r['id']:r for r in cases(corrected,truth)}
        for id_,actual in native_before.items():
            expected=refs[id_]
            exact=type_correct[id_]['exact']
            running[0]+=exact
            running[1]+=1
            status='PASS' if exact and (expected['native'] is None and actual['native']['status']=='UNRESOLVED'
                                        or actual['native'].get('behavior')==expected['native']) else (
                'UNRESOLVED' if actual['native']['status']=='UNRESOLVED' else 'FAIL')
            emit('ASSESSMENT',dict(arm=arm,id=id_,text=actual['text'],status=status,running_exact=running.copy(),
                                   expected=graph_of(expected),expected_native=expected['native'],
                                   actual=actual['graph'],native=actual['native'],corrected=actual['corrected_graph'],
                                   corrected_exact=type_revise[id_]['exact'],corrected_native=actual['corrected_native']))
        metrics[arm]=dict(structural=structure,corrected_structure=corrected_structure,native=accuracy,
                          corrected_native=recovery,learned_slot_injection=extra,
                          correction_events=sum(r['independent_evidence']['status']=='REVISED' for r in rows),
                          exact_recoveries=sum(not type_correct[k]['exact'] and type_revise[k]['exact'] for k in type_correct),
                          exact_regressions=sum(type_correct[k]['exact'] and not type_revise[k]['exact'] for k in type_correct))
        emit('ARM_SUMMARY',dict(arm=arm,metrics=metrics[arm]))
    retained=retention(core,args.folder)
    if not core.unchanged():
        raise RuntimeError('Historical in-memory weights changed during assessment')
    measured=metrics['D']
    overall=measured['structural']['all']
    gates=dict(atomic_binding=overall['atomic_f1']>=.90,
               directed_binding=overall['directed_f1']>=.80,
               structural_equivalence=overall['equivalence_accuracy']>=.80,
               contrast_discrimination=overall['contrast_accuracy']>=.90,
               unseen_graph=measured['structural']['unseen']['exact']>=.75,
               native_execution=measured['native']['accuracy']>=.75,
               ordered_lexical_improvement=measured['structural']['unseen']['exact']>
                                           metrics['L']['structural']['unseen']['exact'],
               unsupported=measured['native']['unsupported']==measured['corrected_native']['unsupported']==0,
               retention=all(a==b for a,b in retained.values()))
    status='BOUNDED_PASS' if all(gates.values()) else 'PARTIAL' if (
        measured['structural']['all']['exact']>metrics['A']['structural']['all']['exact']) else 'FAIL'
    write(args.folder/'assessment.json',dict(status=status,arms=metrics,gates=gates,retention=retained,
                 oracle_native=[sum(row['correct'] for row in oracle),sum(r['native'] is not None for r in truth)],
                 primary_arm='D'))


def latest():
    pilots=sorted([*(HERE/'runs').glob('pilot-*'),*(PARENT/'runs').glob('pilot-*')],
                  key=lambda p:p.name,reverse=True)
    return next((d for d in pilots
                 if (d/'selection.seal.json').is_file() and (d/'summary.json').is_file()
                 and read(d/'summary.json')['status']=='FIT_COMPLETE'),None)


def package(folder):
    with ZipFile(folder/'results.zip','x',ZIP_DEFLATED,compresslevel=5) as zip0:
        for location,files in ((HERE,('AGENTS.md','REPORT.md','manifest.json','run.py')),
                               (PARENT,('curriculum089.py','encoder089.py','bridge089.py',
                                        'fit089.py','scoring089.py','dataset/manifest.json'))):
            for filename in files:
                zip0.write(location/filename,f'source/{location.name}/{filename}')
        # Checkpoints remain versioned in the run so evaluation can select sealed copies.
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix not in ('.zip','.pt'):
                zip0.write(file,'run/'+file.name)


def launch(args):
    pins()
    if args.mode=='exam':
        args.fit=args.fit or latest()
        if args.fit is None:
            print('No completed NEXUS-089 pilot. Run --mode pilot first.',flush=True)
            return 1
    folder=HERE/'runs'/f'{args.mode}-{time.time_ns()}'
    folder.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    summary=dict(version=VERSION,mode=args.mode,status='BLOCKED',device=args.device,promotion='NONE',
                 command=[sys.executable,*sys.argv])
    try:
        for phase in ('fit',) if args.mode=='pilot' else ('predict','assess'):
            command=[sys.executable,'-u','-B',str(Path(__file__).resolve()),'--worker',phase,
                     '--device',args.device,'--folder',str(folder),'--max-updates',str(args.max_updates)]
            if args.fit is not None:
                command.extend(('--fit',str(args.fit.resolve())))
            subprocess.run(command,check=True,cwd=ROOT)
        summary.update(read_sealed(folder/'selection.json') if args.mode=='pilot' else read(folder/'assessment.json'))
        if args.fit is not None:
            summary['fit']=str(args.fit.resolve())
    except Exception:
        summary['error']=traceback.format_exc()
        print(summary['error'],file=sys.stderr,flush=True)
    summary['elapsed_seconds']=round(time.monotonic()-started,3)
    write(folder/'summary.json',summary)
    package(folder)
    print(summary['status'],folder,flush=True)
    return 0 if summary['status'] in ('FIT_COMPLETE','BOUNDED_PASS') else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('pilot','exam'),default='pilot')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--max-updates',type=int,choices=(128,256),default=128)
    parser.add_argument('--fit',type=Path,help='Pilot directory. The latest completed pilot is used by default.')
    parser.add_argument('--worker',choices=('fit','predict','assess'),help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
        return {'fit':worker_fit,'predict':worker_predict,'assess':worker_assess}[args.worker](args)
    return launch(args)


if __name__=='__main__':
    raise SystemExit(main())
