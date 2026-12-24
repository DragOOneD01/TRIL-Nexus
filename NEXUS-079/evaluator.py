"""Sealed evaluator. No private action assignment or expected result enters a request."""
import json
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NEXUS-078'))
from evaluator import execute,generate

ROOT = Path(__file__).resolve().parents[1]
TERMS = ('daxel','vorun','paldem','sivrek','marnet','tevol','jurlek','banmiv')


def main():
    if len(sys.argv)>2:
        raise ValueError('Expected optional sealed human-authored JSONL path')
    rng = random.Random(79117)
    cases,grade,acquisition,hidden = {},{},{},{}
    transcripts = {}
    sealed = False

    def identifier():
        return f'{rng.getrandbits(64):016x}'

    def add(family,text,scope,card,port,*,extra=None,term=None,outcome=None):
        ident = identifier()
        request = dict(id=ident,utterance=text,scope=scope,**card)
        if extra:
            request['cards'] = extra
        cases[ident] = request
        expected = execute(card['scene'],card['start'],port) if port else outcome
        grade[ident] = dict(family=family,expected=expected,port=port,term=term)
        return ident

    # Preserve the 12 original scope identities and extend them with two new
    # matched pairs acquired under the unmodified 078 acquisition lifecycle.
    baseline_rng = random.Random(78891)
    scopes = []
    for i,term in enumerate(TERMS):
        for flip in range(2):
            token = f'{baseline_rng.getrandbits(64):016x}' if i<6 else identifier()
            scope = f'{baseline_rng.getrandbits(64):016x}' if i<6 else identifier()
            action = ('R','S')[(i+flip)%2]
            scopes.append((term,scope,action))
            if i>=6:
                acquisition[token] = dict(id=token,scope=scope,expression=term,
                    utterance=f'Please {term} this object.',cards=generate(79300+i))
                hidden[token] = action

    applications = []
    for i,(term,scope,action) in enumerate(scopes):
        held = generate(79530+i//2)
        original = generate(78340+i//2)[0] if i<12 else held[0]
        keyed = add('C1',term+'.',scope,original,action,term=term)
        alone = add('C2',term+'.',scope,held[0],action)
        context = add('C3',f'Please {term} the object on the table.',scope,held[1],action)
        reform = add('C4',f'At the far end of this quiet room, the next operation to perform is {term.upper()}.',scope,held[2],action)
        context_case = add('C5',f'What happens if you {term} here?',None,held[3],action,
                           extra=generate(79600+i//2))
        hidden[context_case] = action
        masked = add('C5-withheld',f'What happens if you {term} here?',None,held[3],None,
                     extra=generate(79670+i//2,True))
        hidden[masked] = action
        add('invalid-scope',f'Please {term} the object.',identifier(),held[2],None)
        applications.extend([alone,context,reform])
        if i%2==0:
            add('unknown',f'Please {term[:-1]}q the object.',scope,held[3],None)
            other,_,other_action = scopes[(i+2)%len(scopes)]
            endpoint = execute(held[3]['scene'],held[3]['start'],action)
            add('C6',f'First {term} the object, then {other} it.',None,held[3],None,
                outcome=execute(held[3]['scene'],endpoint,other_action))

    if len(sys.argv)==2:
        for line in Path(sys.argv[1]).read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if set(row)!={'utterance','scope','scene','start','expected'}:
                raise ValueError('Independent JSONL schema mismatch')
            add('human-acceptance',row['utterance'],row['scope'],dict(scene=row['scene'],start=row['start']),
                None,outcome=row['expected'])

    def reply(message):
        nonlocal sealed
        op = message['op']
        if op=='seal':
            sealed=True
            return {'sealed':True}
        if (op=='grade')!=sealed:
            raise ValueError('Wrong evaluator phase')
        if op=='public':
            return dict(acquisition=list(acquisition.values()),requests=list(cases.values()),reload=applications,
                        stages={ident:row['family'] for ident,row in grade.items()})
        if op=='keyed':
            ident = message['id']
            if grade[ident]['family']!='C1':
                raise ValueError('Keys are available only in the explicit baseline arm')
            return grade[ident]['term']
        if op=='grade':
            return grade
        if op=='observe':
            ident,arm,card = message['id'],message['arm'],message['card']
            allowed = acquisition[ident] if ident in acquisition else cases[ident]
            if type(card) is not int or not 0<=card<4 or ident not in hidden:
                raise ValueError('Invalid observation purchase')
            used = transcripts.setdefault((ident,arm),set())
            if card in used or len(used)>=4:
                raise ValueError('Observation already used or budget exhausted')
            used.add(card)
            snapshot = allowed['cards'][card]
            return [execute(snapshot['scene'],snapshot['start'],hidden[ident]),f'{ident}/card/{card}']
        raise ValueError('Unsupported protocol message')

    for line in sys.stdin:
        try:
            print(json.dumps(dict(reply=reply(json.loads(line)))),flush=True)
        except (KeyError,ValueError) as exc:
            print(json.dumps(dict(error=str(exc))),flush=True)


if __name__=='__main__':
    main()

