"""Revisable linguistic hypotheses over the existing Frontier entry points."""

import difflib
import grammar085 as g
import nexus021r1
from align090 import (BEAM,ROLE_TYPE,blocks,independent,layouts,proposal,value_at)
from head090 import OI,RI
from quant086 import QUESTIONS,Unresolved,plan_for
from reason087 import answer,polarity
from runtime088 import Runtime as StableRuntime
from runtime090 import Runtime as HistoricalRuntime,existing_hints
from transforms088 import segment_alignments


MAX_ATTEMPTS=6
GROUND_ONLY={'attribute_query','negated_init'}


def typed_identity(graph):
    return (sorted(tuple(e) for e in graph['edges']),tuple(graph['query']),bool(graph.get('complete')))


def compact(attempt):
    return {k:v for k,v in attempt.items() if k!='revised'}


def independent_assignments(runtime,record,lo,hi,mark,store,known,inherited):
    """Expose uniquely witnessed roles even when the neural beam misses them."""
    tokens=record['tokens'][lo:hi]
    normalized=g.words(tokens)
    lexical=runtime.residual_lexicon
    for shell in runtime.residual_shells:
        if shell['mark']!=mark or shell['inherited'] and inherited is None:
            continue
        for _,positions,cues,empty,_ in layouts(normalized,shell,False):
            assigned={}
            for ps,rs in blocks(positions,shell['roles'],empty):
                local=[(p,[r for r in rs if independent(tokens[p],r,store,lexical,known)]) for p in ps]
                if any(len(roles)!=1 for _,roles in local):
                    break
                chosen={roles[0]:p for p,roles in local}
                if (set(chosen)!=set(rs) or
                        [roles[0] for _,roles in local if ROLE_TYPE[roles[0]]=='$E']!=
                        [r for r in rs if ROLE_TYPE[r]=='$E']):
                    break
                assigned.update(chosen)
            else:
                try:
                    values={r:value_at(tokens[p],r,store,known) for r,p in assigned.items()}
                except Unresolved:
                    continue
                if shell['inherited']:
                    values['owner']=inherited
                yield dict(operation=dict(op=shell['op'],**values),
                           arguments={r:dict(value=values[r],span=[p+lo,p+lo+1]) for r,p in assigned.items()},
                           source='independent_role_witness',provenance=shell['provenance'],
                           lexical_evidence=cues,supported=True,score=0.,issues=[])


