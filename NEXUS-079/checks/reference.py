"""Isolated symbolic reference. Only runs after the native traces are sealed."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re


def execute(scene,start,port):
    transition={(relation,a):b for relation,a,b in scene}
    return transition[port,transition[port,start]]


def run(folder):
    public=json.loads((folder/'public.json').read_text(encoding='utf-8'))
    requests={row['id']:row for row in public['requests']}
    grade=json.loads((folder/'grader_only.json').read_text(encoding='utf-8'))
    native=json.loads((folder/'sealed_outputs.json').read_text(encoding='utf-8'))
    by_term=defaultdict(list)
    for line in (folder/'semantic_memory.jsonl').read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        links=dict(row['graph'])
        if dict(row['typed'])['status']=='verified':
            by_term[links['expression']].append((links['scope'],dict(row['typed'])['port']))
    totals=defaultdict(Counter)
    details=[]
    for row in native:
        req=requests[row['id']]
        case=grade[row['id']]
        if case['family']=='C1':
            continue
        terms=[token for token in re.findall(r'[A-Za-z]+',req['utterance'].casefold()) if token in by_term]
        chosen=None
        if len(terms)==1:
            ports={port for scope,port in by_term[terms[0]] if req['scope'] is None or req['scope']==scope}
            for event in row['arms']['D_verified']['trace']:
                observed=event.get('investigation',{}).get('observations',{})
                # Same publicly purchased observations. Duplicated world bits
                # are irrelevant to this independent symbolic consistency check.
                for card_id,encoded in observed.items():
                    card=req['cards'][int(card_id)]
                    observed_letter='ABCDEFGHIJKLMNOP'[encoded]
                    ports={action for action in ports if execute(card['scene'],card['start'],action)==observed_letter}
            if len(ports)==1:
                chosen=next(iter(ports))
        result=None if chosen is None else execute(req['scene'],req['start'],chosen)
        totals[case['family']].update(total=1,correct=int(result==case['expected']),abstained=int(result is None))
        details.append(dict(id=row['id'],family=case['family'],value=result,expected=case['expected']))
    result=dict(scope='Single lexical cue and scoped exact matching, same purchased observations. Multi-cue abstains.',
                counts=totals,details=details,excluded=['C1 explicit baseline'])
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    run(cli.parse_args().folder)

