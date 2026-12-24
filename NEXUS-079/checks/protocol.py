"""Smoke-check the evaluator protocol without loading learner weights."""
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]
env=subprocess.Popen([sys.executable,'-B',str(HERE/'evaluator.py')],
    stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
def ask(op,**data):
    env.stdin.write(json.dumps(dict(op=op,**data))+'\n')
    env.stdin.flush()
    return json.loads(env.stdout.readline())

try:
    public=ask('public')['reply']
    first=next(row for row in public['requests'] if public['stages'][row['id']]=='C5')
    explicit=next(row for row in public['requests'] if public['stages'][row['id']]=='C1')
    ident=first['id']
    checks={
        'raw_requests_have_no_keys_spans_or_targets':all(not set(row)&{'expression','expected','answer','span'}
                                                       for row in public['requests']),
        'early_grade_refused':'error' in ask('grade'),
        'raw_key_request_refused':'error' in ask('keyed',id=ident),
        'explicit_baseline_key_available':bool(ask('keyed',id=explicit['id'])['reply']),
        'out_of_budget_card_refused':'error' in ask('observe',id=ident,arm='audit',card=4),
    }
    receipt=ask('observe',id=ident,arm='audit',card=0)['reply']
    checks['only_public_result_and_provenance']=len(receipt)==2 and len(receipt[0])==1
    checks['duplicate_purchase_refused']='error' in ask('observe',id=ident,arm='audit',card=0)
    ask('seal')
    checks['late_investigation_refused']='error' in ask('observe',id=ident,arm='audit',card=1)
    grade=ask('grade')['reply']
    pairs=[row for row in public['requests'] if public['stages'][row['id']]=='C5']
    checks['matched_context_opposite_hidden_actions']=all(a['utterance']==b['utterance'] and a['cards']==b['cards']
        and grade[a['id']]['port']!=grade[b['id']]['port'] for a,b in zip(pairs[::2],pairs[1::2]))
finally:
    env.stdin.close()
    env.wait(timeout=10)
    env.stdout.close()
print(json.dumps(checks,indent=2))
raise SystemExit(int(not all(checks.values())))