class Runtime(HistoricalRuntime):
    """A dispatch boundary and evidence adjudication over the NEXUS-090 architecture."""

    def run_plan(self,plan):
        result=super().run_plan(plan)
        if getattr(self,'access_log',None) is not None:
            self.access_log.append(dict(contract='080C-R3',plan=plan,status=result['status'],
                                        native_steps=result.get('steps',[]),native_calls=result.get('controller_calls',0)))
        return result

    def baseline(self,text,store,state,statement):
        return StableRuntime.interpret(self,text,store,state,statement)

    def request_access(self,text,state,has_bindings,independent):
        """Dispatch a native evidence obligation even if no utterance binding exists."""
        supplied={'utterance':text,'verified_inventory':list(state),
                  'available_linguistic_bindings':bool(has_bindings),
                  'independent_objective':independent.get('objective'),
                  'independent_relation':independent.get('relation')}
        ready_state={'objective_pending':True}
        if state:
            ready_state['verified_inventory']=True
        if independent.get('relation'):
            ready_state['verified_relation']=True
        if has_bindings:
            ready_state['linguistic_hypotheses']=True
        catalog=(('inventory_evidence',('verified_inventory',),'access'),
                 ('relational_evidence',('verified_relation',),'access'),
                 ('linguistic_evidence',('linguistic_hypotheses',),'access'),
                 ('clarify_scope',('objective_pending',),'access'))
        ready,ids,target,edges,size=nexus021r1.graph(catalog,ready_state,set(),'access',90101)
        scored,calls=self.engine.core.composer.paths(edges,[ids[x[0]] for x in ready],
                                                       target,size,'090R1-evidence-access')
        return dict(supplied=supplied,ready=[x[0] for x in ready],paths=scored,controller_calls=calls)

    def snapshot(self,state,independent):
        """Evaluate established facts without pretending they answer unknown English."""
        obj=independent.get('objective')
        if obj:
            trial=self.try_native([obj],state,False)
            if 'plan' in trial:
                trial['native']=self.run_plan(trial['plan'])
            return dict(compact(trial),answer_authorized=False,kind='independent_objective')
        first=next((x for x in state if x['op']=='init'),None)
        if first is None:
            return None
        request={k:first[k] for k in ('owner','item','attribute') if k in first}
        trial=self.try_native([dict(request,op='current')],state,False)
        if 'plan' in trial:
            trial['native']=self.run_plan(trial['plan'])
        return dict(compact(trial),answer_authorized=False,kind='verified_session_probe')

    def relation_trials(self,initial,independent,receipt,state):
        trusted=independent.get('relation')
        if not trusted:
            return None
        originals=initial.get('relation_candidates',[])
        trials=[]
        for candidate in [*originals[:BEAM],trusted]:
            signature=typed_identity(candidate)
            if any(signature==item['signature'] for item in trials):
                continue
            native,trace=self.native.execute(independent['tokens'],candidate)
            trials.append(dict(candidate=candidate,signature=signature,native=native,trace=trace,
                               supported=signature==typed_identity(trusted)))
        receipt['relation_trials']=trials
        selected=next((x for x in trials if x['supported'] and x['native']['status']!='UNRESOLVED'),None)
        receipt['outcome']='verified' if selected else 'unsupported'
        if selected:
            return dict(status='EXECUTED_RELATION',operations=[],native_relation=selected['native'],
                        residual=receipt),state
        return dict(status='UNRESOLVED',operations=[],residual=receipt,
                    reason='The independently grounded relation did not produce a verified native result.'),state

    def lexical_conflicts(self,operation,known_items,requested):
        lexicon=self.residual_lexicon
        issues=[]
        for role,other in (('item','attribute'),('attribute','item')):
            word=operation.get(role)
            if word and other in lexicon.get(word,()) and role not in lexicon.get(word,()):
                issues.append(dict(kind='role_type_conflict',word=word,role=role,independent_type=other))
        item=operation.get('item')
        if (operation['op'] not in QUESTIONS|GROUND_ONLY and item and item not in known_items and
                'item' not in lexicon.get(item,()) and item not in requested and requested):
            near=[x for x in requested if item!=x and difflib.SequenceMatcher(None,item,x).ratio()>=.75]
            if near:
                issues.append(dict(kind='unverified_item_identity',word=item,related=near))
        return issues

    def options(self,record,clause,path,store,hints,requested,known_items):
        lo,hi=clause['span']
        mark=clause['punctuation']
        tokens=record['tokens'][lo:hi]
        results=[]
        for item in clause['candidates']:
            op=item['operation']
            if op['op']=='edge':
                continue
            issues=self.lexical_conflicts(op,known_items,requested)
            binding=item['arguments']
            if (binding.get('owner',{}).get('span') is None and op.get('owner')!=path['inherited']):
                issues.append(dict(kind='unresolved_scope'))
            if item.get('unmatched'):
                issues.append(dict(kind='unmatched_lexical_content',tokens=item['unmatched']))
            if not any(item.get(k) for k in ('provenance','source')):
                issues.append(dict(kind='missing_acquisition_evidence'))
            results.append(dict(item,supported=not issues,score=0.,issues=issues,
                                source=item.get('source','088 learned frame')))
        if not results or any(x['issues'] for x in results) or len(results)>1 or path['review']:
            if self.head is not None and self.mode!='D':
                proposed=proposal(self,record,lo,hi,mark,store,path['known'],path['inherited'],hints)
                self.access_log.append(dict(contract='residual_role_pointer',span=[lo,hi],
                                            proposals=len(proposed)))
                for x in proposed:
                    op=x['operation']
                    issues=self.lexical_conflicts(op,known_items,requested)
                    issues.extend(dict(kind=label,detail=x[label]) for label in
                                  ('incompatible_roles','ambiguity','missing_anchor_positions','unmatched') if x[label])
                    # The historic certificate includes a pointer cutoff. R1 verifies the
                    # underlying independent constraints and keeps the score advisory.
                    results.append(dict(x,supported=not issues,issues=issues,source='neural_revision'))
                results.extend(independent_assignments(self,record,lo,hi,mark,store,path['known'],path['inherited']))
        unique={}
        for option in sorted(results,key=lambda x:(not x['supported'],x['source']!='neural_revision',-x['score'])):
            key=g.encode(option['operation'])
            if key not in unique:
                unique[key]=option
            else:
                other=unique[key]
                other.setdefault('corroborating_sources',[]).append(option['source'])
        return list(unique.values())[:MAX_ATTEMPTS]

    def compose_candidates(self,records,store,state,initial,review):
        if not records:
            return [],[]
        known={x for op in state for x in (op['owner'],op.get('recipient')) if x}
        known_items={op['item'] for op in state}
        hints=existing_hints(initial)
        clauses=segment_alignments(records,self.learned,store,state)
        requested={c['operation']['item'] for clause in clauses for c in clause['candidates']
                   if c['operation']['op'] in QUESTIONS}
        paths=[dict(operations=[],supported=True,known=known,inherited=None,bindings=[],score=0.,review=review)]
        steps=[]
        last=None
        for clause in clauses:
            index=clause['record']
            span=tuple(clause['span'])
            if last!=index:
                for path in paths:
                    path['inherited']=None
                last=index
            variants,logged=[],[]
            for path in paths:
                options=self.options(records[index],clause,path,store,hints.get((index,span),{}),requested,known_items)
                logged.extend(options)
                if not options:
                    variants.append(dict(path,supported=False,inherited=None,
                                         bindings=[*path['bindings'],dict(unmatched=clause['text'])]))
                for option in options:
                    op=option['operation']
                    people={op.get('owner'),op.get('recipient')}-{None}
                    accepted=path['supported'] and option['supported']
                    variants.append(dict(operations=[*path['operations'],op],supported=accepted,
                                        known=path['known']|people if accepted else path['known'],
                                        inherited=op.get('owner') if op['op'] not in QUESTIONS else None,
                                        bindings=[*path['bindings'],option],score=path['score']+option['score'],
                                        review=review))
            steps.append(dict(record=index,span=span,tokens=clause['text'],suggestions=logged,
                              unresolved=[] if logged else clause['text']))
            distinct={}
            for item in sorted(variants,key=lambda p:(not p['supported'],-p['score'])):
                distinct.setdefault(g.encode(item['operations']),item)
            paths=list(distinct.values())[:BEAM]
        return paths,steps

    def interpret(self,text,store,state=(),statement=False,*,independent=None,collector=None):
        if self.mode=='A' and independent is None and collector is None:
            return self.baseline(text,store,state,statement)
        self.access_log=[]
        try:
            return self.interpret_scope(text,store,state,statement,independent or {},collector)
        finally:
            self.access_log=None

    def interpret_scope(self,text,store,state,statement,independent,collector):
        fault=None
        try:
            baseline,_=(collector or self.baseline)(text,store,state,statement)
        except Exception as exc:
            # Only the previous linguistic entry point is contained by this boundary.
            fault=dict(error=type(exc).__name__,detail=str(exc))
            baseline=dict(status='UNRESOLVED',reason='Linguistic collection failed.')
        try:
            records=self.language(text)
        except (ValueError,TypeError,RuntimeError,AttributeError,KeyError) as exc:
            records=[]
            fault=fault or dict(error=type(exc).__name__,detail=str(exc))
        receipt=dict(baseline=baseline,mode=self.mode,collection_error=fault,
                     hrl_calls=self.access_log,snapshot=None)
        available=bool(baseline.get('operations') or baseline.get('relation_candidates'))
        receipt['access']=self.request_access(text,state,available,independent)
        if (independent.get('objective') or not available) and (state or independent.get('objective')):
            receipt['snapshot']=self.snapshot(state,independent)
        relation=self.relation_trials(baseline,independent,receipt,state)
        if relation is not None:
            return relation
        receipt['polarity']=polarity(records)
        # Native executability, confidence and a single grammar match are not certificates.
        original=baseline.get('operations',[])
        alternatives=baseline.get('hypotheses',[])
        review=(baseline['status']!='EXECUTED' or bool(alternatives) or bool(fault) or
                bool(independent.get('objective')))
        if records and original:
            review=review or any(self.lexical_conflicts(op,set(),set()) for op in original)
        receipt['recovery_invocation']=dict(accessible=bool(records),requested=review,
                                             source='historical_and_residual_hypotheses')
        receipt['recovery_invocation']['neural_available']=self.head is not None and self.mode!='D'
        try:
            paths,steps=self.compose_candidates(records,store,state,baseline,review)
        except (ValueError,TypeError,RuntimeError,AttributeError,KeyError) as exc:
            receipt['revision_error']=dict(error=type(exc).__name__,detail=str(exc))
            paths,steps=[],[]
        receipt['proposals']=steps
        receipt['recovery_invocation']['neural_proposals']=sum(
            candidate['source']=='neural_revision' for clause in steps for candidate in clause['suggestions'])
        if self.mode=='D' and records:
            receipt['ablation']=self.ablated(records,baseline,store,state,statement)
        definitive_subject=independent.get('objective')
        entries={}
        for ops,source in ((original,'original'),*((x,'competing_original') for x in alternatives)):
            if ops and all(op['op'] in OI and op['op']!='edge' for op in ops):
                entries.setdefault(g.encode(ops),dict(operations=ops,source=source,supported=False,bindings=[]))
        for path in paths:
            ops=path['operations']
            if not ops or any(op['op'] not in OI or op['op']=='edge' for op in ops):
                continue
            key=g.encode(ops)
            old=entries.get(key,{})
            supports=path['supported'] and not receipt['polarity']
            if definitive_subject is not None:
                supports=supports and definitive_subject in ops
            entries[key]=dict(operations=ops,source=old.get('source','revisited'),
                              supported=supports,bindings=path['bindings'])
        trials=[]
        for candidate in list(entries.values())[:MAX_ATTEMPTS]:
            plan=self.try_native(candidate['operations'],state,statement)
            trials.append(dict(plan,source=candidate['source'],supported=candidate['supported'],
                               bindings=candidate['bindings']))
        # The parent agenda has a bounded four-choice 012R6 observation lane.
        receipt['cognition']=[self.explore(trials[i:i+3]) for i in range(0,len(trials),3)]
        receipt['attempts']=[compact(x) for x in trials]
        supported=[x for x in trials if x['supported']]
        selectable=[x for x in supported if answer(x.get('native',{})) is not None]
        if len(selectable)==len(supported)==1:
            chosen=selectable[0]
            changed=chosen['operations']!=original
            receipt['outcome']='verified' if changed else 'preserved'
            receipt['selection']=dict(source=chosen['source'],bindings=chosen['bindings'])
            if changed:
                receipt['feedback']=self.soft_binding(chosen['plan'])
            inherited_response=baseline if not changed else {}
            return dict(inherited_response,status='EXECUTED',operations=chosen['operations'],
                        plan=chosen['plan'],native=chosen['native'],residual=receipt),chosen['revised']
        if original and any(op['op'] in GROUND_ONLY for op in original):
            # That typed objective is preserved as an unresolved evidence request.
            receipt['outcome']='unsupported'
            return dict(baseline,residual=receipt),state
        usable=[x for x in trials if answer(x.get('native',{})) is not None]
        route_uncertain=(baseline['status']!='EXECUTED' and
                         baseline.get('type') in ('temporal_options','competing','conditional','conditional_mutation'))
        contradiction=any(x.get('native',{}).get('reason')=='inventory underflow' for x in trials)
        receipt['outcome']='contradictory' if contradiction else 'plausible' if usable else 'unsupported'
        if route_uncertain and not usable:
            return dict(baseline,residual=receipt),state
        if usable and not receipt['polarity'] and all(
                all(op['op'] in QUESTIONS for op in trial['operations']) for trial in usable):
            return dict(status='UNRESOLVED',type='competing' if len(usable)>1 else 'conditional',
                        operations=[],attempts=[compact(x) for x in usable],residual=receipt,
                        reason='The computed readings require clarification of the intended binding.'),state
        if baseline['status']!='EXECUTED':
            return dict(baseline,residual=receipt),state
        return dict(status='UNRESOLVED',operations=[],residual=receipt,
                    reason='The computed reading lacks independent support for the requested binding.'),state
