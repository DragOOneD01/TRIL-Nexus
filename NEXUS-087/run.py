"""NEXUS-087 owner validation and persistent English conversation."""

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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R1 = ROOT/'NEXUS-086R1'
PARENT = R1/'runs/1797858871160117600'
SEAL = '1511c45a0714a497bfc3854812216c5ddbe3ffed4c333f643dce7a0a874e7c82'
sys.path[1:1] = [str(ROOT/'NEXUS-086R2'),str(R1),str(ROOT/'NEXUS-085'),str(ROOT)]


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(data,stream,indent=2,ensure_ascii=True,allow_nan=False)
        stream.write('\n')


def verified(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f'Seal mismatch at {path}')
    return data


def integrity(partition):
    for path,sha in read(HERE/'manifest.json')[partition].items():
        verified(ROOT/path,sha)


def load_runtime(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    if read(PARENT/'summary.json')['contact']!='READY FOR FIRST CONTACT':
        raise ValueError('Validated 086R1 status is required.')
    data = PARENT/'operations.jsonl'
    verified(data,SEAL)
    from reason087 import Reasoner
    return Reasoner(device),data


def open_store(runtime, path):
    from grammar085 import Store
    memory = runtime.native.parent.memory
    return Store(runtime.engine,memory,memory.Journal.restore(path))


def raw(path):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    if len({r['id'] for r in rows})!=len(rows) or any(set(r)!={'id','text'} for r in rows):
        raise ValueError('Exam worker accepts only raw questions and IDs.')
    return rows


def worker(args):
    from dialogue087 import Conversation
    from native085 import module
    integrity('validation_inputs')
    runtime,path = load_runtime(args.device)
    main_store = open_store(runtime,path)
    inventory = []
    for i,row in enumerate(raw(R1/'public/questions.jsonl'),1):
        answer,_ = runtime.interpret(row['text'],main_store)
        inventory.append(dict(id=row['id'],**answer))
        print(f"Inventory {i} {row['id']} {answer['status']}",flush=True)
    legacy = module('nexus087_legacy_validation',ROOT/'NEXUS-085/run.py')
    relation_rows = raw(ROOT/'NEXUS-085/public/questions.jsonl')
    relation = legacy.predict(relation_rows,runtime.native.observe(relation_rows),runtime.native,main_store)
    scenarios = {}
    for scenario in read(HERE/'validation/scenarios.json'):
        scope = args.folder/'sessions'/scenario['id']
        dialogue = Conversation(runtime,open_store(runtime,path),scope)
        scenarios[scenario['id']] = events = []
        for i,text in enumerate(scenario['turns'],1):
            event = dialogue.speak(text)
            events.append(event)
            print(f"{scenario['id']}/{i}: {event['response']}",flush=True)
            if i in scenario.get('reload_after',[]):
                dialogue = Conversation(runtime,open_store(runtime,path),scope)
                print(f"{scenario['id']}/{i}: restored scoped 010 checkpoint",flush=True)
    math = runtime.rt.math_probes()
    if not runtime.unchanged():
        raise RuntimeError('Historical in-memory weights changed')
    destination = args.folder/'predictions.json'
    write(destination,dict(inventory=inventory,relation=relation,scenarios=scenarios,
                           mathematics=math,neural_updates=0,parent_journal=SEAL,weights_unchanged=True))
    write(args.folder/'prediction-seal.json',dict(sha256=sha256(destination.read_bytes()).hexdigest()))


def value(result):
    n = result.get('native',{})
    return n.get('answer') if n.get('status')=='EXECUTED' else None


def assess(predicted):
    integrity('custodian')
    old = read(PARENT/'restart.json')
    same = [r['id'] for r,base in zip(predicted['inventory'],old,strict=True) if (
        r['id']==base['id'] and r['status']==base['status'] and r.get('plan')==base.get('plan') and value(r)==value(base))]
    historical = read(ROOT/'NEXUS-085/runs/1797857588395944200/restart-memory.json')
    fields = ('id','tokens','candidates','selected','native')
    relation = [r['id'] for r,b in zip(predicted['relation'],historical,strict=True) if all(r[x]==b[x] for x in fields)]
    math = [r['correct'] for r in predicted['mathematics']]
    checks = []
    references = read(HERE/'custodian/expected.json')
    expected_turns = {(r['id'],r['turn']) for r in references}
    actual_turns = {(name,r['turn']) for name,rows in predicted['scenarios'].items() for r in rows}
    if expected_turns!=actual_turns or len(expected_turns)!=len(references):
        raise ValueError('Conversational reference identities differ.')
    for case in references:
        record = predicted['scenarios'][case['id']][case['turn']-1]
        observed = record.get('resumption',record.get('interpretation',{}))
        expected = dict(type=record['type']==case['type'],quantity=value(observed)==case.get('answer'))
        if case.get('preserve'):
            expected['world_preserved'] = record['world_unchanged']
        if 'alternatives' in case:
            expected['alternatives'] = [value(o) for o in (record.get('pending') or {}).get('options',[])]==case['alternatives']
        if 'learned' in case:
            expected['learning_status'] = record.get('learning',{}).get('status')==case['learned']
        if 'resumes' in case:
            expected['resumed_turn'] = record.get('objective_turn')==case['resumes']
        checks.append(dict(id=case['id'],turn=case['turn'],checks=expected,passed=all(expected.values())))
    events = [r for seq in predicted['scenarios'].values() for r in seq]
    audit_types = {'verified','verified_relation'}
    safe = all(r['world_unchanged'] for r in events if r['type'] not in audit_types)
    unsupported = sum(r['type']=='verified' and
                      r.get('interpretation',{}).get('native',{}).get('status')!='EXECUTED' for r in events)
    passed = (len(same)==len(old)==48 and len(relation)==len(historical)==32 and
              len(math)==5 and all(math) and safe and unsupported==0 and all(c['passed'] for c in checks))
    return dict(status='BOUNDED_PASS' if passed else 'PARTIAL',inventory=[len(same),len(old)],
                inventory_differences=[r['id'] for r in old if r['id'] not in same],
                relation=[len(relation),len(historical)],math=[sum(math),len(math)],checks=checks,
                unauthorized_mutation=not safe,unsupported_unconditional=unsupported)


def validate(device):
    integrity('sources')
    folder = HERE/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    started = time.monotonic()
    summary = dict(version='NEXUS-087',device=device,status='BLOCKED',neural_updates=0)
    try:
        subprocess.run([sys.executable,'-u','-B',str(Path(__file__).resolve()),'--device',device,
                        '--worker','--folder',str(folder)],cwd=ROOT,timeout=240,check=True)
        predictions = json.loads(verified(folder/'predictions.json',read(folder/'prediction-seal.json')['sha256']))
        summary.update(assess(predictions))
    except Exception:
        summary['error'] = traceback.format_exc()
        print(summary['error'],file=sys.stderr,flush=True)
    summary['elapsed_seconds'] = round(time.monotonic()-started,3)
    write(folder/'summary.json',summary)
    print(summary['status'],folder,flush=True)
    return 0 if summary['status']=='BOUNDED_PASS' else 1


def interactive(args):
    integrity('sources')
    from dialogue087 import Conversation
    runtime,path = load_runtime(args.device)
    if args.session is not None and not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',args.session):
        raise ValueError('Use a simple session name containing letters, digits, hyphens or underscores.')
    label = args.session or str(time.time_ns())
    folder = HERE/'sessions'/label
    if args.session and not folder.is_dir():
        raise FileNotFoundError(f'No NEXUS-087 session named {label}')
    dialogue = Conversation(runtime,open_store(runtime,path),folder)
    print(f'TRIL > Ready. Session {label}.',flush=True)
    while True:
        try:
            text = input('You > ').strip()
        except (EOFError,KeyboardInterrupt):
            break
        if text.casefold() in ('quit','exit'):
            break
        if not text:
            continue
        if len(text)>1200:
            print('TRIL > Please split this into shorter statements.',flush=True)
            continue
        event = dialogue.speak(text)
        if args.verbose:
            print(json.dumps(event,ensure_ascii=True,allow_nan=False),flush=True)
        print('TRIL > '+event['response'],flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('validate','interactive'),default='validate')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--verbose',action='store_true')
    parser.add_argument('--session',help='Resume an existing NEXUS-087 session by its printed ID.')
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    return validate(args.device) if args.mode=='validate' else interactive(args)


if __name__=='__main__':
    raise SystemExit(main())
