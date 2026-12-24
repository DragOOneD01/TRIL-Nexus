"""Education-only provenance extractor for the validated historical runs."""

import json
import re
from pathlib import Path
from collections import defaultdict


ROOT=Path(__file__).resolve().parents[1]
R85=ROOT/'NEXUS-085/runs/1797857588395944200'
R86=ROOT/'NEXUS-086R1/runs/1797858871160117600'
R88=ROOT/'NEXUS-088/runs/1797871399427487700'
TOK=re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|-?\d+(?:\.\d+)?%?|[.,?!:;()\-/]")
ROLES=('owner','recipient','source','destination','attribute','quantity','item')


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def evidence():
    """Only educational receipts from 085, 086R1 and 088. No historical exam labels."""
    data=[]
    receipts={x['id']:x for x in json.loads((R85/'acquisition.json').read_bytes())['receipts']
              if x.get('accepted') is True}
    for r in rows(ROOT/'NEXUS-085/education/demonstrations.jsonl'):
        if r['id'] not in receipts or r['kind']!='relation' or r['stage']=='initial_error':
            continue
        words=TOK.findall(r['text'])
        pair={words[i].casefold():i for i in r['mentions']}
        if all(x in pair for x in r['arguments']):
            data.append(dict(text=r['text'],tokens=words,op='edge',source='085/'+r['id'],
                             bindings={role:pair[v] for role,v in zip(('source','destination'),r['arguments'],strict=True)}))
    sources=(ROOT/'NEXUS-086/runs/1797858655106228100/trace-session-one.jsonl',
             R86/'trace-session-one.jsonl',R86/'trace-session-two.jsonl')
    witnesses={}
    for file in sources:
        for r in rows(file):
            if r.get('stage')=='WITNESS' and r.get('selected'):
                witnesses[r['id'].removesuffix('-R1')]=r['selected']
    journal={}
    for row in rows(R86/'operations.jsonl'):
        journal[row['id']]=json.loads(dict(row['typed'])['operation'])
    retired={w for record in journal.values() for w in record.get('withdrawn',[])}
    for r in rows(ROOT/'NEXUS-086R1/education/demonstrations.jsonl'):
        if r['id'] in retired or r['id'] not in witnesses:
            continue
        witness=witnesses[r['id']]
        b={role:pos for role,pos in witness['binding'].items() if role in ROLES and pos is not None}
        data.append(dict(text=r['text'],tokens=TOK.findall(r['text']),op=witness['operation'],
                         source='086/'+r['id'],bindings=b))
    verified={r['id']:r for r in rows(R88/'warm.jsonl') if r.get('stage')=='EDUCATION' and r.get('status')=='PASS'}
    for r in rows(ROOT/'NEXUS-088/education/demonstrations.jsonl'):
        if r['id'] not in verified:
            continue
        roles={k:v for k,v in r['grounded'].items() if k in ROLES}
        positions=sorted(int(k) for k in r['slots'])
        if len(positions)!=len(r['values']):
            raise ValueError(f'Unaligned historical grounding {r["id"]}')
        by_value=defaultdict(list)
        for i,v in zip(positions,r['values'],strict=True):
            by_value[v].append(i)
        if any(len(by_value[v])!=1 for v in roles.values()):
            continue
        data.append(dict(text=r['text'],tokens=TOK.findall(r['text']),op=r['grounded']['op'],
                         source='088/'+r['id'],bindings={role:by_value[v][0] for role,v in roles.items()}))
    if not data or any(not r['bindings'] or max(r['bindings'].values())>=len(r['tokens']) for r in data):
        raise ValueError('Historical education sources unavailable or malformed')
    return data


def lexicon(data):
    index=defaultdict(set)
    for row in data:
        for name,position in row['bindings'].items():
            index[row['tokens'][position].casefold()].add(name)
    return dict(index)
