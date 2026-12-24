"""Cumulative overlay. A successful historical interpretation is immutable."""

import torch
import grammar085 as g
from transforms088 import segment_alignments
from runtime088 import Runtime as Parent
from reason087 import answer,polarity
from quant086 import QUESTIONS,ROLE_ORDER,Unresolved
from head090 import OI,RI,features
from align090 import BEAM,proposal,value_at


def existing_hints(result):
    observed={}
    for clause in result.get('alignment',[]):
        suggestions=clause.get('candidates',[])
        if not suggestions:
            continue
        top=suggestions[0]
        slots={role:entry['span'][0] for role,entry in top['arguments'].items()
               if entry.get('span') and role in RI}
        observed[clause['record'],tuple(clause['span'])]=slots
    return observed


class Runtime(Parent):
    def __init__(self, device):
        super().__init__(device)
        self.head=None
        self.residual_shells=[]
        self.residual_lexicon={}
        self.mode='A'

    def ablated(self,records,baseline,store,state,statement):
        readings=[]
        clauses={}
        for clause in baseline.get('alignment',[]):
            hypotheses=clause.get('candidates',[])
            if hypotheses:
                clauses.setdefault(clause['record'],hypotheses[0])
        known={x for op in state for x in (op['owner'],op.get('recipient')) if x}
        operations=[]
        for index,r in enumerate(records):
            tokens=r['tokens']
            clause=clauses.get(index,{})
            selected=clause.get('operation')
            op_name=selected if selected in OI else 'init'
            slots={role:v['span'][0] for role,v in clause.get('arguments',{}).items()
                   if v.get('span') and role in RI}
            anchors={i for x in clause.get('matched_lexical_evidence',[]) for i in range(*x['span'])}
            value=features(tokens,{},slots,{},anchors,known,set(range(len(tokens)))-anchors,self.rt.d)
            with torch.no_grad():
                states=r['contextual'].to(self.rt.d)
                op=torch.tensor([OI[op_name]],device=self.rt.d)
                p=self.head(states[None],value[None],op)[0].softmax(dim=0)
            readings.append({role:dict(position=int(p[:,i].argmax()),confidence=float(p[:,i].max()))
                             for role,i in RI.items()})
            if selected not in ROLE_ORDER or not clause:
                continue
            required=list(ROLE_ORDER[selected])
            if 'attribute' in slots:
                required.append('attribute')
            values={}
            used=set()
            try:
                for role in required:
                    position=slots.get(role,readings[-1][role]['position'])
                    if position in used or position in anchors:
                        raise Unresolved('Ablated hypothesis overlaps a lexical anchor or argument')
                    values[role]=value_at(tokens[position],role,store,known)
                    used.add(position)
            except Unresolved:
                continue
            operations.append(dict(op=selected,**values))
        proof=[]
        if operations:
            trial=self.try_native(operations,state,statement)
            cognitive=self.explore([trial])
            proof.append({k:v for k,v in trial.items() if k!='revised'})
        else:
            cognitive={}
        return dict(outcome='plausible' if any(answer(x.get('native',{})) is not None for x in proof)
                    else 'unsupported',reason='Residual transformation evidence disabled',
                    ungrounded_role_scores=readings,attempts=proof,cognitive=cognitive)

    def interpret(self,text,store,state=(),statement=False):
        baseline,revised=super().interpret(text,store,state,statement)
        if self.mode=='A':
            return baseline,revised
        receipt=dict(baseline=baseline,mode=self.mode)
        if baseline['status']=='EXECUTED':
            return dict(baseline,residual=dict(receipt,outcome='preserved')),revised
        if (self.head is None or baseline.get('plan') and baseline.get('native')
                or any(op.get('op') in ('attribute_query','negated_init') for op in baseline.get('operations',[]))):
            return dict(baseline,residual=dict(receipt,outcome='unsupported')),state
        try:
            records=self.language(text)
        except ValueError:
            return dict(baseline,residual=dict(receipt,outcome='unsupported')),state
        if polarity(records):
            return dict(baseline,residual=dict(receipt,outcome='contradictory',
                                              reason='Unresolved polarity cannot authorize a recovery')),state
        if self.mode=='D':
            return dict(baseline,residual=dict(receipt,**self.ablated(records,baseline,store,state,statement))),state
        prior={p for op in state for p in (op['owner'],op.get('recipient')) if p}
        hints=existing_hints(baseline)
        traced=segment_alignments(records,self.learned,store,state)
        paths=[dict(operations=[],verified=True,score=0.,known=prior,inherited=None,bindings=[],changed=False)]
        steps=[]
        previous=None
        for clause in traced:
            index=clause['record']
            lo,hi=clause['span']
            if index!=previous:
                for path in paths:
                    path['inherited']=None
                previous=index
            variants,logged=[],[]
            for path in paths:
                fixed=[item for item in clause['candidates'] if item['operation']['op'] in OI
                       and item['operation']['op']!='edge']
                if len(fixed)==1 and (not fixed[0]['arguments'].get('owner') or
                                      fixed[0]['arguments']['owner']['span'] is not None or
                                      fixed[0]['operation']['owner']==path['inherited']):
                    item=fixed[0]
                    options=[dict(operation=item['operation'],arguments=item['arguments'],certified=True,
                                  score=0.,preserved_entire_clause=True)]
                else:
                    options=proposal(self,records[index],lo,hi,clause['punctuation'],store,path['known'],
                                     path['inherited'],hints.get((index,(lo,hi)),{}))
                logged.extend(options)
                for option in options:
                    op=option['operation']
                    verified=path['verified'] and option['certified']
                    people={op.get('owner'),op.get('recipient')}-{None}
                    world=path['known']|people if verified and op['op'] not in QUESTIONS else path['known']
                    variants.append(dict(operations=[*path['operations'],op],verified=verified,
                                         score=path['score']+option['score'],known=world,
                                         inherited=op.get('owner') if op['op'] not in QUESTIONS else None,
                                         bindings=[*path['bindings'],option],
                                         changed=path['changed'] or not option.get('preserved_entire_clause')))
            steps.append(dict(record=index,span=[lo,hi],tokens=clause['text'],suggestions=logged,
                              unresolved=[] if logged else clause['text']))
            if not variants:
                return dict(baseline,residual=dict(receipt,outcome='unsupported',proposals=steps)),state
            distinct={}
            for option in sorted(variants,key=lambda p:(not p['verified'],-p['score'])):
                key=g.encode(option['operations'])
                distinct.setdefault(key,option)
            paths=list(distinct.values())[:BEAM]
        attempts=[]
        for path in paths:
            if not path['changed']:
                continue
            attempt=self.try_native(path['operations'],state,statement)
            attempts.append(dict(attempt,verified=path['verified'],bindings=path['bindings']))
        cognitive=self.explore(attempts)
        grounded=[x for x in attempts if x['verified']]
        usable=[x for x in attempts if answer(x.get('native',{})) is not None]
        verified=[x for x in usable if x['verified']]
        receipt.update(proposals=steps,cognitive=cognitive,
                       attempts=[{k:v for k,v in x.items() if k!='revised'} for x in attempts])
        if len(verified)==len(grounded)==1:
            selected=verified[0]
            receipt.update(outcome='verified',feedback=self.soft_binding(selected['plan']),
                           preserved=[b for b in selected['bindings'] if b.get('preserved_entire_clause')])
            return dict(status='EXECUTED',native=selected['native'],operations=selected['operations'],
                        plan=selected['plan'],residual=receipt),selected['revised']
        if usable:
            receipt['outcome']='plausible'
            read_only=all(all(op['op'] in QUESTIONS for op in x['operations']) for x in usable)
            if read_only:
                relation=('competing' if len({answer(x['native']) for x in usable})>1 else 'conditional')
            elif len(usable)==1 and len(usable[0]['plan']['query']['targets'])==1:
                relation='conditional_mutation'
            else:
                return dict(baseline,status='UNRESOLVED',type='unsupported',residual=receipt,
                            reason='Several changes or targets remain possible. Please identify the intended event or inventory.'),state
            return dict(baseline,status='UNRESOLVED',type=relation,
                        attempts=receipt['attempts'],residual=receipt,
                        reason='A native reading is possible but the full argument binding is unresolved.'),state
        receipt['outcome']=('contradictory' if any(x.get('native',{}).get('reason')=='inventory underflow'
                                                  for x in attempts) else 'unsupported')
        return dict(baseline,residual=receipt),state
