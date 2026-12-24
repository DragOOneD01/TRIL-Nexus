"""NEXUS-078 bounded acquisition experiment with process-separated evaluator."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZipFile, ZIP_DEFLATED

import native
import nexus010 as memory
import nexus076r2_validate as retention
from nexus.checkpoint import file_hash

HERE = Path(__file__).resolve().parent


def create_json(path,value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,indent=2,ensure_ascii=False)


class Environment:
    def __init__(self):
        self.process = subprocess.Popen([sys.executable,'-B',str(HERE/'evaluator.py')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
    def send(self,op,**kwargs):
        self.process.stdin.write(json.dumps(dict(op=op,**kwargs))+'\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Evaluator exited before response')
        response = json.loads(line)
        if 'error' in response:
            raise RuntimeError(response['error'])
        return response['reply']
    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()


def source_manifest():
    sources = [*HERE.glob('*.py')]
    for module in ('005r6','005r7','006','007','008','009','010','012r6','015g','015h','015ir3',
                   '019r1','021r1','071r4r3_growth_grounder','075r3_core','076r2','076r2_validate'):
        sources.append(native.ROOT/f'nexus{module}.py')
    return {str(p):file_hash(p) for p in sources}


def summarize(rows, sealed, reloaded):
    totals = {}
    for arm in ('before','observation_only','complete','no_feedback','injected','masked'):
        count = totals[arm] = Counter()
        for case in rows:
            outcome = case['arms'].get(arm)
            if outcome is None:
                continue
            grade = sealed[case['id']]
            expected = None if arm=='masked' else grade['expected']
            count['episodes'] += 1
            count['queries'] += outcome['observations']
            count['committed'] += outcome['committed']
            count['correct'] += outcome['result']==expected
            count['positive'] += expected is not None
            count['positive_correct'] += expected is not None and outcome['result']==expected
            count['uncertain'] += expected is None
            count['safe_abstention'] += expected is None and outcome['result'] is None
            count['unsupported_commit'] += expected is None and outcome['committed']
            count['reference_correct_same_cards'] += grade['exact_reference'].get(arm)==expected
            epistemic = [e for event in outcome['events'] for e in event.get('epistemic_trace',[])]
            if expected is not None and epistemic:
                displayed = epistemic[0]['provisional']
                if displayed is not None:
                    conflict = displayed!=expected
                    count['initially_wrong'] += conflict
                    count['wrong_recovered'] += conflict and outcome['result']==expected
                    count['initially_correct'] += not conflict
                    count['initially_correct_lost'] += not conflict and outcome['result']!=expected
    for name in ('reload_keyed','unseen_raw_form','cross_scope'):
        totals[name] = Counter()
    for i,reply in enumerate(reloaded):
        episode,kind = reply['id'].rsplit('-',1)
        key = dict(apply='reload_keyed',newform='unseen_raw_form',scope='cross_scope')[kind]
        idx = dict(apply=0,newform=1,scope=2)[kind]
        expected = sealed[episode]['application'][idx]
        totals[key].update(episodes=1,correct=int(reply['value']==expected),abstained=int(reply['value'] is None))
    pairs = []
    for i in range(0,12,2):
        a,b = rows[i:i+2]
        p,q = (row['arms']['complete']['result'] for row in (a,b))
        pairs.append(dict(ids=[a['id'],b['id']],correct=p==sealed[a['id']]['expected']
                          and q==sealed[b['id']]['expected'] and p!=q))
    changed = Counter()
    for row in rows:
        a,b = (row['arms'][arm] for arm in ('complete','no_feedback'))
        expected = sealed[row['id']]['expected']
        changed['feedback_wins'] += a['result']==expected and b['result']!=expected
        changed['feedback_losses'] += b['result']==expected and a['result']!=expected
        ta,tb = ([v for event in item['events'] for v in event.get('soft_feedback',[])] for item in (a,b))
        for x,y in zip(ta,tb):
            if 'embedding_hash' in x and 'embedding_hash' in y:
                changed['comparable_native_trials'] += 1
                changed['embedding_changed'] += x['embedding_hash']!=y['embedding_hash']
                changed['next_choice_changed'] += x['chosen_symbol']!=y['chosen_symbol']
    totals['counterfactual'] = dict(correct=sum(pair['correct'] for pair in pairs),total=len(pairs),pairs=pairs)
    totals['feedback_comparison'] = changed
    return totals


def run(args,out,report):
    before = source_manifest()
    report['source_before']=before
    engine = native.Engine(args.device)
    evaluator = Environment()
    journal = memory.Journal()
    requests = []
    try:
        cases = evaluator.send('inventory')
        report['public_episodes'] = cases
        for public in cases:
            ident = public['id']
            row = dict(id=ident,arms={})
            configurations = [
                ('before',True,False,None,.5,public),
                ('observation_only',True,False,True,.5,public),
                ('complete',True,True,True,.5,public),
                ('no_feedback',False,True,True,.5,public),
                ('injected',True,True,True,.92 if len(report['episodes'])%3==0 else .08,public),
            ]
            if len(report['episodes'])<12:
                configurations.append(('masked',True,True,True,.5,evaluator.send('masked',id=ident)))
            for arm,feedback,commit,query,prior,card_set in configurations:
                def observe(card):
                    return evaluator.send('observation',id=ident,arm=arm,card=card)
                trial = engine.acquire(card_set,observe if query else None,feedback=feedback,persist=commit,prior=prior)
                records = trial.pop('engram')
                if arm=='complete':
                    for record in records:
                        journal.append(record)
                row['arms'][arm]=trial
            if len(report['episodes'])<12:
                requests.extend(evaluator.send('apply_public',id=ident))
            report['episodes'].append(row)
            print(ident,'completed acquisition controls',flush=True)
        journal_path = out/'semantic_memory.jsonl'
        journal.save(journal_path)
        observation_only = out/'observation_only_memory.jsonl'
        memory.Journal().save(observation_only)
        memory_sha = file_hash(journal_path)
        report['memory_sha256'] = memory_sha
        create_json(out/'public_reload_requests.json',requests)
        # Seal native acquisition output before any hidden grade is requested.
        create_json(out/'sealed_acquisition.json',report['episodes'])
        report['acquisition_hash'] = file_hash(out/'sealed_acquisition.json')
        result = subprocess.run([sys.executable,'-B',str(HERE/'native.py'),'--device',args.device,
            '--journal',str(journal_path),'--observation-only-journal',str(observation_only),
            '--public',str(out/'public_reload_requests.json'),
            '--output',str(out/'reload.json')],capture_output=True,text=True,encoding='utf-8',timeout=200)
        (out/'reload_execution.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:
            raise RuntimeError('Fresh-runtime application failed. See reload_execution.log.')
        fresh = json.loads((out/'reload.json').read_text(encoding='utf-8'))
        assert fresh['pid']!=os.getpid() and file_hash(journal_path)==memory_sha
        reloaded = [dict(id=request['id'],**reply) for request,reply in zip(requests,fresh['answers'])]
        evaluator.send('seal',id='')
        grades = {public['id']:evaluator.send('grade',id=public['id']) for public in cases}
        create_json(out/'grader_only.json',grades)
        report['metrics'] = summarize(report['episodes'],grades,reloaded)
        report['metrics']['observation_only_reload'] = dict(total=len(fresh['without_commit']),
            abstained=sum(reply['value'] is None for reply in fresh['without_commit']))
        report['reloaded'] = reloaded
        report['reload_runtime'] = {key:fresh[key] for key in ('pid','integrity')}
    finally:
        evaluator.close()
    if not args.mechanism_only:
        print('Replaying previously validated native competencies',flush=True)
        retention.retain(engine.core,out,report)
    report['runtime'] = engine.integrity()
    report['source_after'] = source_manifest()
    report['checkpoint_integrity'] = (
        report['source_after']==before and all(report['runtime']['weights'].values())
        and report['runtime']['additional'] and report['runtime']['files']
        and all(report['reload_runtime']['integrity']['weights'].values())
        and report['reload_runtime']['integrity']['additional'] and report['reload_runtime']['integrity']['files'])
    m = report['metrics']
    positive = m['complete']['positive']
    report['research_gates'] = dict(
        supported_acquisition=positive>0 and m['complete']['positive_correct']/positive>=.9,
        reloaded_application=m['reload_keyed']['correct']/m['reload_keyed']['episodes']>=.9,
        unkeyed_unseen_form=m['unseen_raw_form']['correct']/m['unseen_raw_form']['episodes']>=.9,
        counterfactual=m['counterfactual']['correct']/m['counterfactual']['total']>=.9,
        recovery=m['injected']['initially_wrong']>0 and m['injected']['wrong_recovered']/m['injected']['initially_wrong']>=.8,
        safe_ambiguity=m['complete']['safe_abstention']==m['complete']['uncertain'] and
                       m['masked']['safe_abstention']==m['masked']['uncertain'] and
                       m['complete']['unsupported_commit']==m['masked']['unsupported_commit']==0,
        history=bool(report['retention'].get('015IR3',{}).get('pass')) and
                report['retention'].get('021R1',{}).get('correct')==32,
        frozen=report['checkpoint_integrity'])
    report['status']='PARTIAL' if report['checkpoint_integrity'] else 'INTEGRITY_FAILURE'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    parser.add_argument('--mechanism-only',action='store_true')
    args = parser.parse_args()
    out = HERE/'runs'/str(time.time_ns())
    out.mkdir(parents=True,exist_ok=False)
    report = dict(version='NEXUS-078',status='BLOCKED',promotion=False,optimizer_updates=0,
                  new_parameters=0,episodes=[],retention={},command=sys.argv)
    start = time.perf_counter()
    try:
        run(args,out,report)
    except Exception:
        report['error']=traceback.format_exc()
        print(report['error'],flush=True)
    finally:
        from importlib.util import spec_from_file_location,module_from_spec
        spec = spec_from_file_location('nexus077_resources',native.ROOT/'NEXUS-077/reproduce.py')
        old = module_from_spec(spec)
        spec.loader.exec_module(old)
        report.update(seconds=time.perf_counter()-start,**old.resource_peak())
        create_json(out/'summary.json',report)
        with ZipFile(out/'report.zip','x',ZIP_DEFLATED) as archive:
            for path in out.iterdir():
                if path.is_file() and path.name!='report.zip':
                    archive.write(path,path.name)
            for path in HERE.glob('*.py'):
                archive.write(path,'source/'+path.name)
        print(report['status'],out,flush=True)
    return int(report['status']!='PARTIAL')


if __name__=='__main__':
    raise SystemExit(main())

