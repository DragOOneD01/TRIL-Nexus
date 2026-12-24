"""Sealed evaluator and physical environment. No private truth in learner requests."""
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'NEXUS-078'))
from evaluator import generate

MEMORY = ROOT/'NEXUS-079/runs/1797699152637207600/semantic_memory.jsonl'
DOMAINS = ('p','b','c')
TERMS = ('sovrek','minzaf','qelvud','varkim','brenox','tolfen')


def world(card,ports,domain,variant):
    transitions = {(port,a):b for port,a,b in card['scene']}
    objects = card['objects']
    positions = dict(objects)
    if domain=='p':
        sequence = [(ports[i],objects[0][0]) for i in ((1,0) if variant else (0,1))]
    elif domain=='b':
        sequence = [(ports[i],objects[i^variant][0]) for i in (0,1)]
    else:
        sequence = [(port,objects[0][0]) for port in ports]
    for i,(port,obj) in enumerate(sequence):
        if domain=='c' and not variant and i==1 and positions[obj]!=card['success']:
            break
        state = positions[obj]
        positions[obj] = transitions[port,transitions[port,state]]
    return positions


def build_cards(seed,ports,domain):
    rng = random.Random(seed+40)
    good,empty = [],[]
    for k in range(80):
        sample = generate(seed+k)
        scene = sample[0]['scene']
        nodes = sorted({a for _,a,_ in scene})
        initials = rng.sample(nodes,2)
        card = dict(scene=scene,objects=[['object-'+str(k*2),initials[0]],['object-'+str(k*2+1),initials[1]]],
                    focus='object-'+str(k*2),success=rng.choice(nodes))
        endpoints = [world(card,ports,domain,i)[card['focus']] for i in (0,1)]
        (good if endpoints[0]!=endpoints[1] else empty).append(card)
        if len(good)>=3 and empty:
            return [*good[:3],empty[0]], [empty[0]]*4
    raise RuntimeError(f'No discriminating world for public family {domain}')


def examiner(mode,independent_path):
    known = {}
    for line in MEMORY.read_text(encoding='utf-8').splitlines():
        record = json.loads(line)
        links = dict(record['graph'])
        facts = dict(record['typed'])
        if facts.get('status')=='verified':
            term,scope = links['expression'],links['scope']
            known.setdefault(term,{})[facts['port']] = scope
    names = sorted(term for term,ports in known.items() if set(ports)=={'R','S'})
    if len(names)<4:
        raise ValueError('Historical action memory incomplete')
    lessons,requests,answers,private,masked = {},{},{},{},{}
    rng = random.Random(805801)
    def identity():
        return f'{rng.getrandbits(64):016x}'
    amount = 3 if mode=='pilot' else 6
    for i,term in enumerate(TERMS[:amount]):
        domain = DOMAINS[i%3]
        a,b = names[i%len(names)],names[(i+1)%len(names)]
        ports=('R','S')
        carriers = [f'Please {a} {term} {b}.',f'Quietly {a} {term} {b} now',
                    f'Workers may {a} {term} {b}!']
        cards,ambiguous=build_cards(81000+i*200,ports,domain)
        for variant in (0,1):
            ident,scope=identity(),identity()
            lessons[ident] = dict(id=ident,scope=scope,domain=domain,carriers=carriers,
                                 scopes=[known[a]['R'],known[b]['S']],cards=cards)
            private[ident] = dict(variant=variant,ports=ports)
            masked[ident] = dict(lessons[ident],cards=ambiguous)
            held, _ = build_cards(83000+i*200,ports,domain)
            novel_a,novel_b=names[(i+2)%len(names)],names[(i+3)%len(names)]
            cases = [
                ('new_entities',f'At this station {a} {term} {b}.',a,b,ports,held[0]),
                ('new_actions',f'For the next job you may {novel_a} {term} {novel_b}.',novel_a,novel_b,ports,held[1]),
                ('reversed_surface',f'The instruction reads: {b} {term} {a}.',b,a,('S','R'),held[2]),
                ('unseen_carrier',f'The requested procedure is {a} {term.upper()} {b}, please.',a,b,ports,held[3]),
                ('unknown_paraphrase',f'{a} {term}less {b}.',a,b,ports,held[0]),
                ('repeated',f'{a} {term} {a}.',a,a,('R','R'),held[1]),
            ]
            if domain=='b':
                cases.append(('multiple_entities',f'Over here {a} {term} {b}.',a,b,ports,held[2]))
            if domain=='c':
                cases.append(('conditional',f'Now {a} {term} {b}.',a,b,ports,held[2]))
            for family,text,x,y,action,card in cases:
                req=identity()
                requests[req]=dict(id=req,scope=scope,utterance=text,
                                   scopes=list(dict.fromkeys([known[x][action[0]],known[y][action[1]]])),card=card)
                answers[req]=dict(family=family,domain=domain,choice=variant,
                                  states=world(card,action,domain,variant),lesson=ident)
            req=identity()
            requests[req]=dict(id=req,scope=scope,utterance=f'{a} {term} {b} {term} {a}.',
                              scopes=lessons[ident]['scopes'],card=held[2])
            first=world(held[2],ports,domain,variant)
            updated=dict(held[2],objects=[(key,first[key]) for key,_ in held[2]['objects']])
            answers[req]=dict(family='three_operations',domain=domain,choice=variant,
                              states=world(updated,('S','R'),domain,variant),lesson=ident)
    questions, human_gold = [],{}
    if independent_path:
        for line in independent_path.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            row=json.loads(line)
            if set(row)!={'question','expected_integer'} or type(row['expected_integer']) is not int:
                raise ValueError('Independent JSONL must contain question and expected_integer')
            ident=identity()
            questions.append(dict(id=ident,question=row['question']))
            human_gold[ident]=row['expected_integer']
    sealed = False
    usage={}
    def respond(message):
        nonlocal sealed
        op=message['op']
        if op=='seal':
            sealed=True
            return True
        if sealed!=(op=='grade'):
            raise ValueError('Acquisition and grading phases do not overlap')
        if op=='public':
            return dict(lessons=list(lessons.values()),requests=list(requests.values()),questions=questions,
                        withheld=list(masked.values()))
        if op=='observe':
            ident,arm,idx=message['id'],message['arm'],message['card']
            used=usage.setdefault((ident,arm),set())
            if type(idx) is not int or not 0<=idx<4 or idx in used:
                raise ValueError('Observation not in budget')
            used.add(idx)
            lesson=(masked if arm=='withheld' else lessons)[ident]
            card=lesson['cards'][idx]
            truth=private[ident]
            return [world(card,truth['ports'],lesson['domain'],truth['variant'])[card['focus']],
                    f'{ident}/{arm}/receipt/{idx}']
        if op=='grade':
            return dict(lessons={key:value['variant'] for key,value in private.items()},
                        requests=answers,human=human_gold)
        raise ValueError('Unknown protocol operation')
    for line in sys.stdin:
        try:
            print(json.dumps(dict(reply=respond(json.loads(line)))),flush=True)
        except (ValueError,KeyError) as exc:
            print(json.dumps(dict(error=str(exc))),flush=True)


if __name__=='__main__':
    examiner(sys.argv[1],Path(sys.argv[2]) if len(sys.argv)>2 else None)

