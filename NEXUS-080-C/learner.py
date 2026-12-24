"""Frozen relational acquisition. No evaluator import or linguistic rule table."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'NEXUS-079'), str(ROOT/'NEXUS-078'), str(ROOT)]

import address
from address import parent, memory, ir3
import nexus012r6 as epistemic
import nexus021r1 as hrl
import nexus076r2 as reconsider

ACTION_MEMORY = ROOT/'NEXUS-079/runs/1797699152637207600/semantic_memory.jsonl'
CONTRACTS = {
    'p': ('forward-order', 'reverse-order'),
    'b': ('direct-roles', 'crossed-roles'),
    'c': ('on-success', 'always'),
}
CATALOG = (
    ('address', ('raw',), 'actions'),
    ('seek_cue', ('actions',), 'cue'),
    ('predict', ('actions',), 'predictions'),
    ('investigate', ('predictions',), 'supported'),
    ('commit', ('supported', 'cue'), 'outcome'),
)
UNDECIDED = epistemic.ABSTAIN


class Relations:
    """Original 010 persistent records with a separately reconstructed cue index."""
    def __init__(self,journal=None):
        self.journal = journal if journal is not None else memory.Journal()

    def commit(self,scope,cue,domain,choice,receipts,utterances,bindings):
        cue = tuple(cue)
        identity = ir3.ident(scope,json.dumps(cue[:96]))
        key = ir3.bipolar(identity)
        prior = self.journal.latest.get(identity)
        if prior and dict(prior.typed)['variant']!=str(choice):
            return False
        payload = (('domain',domain),('variant',str(choice)),('verified','yes'),
                   ('cue',json.dumps(cue)),('evidence',json.dumps(receipts)),
                   ('carriers',json.dumps(utterances)),('bindings',json.dumps(bindings)))
        self.journal.append(memory.Record(identity,1 if prior is None else prior.revision+1,
            key,payload,(('scope',scope),('kind','verified-relational-contract'))))
        return True

    def lookup(self,cues,scope):
        groups = {}
        for record in self.journal.active():
            data = dict(record.typed)
            provenance = dict(record.graph)
            if data.get('verified')!='yes' or provenance.get('kind')!='verified-relational-contract':
                continue
            cue = tuple(json.loads(data['cue']))
            expected = ir3.ident(provenance['scope'],json.dumps(cue[:96]))
            if (record.id,record.key)!=(expected,ir3.bipolar(expected)):
                raise ValueError('Relational journal identity mismatch')
            groups.setdefault(cue[:96],[]).append((cue,record))
        if not groups:
            return [], []
        slots = list(groups.values())
        index_rows = [memory.Record(f'cue-{idx}',1,items[0][0],
                      tuple(('reference',row.id) for _,row in items),(('kind','cue'),))
                      for idx,items in enumerate(slots)]
        if len(index_rows)>=2:
            index = memory.Index(index_rows)
            ranks = index.rank([bits for _,bits in cues])
        else:
            # 010 requires two records. A single enrolled feature imprint
            # can be addressed only by native exact lookup semantics.
            ranks = [(0,1. if tuple(bits)==index_rows[0].key else 0.,1.) for _,bits in cues]
            index = None
        found = []
        trace = []
        for (position,bits),rank in zip(cues,ranks):
            row = index.choose(bits,rank,address.THRESHOLD) if index is not None else (
                index_rows[0] if rank[1]==1. else None)
            trace.append(dict(position=position,similarity=rank[1],margin=rank[2],cue=row.id if row else None))
            if row:
                found.extend(record for _,record in slots[rank[0]] if dict(record.graph)['scope']==scope)
        return list({record.id:record for record in found}.values()),trace


class Learner:
    def __init__(self,device):
        self.engine = parent.Engine(device)
        self.action_index = address.AddressIndex(self.engine,memory.Journal.restore(ACTION_MEMORY))
        self.effects = {}

    def address(self,text,scopes):
        raw,trace = self.action_index.retrieve(text)
        admitted = []
        for position,slot in raw:
            records = [row for row in self.action_index.records[slot.key]
                       if dict(row.graph)['scope'] in scopes]
            ports = {dict(row.typed)['port'] for row in records}
            admitted.append(dict(position=position,records=[row.id for row in records],
                                 port=next(iter(ports)) if len(ports)==1 else None))
        try:
            cues,_ = self.action_index.encode(text)
        except ValueError:
            cues = []
        positions = {x['position'] for x in admitted if x['port']}
        leftover = [(i,vec) for i,vec in enumerate(cues) if i not in positions]
        return admitted,leftover,trace

    def action_effect(self,card,state,port,arm=None):
        rt = self.engine.rt
        scene = tuple(map(tuple,card['scene']))
        key = (scene,state,port,arm)
        if key in self.effects:
            return self.effects[key]
        if arm is None:
            rows,trace = self.engine.predict('080c-effect',[(scene,state)])
            result = rows[0][parent.PORTS.index(port)]
            value = None if result==UNDECIDED else rt.r9.SYMBOLS[result]
        else:
            typed = self.engine.route_input('080c-reconsider',scene,state,port,1)
            graph = rt.r9.r6.Input('080c-reconsider',typed.graph,state,'forward',2,'base')
            symbols = {symbol:symbol for pair in typed.graph for symbol in pair}
            # Fixed public intervention, independent of which hypothesis is true.
            perturb = next((symbol for symbol in sorted(symbols) if symbol!=state),None) if arm=='incorrect' else None
            value,trace = reconsider.feedback_route(rt,graph,typed,symbols,perturb,arm=='feedback')
        self.effects[key] = (value,trace)
        return value,trace

    def execute(self,card,occurrences,domain,choice,arm=None):
        if len(occurrences)!=2 or not all(o['port'] for o in occurrences):
            return dict(observed=UNDECIDED,states=None,steps=[],reason='Occurrence binding incomplete')
        objects = card['objects']
        states = dict(objects)
        roles = [objects[0][0],objects[1][0]]
        order = [0,1]
        if domain=='p':
            roles[1] = roles[0]
            if choice:
                order.reverse()
        elif domain=='b':
            if choice:
                roles.reverse()
        elif domain=='c':
            roles[1] = roles[0]
        else:
            raise ValueError('Unknown structural capability')
        steps = []
        for ordinal,which in enumerate(order):
            entity = roles[which]
            if domain=='c' and choice==0 and ordinal==1 and states[entity]!=card['success']:
                steps.append(dict(position=occurrences[which]['position'],entity=entity,status='guard closed'))
                break
            before = states[entity]
            after,trace = self.action_effect(card,before,occurrences[which]['port'],arm)
            steps.append(dict(position=occurrences[which]['position'],entity=entity,before=before,after=after,
                              port=occurrences[which]['port'],native=trace))
            if after is None:
                return dict(observed=UNDECIDED,states=None,steps=steps)
            states[entity] = after
        return dict(observed=self.engine.rt.r9.IDX[states[card['focus']]],states=states,steps=steps)

    def revise(self,lesson,occurrences,predictions,observe,feedback,prior):
        if observe is None:
            return None,[],{}
        rt = self.engine.rt
        receipts = {}
        log = []
        observed = {}
        past = None
        contradiction = False
        # The two structural hypotheses occupy one bit in 012R6's native fixed window.
        beliefs = dict(n=[prior,.5,.5],b=[prior,.5,.5],preds=[i&1 for i in range(8)],
                       cards=[dict(certified=True,accuracy=1.) for _ in lesson['cards']])
        journal = ir3.EvidenceMemory(memory)
        for turn in range(5):
            beliefs['wp'] = [[pair[i&1]['observed'] for i in range(8)] for pair in predictions]
            compatible = epistemic.allowed(beliefs,observed)
            weights = epistemic.neural(self.engine.verifier,beliefs,observed,rt.d)
            provisional = None if not compatible else max(compatible,key=lambda i:weights[i])&1
            event = dict(turn=turn,prior=past,provisional=provisional,compatible=compatible,
                         observed=dict(observed),posterior=weights)
            log.append(event)
            chosen = epistemic.consensus(beliefs,compatible)
            complete = all(all(x['observed']!=UNDECIDED for x in predictions[i]) for i in observed)
            if chosen!=UNDECIDED and observed and complete:
                event['verified_choice'] = chosen
                return chosen,log,receipts
            if turn==4 or not compatible:
                break
            masked = epistemic.normalized([weights[i] if i in compatible else 0. for i in range(8)])
            card = epistemic.choose(beliefs,observed,masked)
            if card is None:
                break
            symbol,source = observe(card)
            obs = rt.r9.IDX[symbol]
            observed[card] = obs
            receipts[card] = dict(source=source,observed=symbol)
            journal.record(lesson['scope'],source,2,symbol)
            expected = predictions[card][provisional]['observed']
            past = provisional
            event.update(card=card,expected=expected,observed_symbol=symbol,provenance=source)
            if expected not in (UNDECIDED,obs) and not contradiction:
                contradiction = True
                event['contradiction'] = True
                if feedback in ('feedback','incorrect','no-feedback'):
                    predictions[:] = [[self.execute(card_data,occurrences,lesson['domain'],variant,
                        feedback) for variant in (0,1)] for card_data in lesson['cards']]
                    event['recurrent_effects'] = predictions.copy()
        return None,log,receipts

    def acquire(self,lesson,relations,observe,feedback,*,persist=True,prior=.5):
        if set(lesson)!={'id','scope','domain','carriers','scopes','cards'} or len(lesson['cards'])!=4:
            raise ValueError('Unexpected public acquisition fields')
        if lesson['domain'] not in CONTRACTS:
            raise ValueError('Unsupported public capability pair')
        state = {'raw':lesson['carriers']}
        trace = []
        calls = 0
        for step in range(len(CATALOG)):
            ready,ids,target,edges,size = hrl.graph(CATALOG,state,set(),'outcome',80501+step)
            if not ready:
                break
            paths,count = self.engine.core.composer.paths(edges,[ids[row[0]] for row in ready],target,size,lesson['id'])
            calls += count
            ranked = [(p['distance'],idx) for idx,p in enumerate(paths) if 0<p['distance']<16]
            if not ranked:
                break
            name,_,out = ready[min(ranked)[1]]
            event = dict(contract=name,paths=paths)
            trace.append(event)
            if name=='address':
                state[out] = [self.address(text,lesson['scopes']) for text in state['raw']]
                event['addressing'] = [dict(occurrences=a,trace=c) for a,_,c in state[out]]
            elif name=='seek_cue':
                imprint_sets = [{tuple(bits[:96]) for _,bits in row[1]} for row in state['actions']]
                shared = set.intersection(*imprint_sets) if imprint_sets else set()
                state[out] = next((bits for _,bits in state['actions'][0][1] if tuple(bits[:96]) in shared),None) if len(shared)==1 else None
                event['shared_imprints'] = len(shared)
            elif name=='predict':
                if not state['actions']:
                    state[out] = []
                else:
                    occurrences = state['actions'][0][0]
                    signatures = [tuple(o['port'] for o in result[0]) for result in state['actions']]
                    viable = len(occurrences)==2 and len(set(signatures))==1 and all(signatures[0])
                    state[out] = [[self.execute(c,occurrences,lesson['domain'],i) for i in (0,1)]
                                  for c in lesson['cards']] if viable else []
                event['native_predictions'] = state[out].copy()
            elif name=='investigate':
                state[out],event['revision'],state['receipts'] = self.revise(
                    lesson,state['actions'][0][0],state['predictions'],observe,feedback,prior
                ) if state['predictions'] else (None,[],{})
            else:
                value = state['supported']
                eligible = value is not None and state['cue'] is not None
                committed = bool(eligible and persist and relations.commit(
                    lesson['scope'], state['cue'], lesson['domain'],value,state['receipts'],
                    state['raw'],[a[0] for a in state['actions']]))
                state[out] = dict(choice=value if eligible else None,epistemic_choice=value,
                                  committed=committed,eligible_to_commit=eligible,
                                  identified_cue=state['cue'] is not None)
        return dict(utterances=state['raw'],trace=trace,controller_calls=calls,initial_prior=prior,
                    **state.get('outcome',{'choice':None,'committed':False}))

    def apply(self,request,relations,*,corrupt=False):
        if set(request)!={'id','scope','utterance','scopes','card'}:
            raise ValueError('Raw apply cannot receive relation IDs, keys or expected bindings')
        state = {'raw':request['utterance']}
        events = []
        calls = 0
        catalog = (('address',('raw',),'actions'),('recall',('actions',),'records'),
                   ('execute',('records',),'result'))
        for step in range(len(catalog)):
            ready,ids,target,edges,size = hrl.graph(catalog,state,set(),'result',80540+step)
            paths,count = self.engine.core.composer.paths(edges,[ids[x[0]] for x in ready],
                                                          target,size,request['id'])
            calls += count
            ranked = [(p['distance'],i) for i,p in enumerate(paths) if 0<p['distance']<16]
            if not ranked:
                break
            name,_,field = ready[min(ranked)[1]]
            event = dict(contract=name,paths=paths)
            events.append(event)
            if name=='address':
                state[field]=self.address(state['raw'],request['scopes'])
                event['addressing']=state[field][2]
            elif name=='recall':
                state[field],event['cue_ranks'] = relations.lookup(state['actions'][1],request['scope'])
                event['records'] = [dict(id=r.id,revision=r.revision,scope=dict(r.graph)['scope']) for r in state[field]]
            else:
                state[field] = dict(states=None,reason='No unambiguous scoped relation memory')
                if len(state['records'])==1:
                    data = dict(state['records'][0].typed)
                    # Corruption changes the recalled proposal only, never the persisted record.
                    variant = int(data['variant']) ^ int(corrupt)
                    state[field] = self.execute(request['card'],state['actions'][0],data['domain'],variant)
                    state[field].update(domain=data['domain'],variant=variant,perturbed=corrupt)
        return dict(utterance=state['raw'],controller_calls=calls,trace=events,
                    **state.get('result',{'states':None,'reason':'Native continuation unresolved'}))

