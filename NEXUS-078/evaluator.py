"""Isolated synthetic environment. Only public cards and purchased outcomes cross RPC."""
import json
import random
import sys

PORTS = ('R','S')
SYMBOLS = 'ABCDEFGHIJKLMNOP'
PHRASES = ('daxel','vorun','paldem','sivrek','marnet','tevol')


def execute(scene,start,port):
    transition = {(relation,a):b for relation,a,b in scene}
    return transition[port,transition[port,start]]


def generate(seed,ambiguous=False):
    rng = random.Random(seed)
    nodes = rng.sample(list(SYMBOLS),8)
    for _ in range(500):
        permutations = [rng.sample(nodes,len(nodes)) for _ in PORTS]
        if any(a==b for perm in permutations for a,b in zip(nodes,perm)):
            continue
        scene = [(port,a,b) for port,perm in zip(PORTS,permutations) for a,b in zip(nodes,perm)]
        equal = [a for a in nodes if execute(scene,a,'R')==execute(scene,a,'S')]
        unequal = [a for a in nodes if a not in equal]
        if len(equal)<1 or len(unequal)<2:
            continue
        starts = rng.sample(equal,4) if ambiguous and len(equal)>=4 else None
        if ambiguous and starts is None:
            continue
        if not ambiguous:
            starts = [rng.choice(equal),*rng.sample(unequal,2),rng.choice(nodes)]
            rng.shuffle(starts)
        rng.shuffle(scene)
        return [dict(scene=scene,start=start) for start in starts]
    if ambiguous:
        # Opposite four-cycles have identical squared effects at every start.
        scene = [(port,a,cycle[(i+direction)%4]) for port,direction in [('R',1),('S',-1)]
                 for cycle in (nodes[:4],nodes[4:]) for i,a in enumerate(cycle)]
        rng.shuffle(scene)
        return [dict(scene=scene,start=start) for start in rng.sample(nodes,4)]
    raise RuntimeError('No valid public scene in generation budget')


def main():
    private = {}
    public = {}
    application = {}
    identifiers = random.Random(78891)
    masked = {}
    for pair,phrase in enumerate(PHRASES):
        cards = generate(78040+pair)
        held = generate(78340+pair)
        for flip in range(2):
            ident = f'{identifiers.getrandbits(64):016x}'
            scope = f'{identifiers.getrandbits(64):016x}'
            port = PORTS[(pair+flip)%2]
            private[ident] = port
            public[ident] = dict(id=ident,scope=scope,expression=phrase,utterance=f'Please {phrase} this object.',cards=cards)
            application[ident] = [
                dict(id=ident+'-apply',scope=scope,expression=phrase,utterance=f'{phrase}.',**held[0]),
                dict(id=ident+'-newform',scope=scope,utterance=f'Could you {phrase} the highlighted object now?',**held[1]),
                dict(id=ident+'-scope',scope=scope+'-other',expression=phrase,utterance=f'{phrase}.',**held[2]),
            ]
            equal_cards = [card for card in cards if execute(card['scene'],card['start'],'R')==
                                                    execute(card['scene'],card['start'],'S')]
            masked[ident] = [card if card in equal_cards else dict(card,start=equal_cards[0]['start']) for card in cards]
    for i,phrase in enumerate(PHRASES[:3]):
        ident = f'{identifiers.getrandbits(64):016x}'
        private[ident] = None
        public[ident] = dict(id=ident,scope=f'{identifiers.getrandbits(64):016x}',expression=phrase,
                             utterance=f'Please {phrase} this object.',cards=generate(79017+i,True))
    # No label or ambiguity flag crosses the public interface.
    transcript = {}
    sealed = False

    def respond(message):
        nonlocal sealed
        kind = message['op']
        if kind=='seal':
            sealed = True
            return True
        if (kind=='grade')!=sealed:
            raise ValueError('Wrong evaluator phase for this operation')
        if kind=='inventory':
            return list(public.values())
        if kind=='masked':
            return dict(public[message['id']],cards=masked[message['id']])
        ident = message['id']
        world = public[ident]
        if kind=='apply_public':
            return application[ident]
        if kind=='observation':
            arm = message['arm']
            card_id = message['card']
            if type(card_id) is not int or not 0<=card_id<4:
                raise ValueError('Observation card outside bounds')
            key = (ident,arm)
            prior = transcript.setdefault(key,[])
            if card_id in prior or len(prior)>=4:
                raise ValueError('Observation budget exhausted')
            prior.append(card_id)
            card = (masked[ident] if arm=='masked' else world['cards'])[card_id]
            port = private[ident]
            result = execute(card['scene'],card['start'],port or 'R')
            return [result,f'{world["scope"]}/observation/{card_id}']
        if kind=='grade':
            # Grade only completed episodes. The driver invokes this after all
            # acquisition and reload outputs are sealed.
            port = private[ident]
            reference = {}
            for arm in ('complete','no_feedback','observation_only','injected','masked'):
                cards = masked.get(ident,world['cards']) if arm=='masked' else world['cards']
                seen = transcript.get((ident,arm),[])
                survivors = list(PORTS)
                for i in seen:
                    card = cards[i]
                    observed = execute(card['scene'],card['start'],port or 'R')
                    survivors = [p for p in survivors if execute(card['scene'],card['start'],p)==observed]
                reference[arm] = survivors[0] if len(survivors)==1 else None
            expected_outputs = [execute(r['scene'],r['start'],port) for r in application.get(ident,[])[:2]]
            return dict(expected=port,exact_reference=reference,application=expected_outputs+[None] if port else [])
        raise ValueError('Unsupported evaluator operation')

    for line in sys.stdin:
        try:
            print(json.dumps({'reply':respond(json.loads(line))}),flush=True)
        except (ValueError, KeyError) as exc:
            print(json.dumps({'error':str(exc)}),flush=True)


if __name__=='__main__':
    main()

