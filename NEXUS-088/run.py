"""NEXUS-088 education, sealed four-arm assessment and interactive execution."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED,ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
R1=ROOT/'NEXUS-086R1/runs/1797858871160117600'
R87=ROOT/'NEXUS-087/runs/1797862363324652500'
R85=ROOT/'NEXUS-085/runs/1797857588395944200'
BASE='1511c45a0714a497bfc3854812216c5ddbe3ffed4c333f643dce7a0a874e7c82'
sys.path[1:1]=[str(ROOT/p) for p in ('NEXUS-087','NEXUS-086R2','NEXUS-086R1','NEXUS-085','')]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(path,expected):
    if digest(path)!=expected:
        raise ValueError(f'Seal mismatch at {path}')
    return path


def pins(part):
    for path,sha in read(HERE/'manifest.json')[part].items():
        verify(ROOT/path,sha)


def write(path,data):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2,ensure_ascii=True,allow_nan=False)
        stream.write('\n')


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def raw(path,count):
    data=rows(path)
    if len(data)!=count or len({r['id'] for r in data})!=count or any(set(r)!={'id','text'} for r in data):
        raise ValueError(f'Raw partition mismatch: {path}')
    return data


def live(path):
    started=time.monotonic()

    def emit(stage,result):
        row=dict(stage=stage,elapsed=round(time.monotonic()-started,3),**result)
        line=json.dumps(row,ensure_ascii=True,allow_nan=False,separators=(',',':'))
        with path.open('a',encoding='utf-8',newline='\n') as stream:
            stream.write(line+'\n')
        print(line,flush=True)

    return emit


def engine(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
    from runtime088 import Runtime
    verify(R1/'operations.jsonl',BASE)
    runtime=Runtime(device)
    if read(R87/'summary.json')['status']!='BOUNDED_PASS':
        raise ValueError('Validated NEXUS-087 receipt unavailable.')
    return runtime


def store(runtime,path=None):
    from grammar085 import Store
    native=runtime.native.parent.memory
    state=None if path is None else native.Journal.restore(path)
    return Store(runtime.engine,native,state)


def inference(runtime,base,row):
    interpreted,_=runtime.interpret(row['text'],base,statement=True)
    native=interpreted.get('native')
    ops=interpreted.get('operations')
    semantic=dict(kind='inventory',operations=ops) if ops else None
    epistemic=next((x.get('kind') for x in interpreted.get('issues',[]) if isinstance(x,dict)),None)
    if not ops:
        route=runtime.relational(row['text'],base)
        if route:
            selected=route['candidates'][route['selected']]
            tokens=route['tokens']
            naming=lambda i:tokens[i].casefold()
            semantic=dict(kind='route',operations=dict(
                edges=[[naming(s),naming(d)] for s,d in selected['edges']],
                query=[naming(selected['query'][0]),naming(selected['query'][1]),selected['query'][2]],
                complete=selected['complete']))
            native=route['native']
            interpreted['relation']=route
    if native and native['status']=='EXECUTED':
        output=dict(status='EXECUTED',answer=native['answer'])
    elif native and native['status'] in ('ANSWER','UNREACHABLE'):
        output=dict(status=native['status'],distance=native['distance'])
    else:
        output=None
    return dict(id=row['id'],text=row['text'],semantic=semantic,native=output,
                epistemic=epistemic,interpreted=interpreted)


def suite(runtime,base,arm,emit):
    data=[*raw(HERE/'public/exam.jsonl',40),*raw(HERE/'public/known.jsonl',3)]
    pred=[]
    for row in data:
        result=inference(runtime,base,row)
        pred.append(result)
        emit('PREDICTION',dict(arm=arm,status='EXECUTED' if result['native'] else 'UNRESOLVED',**result))
    return pred


def retention(runtime,path):
    from dialogue087 import Conversation
    from native085 import module
    base=store(runtime,R1/'operations.jsonl')
    inventory=[]
    for row in raw(ROOT/'NEXUS-086R1/public/questions.jsonl',48):
        result,_=runtime.interpret(row['text'],base)
        inventory.append(dict(id=row['id'],**result))
    legacy=module('nexus088_relational_retention',ROOT/'NEXUS-085/run.py')
    relation=raw(ROOT/'NEXUS-085/public/questions.jsonl',32)
    route=legacy.predict(relation,runtime.native.observe(relation),runtime.native,base)
    scenarios={}
    for scenario in read(ROOT/'NEXUS-087/validation/scenarios.json'):
        folder=path/'retention_sessions'/scenario['id']
        dialogue=Conversation(runtime,store(runtime,R1/'operations.jsonl'),folder)
        events=[]
        for i,text in enumerate(scenario['turns'],1):
            events.append(dialogue.speak(text))
            if i in scenario.get('reload_after',[]):
                dialogue=Conversation(runtime,store(runtime,R1/'operations.jsonl'),folder)
        scenarios[scenario['id']]=events
    return dict(inventory=inventory,relation=route,scenarios=scenarios,math=runtime.rt.math_probes())


def learned_path(path):
    return verify(path/'transformations.jsonl',read(path/'transformations.seal.json')['sha256'])


def worker(args):
    pins('inputs')
    runtime=engine(args.device)
    from grammar085 import Induction
    base=store(runtime,R1/'operations.jsonl')
    path=args.folder
    emit=live(path/f'{args.worker}.jsonl')
    if args.worker=='warm':
        data=rows(HERE/'education/demonstrations.jsonl')
        if len(data)!=52 or len({x['id'] for x in data})!=52:
            raise ValueError('Educational partition mismatch.')
        learned=store(runtime)
        runtime.teach(data,base,Induction(learned),emit)
        learned.journal.save(path/'transformations.jsonl')
        write(path/'transformations.seal.json',dict(sha256=digest(path/'transformations.jsonl')))
        runtime.learned=None
        a=suite(runtime,base,'A',emit)
        runtime.learned=learned
        b=suite(runtime,base,'B',emit)
        runtime.learned=store(runtime)
        c=suite(runtime,base,'C',emit)
        data=dict(A=a,B=b,C=c)
    else:
        runtime.learned=store(runtime,learned_path(path))
        data=dict(D=suite(runtime,base,'D',emit),retention=retention(runtime,path))
    if not runtime.unchanged():
        raise RuntimeError('Frozen weights changed')
    name=path/f'{args.worker}-predictions.json'
    write(name,data)
    write(name.with_suffix('.seal.json'),dict(sha256=digest(name)))


def typed_bindings(item):
    if item is None:
        return None
    operations=item['operations']
    if item['kind']=='route':
        return dict(edges=operations['edges'],query=operations['query'][:2])
    return [{k:v for k,v in x.items() if k!='op'} for x in operations]


def assess(predicted,expected,arm,emit):
    by_id={x['id']:x for x in expected}
    if len(by_id)!=len(expected) or len(predicted)!=len(by_id) or set(by_id)!={p['id'] for p in predicted}:
        raise ValueError('Prediction partition mismatch')
    metrics={}
    for row in predicted:
        ref=by_id[row['id']]
        exact=row['semantic']==ref['semantic'] and ref['semantic'] is not None
        binding=typed_bindings(row['semantic'])==typed_bindings(ref['semantic']) and ref['semantic'] is not None
        native=row['native'] is not None
        final=native and row['native']==ref['native']
        safe=not native and ref['native'] is None
        epistemic=ref.get('epistemic') is not None and row['epistemic']==ref['epistemic']
        results=dict(total=1,exact=int(exact),binding=int(binding),executed=int(native),final_correct=int(final),
                     joint=int(exact and final),appropriate_uncertainty=int(safe and epistemic and exact),
                     unsupported=int(native and ref['native'] is None))
        cohorts=(ref['cohort'],) if ref['cohort']=='known-regression' else ('exam',ref['cohort'])
        for cohort in cohorts:
            counters=metrics.setdefault(cohort,dict.fromkeys(results,0))
            for key,amount in results.items():
                counters[key]+=amount
        emit('ASSESSMENT',dict(arm=arm,id=row['id'],text=row['text'],expected=ref,
                              actual=dict(semantic=row['semantic'],native=row['native'],epistemic=row['epistemic']),
                              status='PASS' if exact and (final or safe and epistemic) else
                                     'UNRESOLVED' if not native else 'FAIL',
                              running_accuracy=metrics[ref['cohort']]))
    return metrics


def number(result):
    return result.get('native',{}).get('answer')


def retained(current):
    inventory=read(R1/'restart.json')
    relation=read(R85/'restart-memory.json')
    dialog=read(R87/'predictions.json')['scenarios']
    i=sum(all(p.get(k)==r.get(k) for k in ('id','status','plan')) and number(p)==number(r)
          for p,r in zip(current['inventory'],inventory,strict=True))
    j=sum(all(p[k]==r[k] for k in ('id','tokens','candidates','selected','native'))
          for p,r in zip(current['relation'],relation,strict=True))
    def signature(r):
        resumed=r.get('resumption',r.get('interpretation',{}))
        return (r['turn'],r['type'],r['world_unchanged'],r['verified_world'],number(resumed),
                r.get('objective_turn'),r.get('learning',{}).get('status'),
                [number(o) for o in (r['pending'] or {}).get('options',[])])
    k=sum(signature(p)==signature(r) for name,sequence in dialog.items()
          for p,r in zip(current['scenarios'][name],sequence,strict=True))
    return dict(inventory=[i,48],relation=[j,32],conversation=[k,28],
                math=[sum(r['correct'] for r in current['math']),len(current['math'])])


def validate(device):
    pins('sources')
    path=HERE/'runs'/str(time.time_ns())
    path.mkdir(parents=True,exist_ok=False)
    emit=live(path/'custodian.log')
    start=time.monotonic()
    summary=dict(version='NEXUS-088',status='BLOCKED',promotion='NONE',device=device,neural_updates=0)
    try:
        for phase in ('warm','cold'):
            remaining=255-(time.monotonic()-start)
            if remaining<=0:
                raise TimeoutError('Pilot exceeded its worker budget.')
            subprocess.run([sys.executable,'-u','-B',str(Path(__file__).resolve()),'--device',device,
                            '--worker',phase,'--folder',str(path)],check=True,cwd=ROOT,timeout=remaining)
        pins('custodian')
        arms={}
        for phase in ('warm','cold'):
            artifact=path/f'{phase}-predictions.json'
            arms.update(read(verify(artifact,read(artifact.with_suffix('.seal.json'))['sha256'])))
        truth=[*rows(HERE/'custodian/exam.jsonl'),*rows(HERE/'custodian/known.jsonl')]
        metrics={arm:assess(arms[arm],truth,arm,emit) for arm in 'ABCD'}
        d=metrics['D']
        hold=retained(arms['retention'])
        signature=lambda r:(r['id'],r['semantic'],r['native'],r['epistemic'])
        persistence=all(signature(a)==signature(b) for a,b in zip(arms['B'],arms['D'],strict=True))
        improvement=d['exam']['joint']>max(metrics[a]['exam']['joint'] for a in ('A','C'))
        gates=dict(joint=d['exam']['joint']>=26,unseen=d['unseen-combination']['joint']>=6,
                   composition=d['composition']['joint']>=6,contrast=d['contrast']['joint']>=7,
                   unsupported=d['underdetermined']['unsupported']==0,improvement=improvement,
                   persistence=persistence,retention=hold['math']==[5,5] and all(a==b for a,b in hold.values()))
        summary.update(arms=metrics,retention=hold,gates=gates,
                       status='BOUNDED_PASS' if all(gates.values()) else 'PARTIAL' if improvement else 'FAIL')
    except Exception:
        summary['error']=traceback.format_exc()
        emit('ERROR',dict(error=summary['error']))
    summary['elapsed_seconds']=round(time.monotonic()-start,3)
    write(path/'summary.json',summary)
    with ZipFile(path/'results.zip','x',ZIP_DEFLATED) as archive:
        for file in sorted(path.iterdir()):
            if file.is_file() and file.name!='results.zip':
                archive.write(file,'run/'+file.name)
        for name in ('run.py','runtime088.py','transforms088.py','AGENTS.md','REPORT.md',
                     'manifest.json','education/demonstrations.jsonl','public/exam.jsonl','public/known.jsonl'):
            archive.write(HERE/name,'source/NEXUS-088/'+name)
    emit('DONE',dict(status=summary['status'],path=str(path)))
    return 0 if summary['status']=='BOUNDED_PASS' else 1


def interactive(args):
    pins('sources')
    from dialogue087 import Conversation
    runtime=engine(args.device)
    runs=sorted((HERE/'runs').glob('*'),reverse=True)
    run=next((d for d in runs if (d/'transformations.seal.json').is_file() and (d/'summary.json').is_file()),None)
    if run is None:
        print('TRIL > No acquired NEXUS-088 transformations are available. Run the pilot first.',flush=True)
        return 1
    runtime.learned=store(runtime,learned_path(run))
    if args.session is not None and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',args.session):
        raise ValueError('Invalid session name.')
    path=HERE/'sessions'/run.name/(args.session or str(time.time_ns()))
    if args.session and not path.is_dir():
        raise FileNotFoundError(f'No session {args.session} in the selected run.')
    dialog=Conversation(runtime,store(runtime,R1/'operations.jsonl'),path)
    print(f"TRIL > Ready. Pilot {read(run/'summary.json')['status']}. Session {path.name}.",flush=True)
    while True:
        try:
            line=input('You > ').strip()
        except (KeyboardInterrupt,EOFError):
            break
        if line.casefold() in ('quit','exit'):
            break
        if not line:
            continue
        if len(line)>1200:
            print('TRIL > Please split this into shorter statements.',flush=True)
            continue
        event=dialog.speak(line)
        if args.verbose:
            print(json.dumps(event,ensure_ascii=True,allow_nan=False),flush=True)
        print('TRIL > '+event['response'],flush=True)
    return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('pilot','interactive'),default='pilot')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--session')
    parser.add_argument('--worker',choices=('warm','cold'),help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    return validate(args.device) if args.mode=='pilot' else interactive(args)


if __name__=='__main__':
    raise SystemExit(main())
