"""NEXUS-086R2 focused owner validation and diagnostic English console."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R1 = ROOT / 'NEXUS-086R1'
PARENT = R1 / 'runs/1797858871160117600'
MEMORY_SHA = '1511c45a0714a497bfc3854812216c5ddbe3ffed4c333f643dce7a0a874e7c82'
sys.path[1:1] = [str(R1),str(ROOT/'NEXUS-085'),str(ROOT)]


def read(path):
    return json.loads(path.read_bytes())


def sealed(path, sha):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=sha:
        raise ValueError(f'Seal mismatch at {path}')
    return data


def write(path, value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,ensure_ascii=True,allow_nan=False)
        stream.write('\n')


def verify_sources():
    for path, digest in read(HERE/'manifest.json')['sources'].items():
        sealed(ROOT/path,digest)


def verify_partition(name):
    for path,digest in read(HERE/'manifest.json')[name].items():
        sealed(ROOT/path,digest)


def inputs(path):
    results = [json.loads(line) for line in path.read_bytes().splitlines()]
    if len({r['id'] for r in results})!=len(results) or any(set(r)!={'id','text'} for r in results):
        raise ValueError('Only unique IDs and raw English are accepted.')
    return results


def open_runtime(device):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    from grammar085 import Store
    from runtime086r2 import Runtime
    if read(PARENT/'summary.json')['contact']!='READY FOR FIRST CONTACT':
        raise ValueError('The validated R1 parent receipt is required.')
    if read(PARENT/'operations.seal.json')['sha256']!=MEMORY_SHA:
        raise ValueError('The validated R1 journal receipt has changed.')
    sealed(PARENT/'operations.jsonl',MEMORY_SHA)
    runtime = Runtime(device)
    memory = runtime.native.parent.memory
    return runtime,Store(runtime.engine,memory,memory.Journal.restore(PARENT/'operations.jsonl'))


def numerical(result):
    native = result.get('native',{})
    return native.get('answer') if native.get('status')=='EXECUTED' else None


def worker(args):
    verify_partition('validation_inputs')
    runtime,store = open_runtime(args.device)
    from native085 import module
    legacy = module('nexus086r2_legacy',ROOT/'NEXUS-085/run.py')
    quant_rows = inputs(R1/'public/questions.jsonl')
    preds = []
    for i,row in enumerate(quant_rows,1):
        result,_ = runtime.interpret(row['text'],store)
        preds.append(dict(id=row['id'],**result))
        print(f"Inventory {i}/{len(quant_rows)} {row['id']} {result['status']}",flush=True)
    relation_rows = inputs(ROOT/'NEXUS-085/public/questions.jsonl')
    relation = legacy.predict(relation_rows,runtime.native.observe(relation_rows),runtime.native,store)
    probes = []
    for scenario in read(HERE/'validation/probes.json'):
        state = scenario.get('verified_session_fixture',[])
        for i,text in enumerate(scenario['turns'],1):
            previous = state
            result,state = runtime.interpret(text,store,state,statement=True)
            probes.append(dict(id=scenario['id'],turn=i,state_unchanged=previous==state,**result))
            print(f"Alignment {scenario['id']}/{i} {result['status']}",flush=True)
    math = runtime.rt.math_probes()
    if not runtime.unchanged():
        raise RuntimeError('Frozen weights changed')
    path = args.folder/'predictions.json'
    write(path,dict(inventory=preds,relation=relation,probes=probes,mathematics=math,
                    neural_updates=0,memory_sha256=MEMORY_SHA))
    write(path.with_suffix('.seal.json'),dict(sha256=sha256(path.read_bytes()).hexdigest()))


def assess_probes(rows, refs):
    actual = {(r['id'],r['turn']):r for r in rows}
    if len(actual)!=len(rows) or set(actual)!={(r['id'],r['turn']) for r in refs}:
        raise ValueError('Probe result identity mismatch')
    results = []
    for ref in refs:
        row = actual[ref['id'],ref['turn']]
        kinds = {issue['kind'] for issue in row.get('issues',[])}
        alternatives = [h for clause in row['candidates'] for h in clause['candidates']
                        if not h['fast_path'] and h['semantic'] and not h['unresolved_constraints']]
        checked = dict(status=row['status']==ref['status'],answer=numerical(row)==ref.get('answer'))
        if ref.get('preserve'):
            checked['memory_preserved'] = row['state_unchanged']
        if 'issue' in ref:
            checked['issue'] = ref['issue'] in kinds
        if ref.get('alignment'):
            checked['alignment'] = bool(alternatives)
        if ref.get('movement'):
            checked['movement'] = any(a['moved_components'] for a in alternatives)
        if 'span_width' in ref:
            checked['span_width'] = any(slot['span'] and slot['span'][1]-slot['span'][0]>=ref['span_width']
                                        for h in alternatives for slot in h['arguments'].values())
        if ref.get('probed'):
            checked['native_probe'] = any(h.get('native',{}).get('status')=='EXECUTED'
                                         for h in row.get('exploration',[]))
        results.append(dict(id=ref['id'],turn=ref['turn'],checks=checked,passed=all(checked.values())))
    return results


def validate(device):
    verify_sources()
    folder = HERE/'runs'/str(time.time_ns())
    folder.mkdir(parents=True,exist_ok=False)
    summary = dict(version='NEXUS-086R2',status='BLOCKED',neural_updates=0,device=device)
    start = time.monotonic()
    try:
        subprocess.run([sys.executable,'-u','-B',str(Path(__file__).resolve()),'--device',device,
                        '--worker','--folder',str(folder)],cwd=ROOT,timeout=240,check=True)
        pred_path = folder/'predictions.json'
        predicted = json.loads(sealed(pred_path,read(pred_path.with_suffix('.seal.json'))['sha256']))
        # Candidate execution ends before the custodian reads scored history and focused expectations.
        verify_partition('custodian')
        original = read(PARENT/'restart.json')
        same = [r['id'] for r,old in zip(predicted['inventory'],original,strict=True) if (
            r['id']==old['id'] and r['status']==old['status'] and r.get('plan')==old.get('plan')
            and numerical(r)==numerical(old))]
        saved = read(ROOT/'NEXUS-085/runs/1797857588395944200/restart-memory.json')
        fields = ('id','tokens','candidates','selected','native')
        retained = [r['id'] for r,old in zip(predicted['relation'],saved,strict=True)
                    if all(r[x]==old[x] for x in fields)]
        probes = assess_probes(predicted['probes'],read(HERE/'custodian/probes.json'))
        math = [r['correct'] for r in predicted['mathematics']]
        summary.update(inventory_retention=[len(same),len(original)],relation_retention=[len(retained),len(saved)],
                       mathematical_retention=[sum(math),len(math)],focused=probes,
                       inventory_differences=[old['id'] for old in original if old['id'] not in same],
                       relation_differences=[old['id'] for old in saved if old['id'] not in retained])
        summary['status'] = 'BOUNDED_PASS' if (len(same)==len(original)==48 and len(retained)==len(saved)==32
                                              and all(p['passed'] for p in probes)
                                              and len(math)==5 and all(math)) else 'PARTIAL'
    except Exception:
        summary['error'] = traceback.format_exc()
        print(summary['error'],file=sys.stderr,flush=True)
    summary['elapsed_seconds'] = round(time.monotonic()-start,3)
    write(folder/'summary.json',summary)
    print(summary['status'],folder,flush=True)
    return 0 if summary['status']=='BOUNDED_PASS' else 1


def interactive(device):
    verify_sources()
    runtime,store = open_runtime(device)
    from native085 import module
    r1 = module('nexus086r2_parent_console',R1/'run.py')
    legacy = module('nexus086r2_relational_console',ROOT/'NEXUS-085/run.py')
    memory = []
    sessions = HERE/'sessions'
    sessions.mkdir(exist_ok=True)
    log = sessions/f'{time.time_ns()}.jsonl'
    print('TRIL > Ready. Semantic alignment diagnostics are on.',flush=True)
    while True:
        try:
            text = input('You > ').strip()
        except (EOFError,KeyboardInterrupt):
            break
        if text.casefold() in ('quit','exit'):
            break
        if text=='/reset':
            memory = []
            print('TRIL > Session inventory cleared.',flush=True)
            continue
        if not text:
            continue
        if len(text)>1200:
            print('TRIL > Please split this into shorter statements.',flush=True)
            continue
        result,memory = runtime.interpret(text,store,memory,statement=True)
        if result['status']=='UNRESOLVED':
            rendered = "I'm uncertain. " + result['reason']
            if not any(h['semantic'] and not h['unresolved_constraints']
                       for clause in result['candidates'] for h in clause['candidates']):
                try:
                    row = dict(id='interaction',text=text)
                    route = legacy.predict([row],runtime.native.observe([row]),runtime.native,store)[0]
                    result['relational_evidence'] = route
                    native = route['native']
                    if native and not route['retrieval']['unread']:
                        if native['status']=='ANSWER':
                            rendered = f"The stated route takes {native['distance']} step(s)."
                        elif native['status']=='UNREACHABLE':
                            rendered = 'There is no route within the requested limit on the stated complete map.'
                except ValueError:
                    pass
        elif result.get('answer_consensus'):
            rendered = f"The verified readings agree on {numerical(result)}."
        else:
            rendered = r1.response(result)
        receipt = json.dumps(dict(input=text,result=result,response=rendered),ensure_ascii=True,allow_nan=False)
        with log.open('a',encoding='utf-8') as stream:
            stream.write(receipt+'\n')
        print(receipt,flush=True)
        print('TRIL > '+rendered,flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('validate','interactive'),default='validate')
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--folder',type=Path,help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args)
        return 0
    return interactive(args.device) if args.mode=='interactive' else validate(args.device)


if __name__=='__main__':
    raise SystemExit(main())
