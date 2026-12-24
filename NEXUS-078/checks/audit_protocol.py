"""Read-only acceptance checks for the evaluator's public boundary."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]


def main():
    process = subprocess.Popen([sys.executable,'-B',str(HERE/'evaluator.py')],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8')
    def send(op,**values):
        process.stdin.write(json.dumps(dict(op=op,**values))+'\n')
        process.stdin.flush()
        return json.loads(process.stdout.readline())
    try:
        cases = send('inventory')['reply']
        ident = cases[0]['id']
        checks = {
            'only_public_fields': all(set(row)=={'id','scope','expression','utterance','cards'} for row in cases),
            'card_field_isolation': all(set(card)=={'scene','start'} for row in cases for card in row['cards']),
            'unique_episode_and_scope': len({row['id'] for row in cases})==len({row['scope'] for row in cases})==len(cases),
            'matched_public_utterance_and_cards': all(
                cases[i]['utterance']==cases[i+1]['utterance'] and cases[i]['cards']==cases[i+1]['cards']
                for i in range(0,12,2)),
            'early_grading_rejected': 'error' in send('grade',id=ident),
            'fifth_card_rejected': 'error' in send('observation',id=ident,arm='protocol-audit',card=4),
        }
        receipt = send('observation',id=ident,arm='protocol-audit',card=0)['reply']
        checks['raw_observation_only'] = len(receipt)==2 and len(receipt[0])==1
        checks['duplicate_purchase_rejected'] = 'error' in send('observation',id=ident,arm='protocol-audit',card=0)
        send('seal')
        checks['late_investigation_rejected'] = 'error' in send('observation',id=ident,arm='protocol-audit',card=1)
        grades = [send('grade',id=row['id'])['reply'] for row in cases]
        checks['opposite_meanings_after_seal'] = all(grades[i]['expected']!=grades[i+1]['expected']
                                                     for i in range(0,12,2))
    finally:
        process.stdin.close()
        process.wait(timeout=10)
        process.stdout.close()
    print(json.dumps(checks,indent=2))
    return int(not all(checks.values()))


if __name__=='__main__':
    raise SystemExit(main())

