"""Typed premise boundary and original native execution backbone."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'NEXUS-079'), str(ROOT/'NEXUS-078'), str(ROOT)]
import address
from address import parent, memory
import nexus021r1 as hrl
import nexus015ir3 as ir3
import nexus075r3_semantics as semantics
from nexus.checkpoint import file_hash

ACTION_MEMORY = ROOT/'NEXUS-079/runs/1797699152637207600/semantic_memory.jsonl'
RELATION_MEMORY = ROOT/'NEXUS-080-C/runs/1797713020518966100/relations.jsonl'
BASELINE = ROOT/'NEXUS-080-C/runs/1797713020518966100/summary.json'
OPS = {'add':'+','sub':'-','mul':'*','div':'/'}
CATALOG = (('bind',('premises',),'bindings'),('compose',('bindings',),'trace'),
           ('verify',('trace',),'answer'))


def validate(plan):
    if not isinstance(plan,dict) or set(plan)!={'groups','events','query'}:
        raise ValueError('missing or malformed premise representation')
    groups,events,q = (plan[k] for k in ('groups','events','query'))
    if not 1<=len(groups)<=4 or len(events)>5 or not q['targets']:
        raise ValueError('unsupported group, action or query cardinality')
    identities=set()
    for g in groups:
        identity=(g['entity'],g['attribute'],g['item'])
        if identity in identities:
            raise ValueError('duplicate entity/attribute/item identity')
        identities.add(identity)
        if not g['entity'] or not g['item'] or type(g['quantity']) is not int or not 0<=g['quantity']<=255:
            raise ValueError('invalid initial quantity or source binding')
        if type(g.get('multiplicity',1)) is not int or not 1<=g.get('multiplicity',1)<=32:
            raise ValueError('invalid initial multiplicity')
    slots=set(range(len(groups)))
    if (any(type(c) is not int for c in q['targets']) or not set(q['targets'])<=slots
            or len(set(q['targets']))!=len(q['targets']) or not 0<=q['after']<=len(events)):
        raise ValueError('invalid query scope or time')
    for i,e in enumerate(events):
        if (e['op'] not in (*OPS,'move') or type(e['target']) is not int or e['target'] not in slots
                or type(e['quantity']) is not int or not 0<=e['quantity']<=255):
            raise ValueError('invalid event or argument')
        if e['op']=='move' and (e.get('destination') not in slots or e['destination']==e['target']):
            raise ValueError('invalid transfer target')
        if e['op']=='div' and not e['quantity']:
            raise ValueError('division by zero')
        if type(e.get('multiplicity',1)) is not int or not 1<=e.get('multiplicity',1)<=32:
            raise ValueError('invalid event multiplicity')
        if e.get('after',[])!=([i-1] if i else []):
            raise ValueError('missing or conflicting temporal dependency')
        guard=e.get('guard')
        if guard and (guard['left'] not in slots or guard['op'] not in semantics.CMP or
                      (guard.get('right_slot') is not None and guard['right_slot'] not in slots) or
                      (guard.get('right_slot') is None and type(guard.get('threshold')) is not int)):
            raise ValueError('invalid guard binding')


class Cognitive:
    def __init__(self,device):
        self.engine=parent.Engine(device)
        self.rt=self.engine.rt
        self.actions=None
        self.relations=None
        self.cache={}
        self.dispatch={}

    def memory_evidence(self,text,scope):
        if self.actions is None:
            self.actions=address.AddressIndex(self.engine,memory.Journal.restore(ACTION_MEMORY))
            # The 080-C relation record format is used unchanged as data only.
            from importlib.util import spec_from_file_location,module_from_spec
            spec=spec_from_file_location('nexus080c_frozen_records',ROOT/'NEXUS-080-C/learner.py')
            module=module_from_spec(spec)
            spec.loader.exec_module(module)
            self.relations=module.Relations(memory.Journal.restore(RELATION_MEMORY))
        try:
            matches,trace=self.actions.retrieve(text)
            cues,_=self.actions.encode(text)
        except ValueError as exc:
            return dict(reason=str(exc),tensor=[0.]*5,action_refs=[],relation_refs=[])
        refs=[row for _,cue in matches for row in self.actions.records[cue.key]
              if dict(row.graph)['scope']==scope]
        admitted_positions={position for position,_ in matches}
        records,scores=self.relations.lookup([(i,bits) for i,bits in enumerate(cues)
                                              if i not in admitted_positions],scope)
        vec=[0.]*5
        for row in records:
            fields=dict(row.typed)
            if fields['domain'] in ('p','b','c'):
                vec[('p','b','c').index(fields['domain'])]=1 if fields['variant']=='1' else -1
        for row in refs:
            vec[3+parent.PORTS.index(dict(row.typed)['port'])]=1
        return dict(tensor=vec,action_refs=[row.id for row in refs],relation_refs=[row.id for row in records],
                    association=trace,relation_ranks=scores)

    def bind(self,plan):
        validate(plan)
        r=self.rt.r9
        n=len(plan['groups'])
        entities=list(r.SYMBOLS[:n])
        refs=[e['target'] for e in plan['events']]
        refs += [e['destination'] for e in plan['events'] if e['op']=='move']
        refs += list(plan['query']['targets'])
        if n+len(refs)>len(r.SYMBOLS):
            raise ValueError('Native incidence graph exceeds symbol capacity')
        start=list(r.SYMBOLS[n:n+len(refs)])
        edges=tuple((a,entities[b]) for a,b in zip(start,refs))
        typed=tuple(('R',a,b) for a,b in edges)
        jobs=[r.Input('080c-r2-incidence',typed,edges,a,(('R','forward'),),a,'mixed',r.N,'base')
              for a in start]
        models=self.rt.models
        seeds,_=r.initial(models['core'],jobs,'clean',self.rt.a.seed,self.rt.d,self.rt.a.batch)
        checked=r.repair(models['core'],models['verifier'],jobs,seeds,'top4',2,
                         self.rt.vth,self.rt.d,self.rt.a.batch)
        landed=[r.SYMBOLS[row['trace'][0]] if row['trace'] else None for row in checked]
        if landed!=[entities[i] for i in refs]:
            raise ValueError('007/008/009 could not verify supplied incidence')
        return dict(initial=seeds,repaired=checked,graph=edges,verified_slots=landed)

    def execute_native(self,plan):
        # The host lowers typed events only. Every quantity change and sum is
        # evaluated by the immutable 015G VM with its native selector.
        vm=lambda expression:semantics.vm(self.rt,expression)
        values=[vm(f"{g['quantity']}*{g.get('multiplicity',1)}") for g in plan['groups']]
        snapshots=[values.copy()]
        trace=[]
        for i,event in enumerate(plan['events']):
            target,qty,operation=(event[k] for k in ('target','quantity','op'))
            before=values.copy()
            guard=event.get('guard')
            active=True
            if guard:
                rhs=values[guard['right_slot']] if guard.get('right_slot') is not None else guard['threshold']
                active=semantics.CMP[guard['op']](values[guard['left']],rhs)
            expressions=[]
            if active:
                qty=vm(f"{qty}*{event.get('multiplicity',1)}")
                if operation in ('sub','move') and values[target]<qty:
                    raise ValueError('inventory underflow')
                if operation=='move':
                    receiver=event['destination']
                    expressions=[(target,f'{values[target]}-{qty}'),(receiver,f'{values[receiver]}+{qty}')]
                else:
                    expressions=[(target,f'{values[target]}{OPS[operation]}{qty}')]
                for slot,expr in expressions:
                    values[slot]=vm(expr)
            trace.append(dict(occurrence=i,active=active,before=before,after=values.copy(),vm=expressions))
            snapshots.append(values.copy())
        q=plan['query']
        selected=[snapshots[q['after']][i] for i in q['targets']]
        answer=vm('+'.join(map(str,selected)))
        return dict(answer=answer,snapshots=snapshots,steps=trace,query=q)

    def run(self,plan):
        state={'premises':plan}
        trace=[]
        calls=0
        fingerprint=ir3.ident('080c-r3-plan',json.dumps(plan,sort_keys=True))
        if fingerprint in self.cache:
            return deepcopy(self.cache[fingerprint])
        for step in range(len(CATALOG)):
            if step not in self.dispatch:
                ready,ids,target,edges,size=hrl.graph(CATALOG,state,set(),'answer',82311+step)
                pred,count=self.engine.core.composer.paths(edges,[ids[c[0]] for c in ready],target,size,'080c-r2')
                if not pred or not 0<pred[0]['distance']<16:
                    return dict(status='UNRESOLVED',reason='HRL contract unreachable',steps=trace)
                self.dispatch[step]=(ready[0][0],ready[0][2],pred)
                calls+=count
            name,field,pred=self.dispatch[step]
            event=dict(contract=name,frontier=pred)
            trace.append(event)
            try:
                if name=='bind':
                    state[field]=self.bind(plan)
                    event['native_binding']=state[field]
                elif name=='compose':
                    state[field]=self.execute_native(plan)
                    event['execution']=state[field]
                else:
                    second=self.execute_native(plan)
                    if state['trace']!=second:
                        raise ValueError('native replay mismatch')
                    state[field]=second['answer']
            except (TypeError,KeyError,ValueError,RuntimeError,AssertionError,ArithmeticError,self.rt.g.Blocked) as exc:
                result=dict(status='UNRESOLVED',reason=str(exc),steps=trace,controller_calls=calls)
                break
        else:
            result=dict(status='EXECUTED',answer=state['answer'],snapshots=state['trace']['snapshots'],
                        steps=trace,controller_calls=calls,
                        certification='typed execution only; independent language/observations still required')
        if len(self.cache)<2048:
            self.cache[fingerprint]=result
        return deepcopy(result)

