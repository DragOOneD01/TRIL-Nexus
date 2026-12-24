"""Grounded contrastive acquisition and native dispatch for NEXUS-088."""

import grammar085 as g
from native085 import ROOT,module
from quant086 import QUESTIONS
from reason087 import Reasoner,answer,polarity
from transforms088 import (PROGRAM,FRAGMENT,structure,proposals,bind,fragment_key,
                           accepted_programs,accepted_fragments,segment_alignments,match)


EVIDENCE_ONLY={'attribute_query','negated_init'}


class Runtime(Reasoner):
    def __init__(self, device):
        super().__init__(device)
        self.learned=None
        self.geometry=module('nexus088_native_cartography',ROOT/'NEXUS-083R2-B/cartography.py')

    def witness(self,codes):
        epi=self.native.parent.epistemic
        labels=[i%len(codes) for i in range(8)]
        public=dict(n=[.5]*3,b=[.5]*3,preds=labels,
                    wp=[[codes[i] for i in labels]]+[[epi.ABSTAIN]*8 for _ in range(3)],
                    cards=[dict(certified=True,accuracy=1.)]+[dict(certified=False,accuracy=.5) for _ in range(3)])
        compatible=epi.allowed(public,{0:1})
        return dict(compatible=sorted({labels[i] for i in compatible}),decision=epi.consensus(public,compatible),
                    posterior=epi.neural(self.engine.verifier,public,{0:1},self.rt.d))

    def directed_witness(self, operation, question):
        names=sorted({operation['source'],operation['destination'],*question})
        edge=[names.index(operation[k]) for k in ('source','destination')]
        qry=[names.index(x) for x in question]
        result,trace=self.native.execute(names,dict(edges=[edge],query=[*qry,1],complete=True))
        pair=tuple('AB'[edge[i]] for i in range(2))
        return dict(native=result,trace=trace,cartography_slot=self.native.slots([pair])[0])

    def teach(self,rows,base,induction,emit):
        all_records=self.native.observe([dict(text=t) for r in rows for t in (r['text'],r['canonical'])])
        for i,row in enumerate(rows):
            surface,canonical=all_records[2*i:2*i+2]
            ((lo,hi,punct),)=g.spans(surface['tokens'])
            if lo!=0:
                raise ValueError('Educational clause has an unexpected prefix')
            key,gaps,positions=structure(surface['tokens'][lo:hi],row['slots'],punct)
            variants=proposals(key[1],row['domain'])
            ops=[bind(p,row['values']) for p in variants]
            gold=row['grounded']
            canonical_native=None
            semantic_anchor=False
            if row['domain']=='edge':
                ((a,b,_),)=g.spans(canonical['tokens'])
                base_edges=g.lexical_candidates(canonical,a,b,'relation',base,self.native.similarity)
                canonical_edge=[dict(op='edge',source=canonical['tokens'][x['endpoints'][0]].casefold(),
                                     destination=canonical['tokens'][x['endpoints'][1]].casefold()) for x in base_edges]
                semantic_anchor=canonical_edge==[gold]
                canonical_native=self.directed_witness(gold,row['query'])
                semantic_anchor=semantic_anchor and canonical_native['native']==row['outcome']
            elif gold['op'] not in EVIDENCE_ONLY:
                exact,_=self.exact([canonical],base,row.get('context',[]),True)
                if exact:
                    canonical_native=exact.get('native')
                    semantic_anchor=(exact.get('operations')==[gold] and
                                     answer(canonical_native or {})==row['outcome'])
            else:
                # These typed annotations can identify the objective/polarity.
                # Neither annotation is an executable native witness.
                semantic_anchor=row['evidence']=='typed_annotation_only'
            codes,receipts=[],[]
            epi=self.native.parent.epistemic
            for operation in ops:
                native=None
                negative=operation['op'] in EVIDENCE_ONLY
                if row['domain']=='edge':
                    candidate=self.directed_witness(operation,row['query'])
                    native=dict(native=candidate['native'],trace=candidate['trace'],
                                geometry=self.geometry.compare_delta(canonical_native['cartography_slot'],
                                                                    candidate['cartography_slot']))
                    correct=candidate['native']==row['outcome']
                elif not negative:
                    native=self.try_native([operation],row.get('context',[]),True)
                    if 'plan' in native:
                        native['native']=self.run_plan(native['plan'])
                    obtained=native.get('native',{})
                    correct=(answer(obtained)==row['outcome'] and canonical_native is not None
                             and obtained.get('snapshots')==canonical_native.get('snapshots'))
                    if correct and operation==gold:
                        canonical_edges=canonical_native['steps'][0]['native_binding']['graph']
                        candidate_edges=obtained['steps'][0]['native_binding']['graph']
                        native['binding_geometry']=self.geometry.compare_delta(
                            self.native.slots([tuple(edge) for edge in canonical_edges]),
                            self.native.slots([tuple(edge) for edge in candidate_edges]))
                else:
                    correct=semantic_anchor and gold['op'] in EVIDENCE_ONLY
                code=0 if operation!=gold else 1 if semantic_anchor and correct else epi.ABSTAIN
                codes.append(code)
                receipts.append(dict(operation=operation,typed_match=operation==gold,native=native,
                                     evidence_only=negative,verification_code=code))
            verification=self.witness(codes)
            pick=verification['decision']
            accepted=pick in range(len(variants)) and codes[pick]==1
            program=variants[pick] if accepted else None
            ctx=self.native.context(surface,lo,hi)
            program_cue=[g.encode(key)]
            induction.add(PROGRAM,program_cue,row,program,ctx,accepted=accepted,
                          survivors=[variants[k] for k in verification['compatible']])
            if accepted:
                for position,fragment in enumerate(gaps):
                    induction.add(FRAGMENT,[g.encode(fragment_key(key,program,position,fragment))],row,True,ctx)
            learned=induction.store.retrieve(PROGRAM,program_cue)
            emit('EDUCATION',dict(id=row['id'],text=row['text'],canonical=row['canonical'],grounded=gold,
                                  candidates=receipts,verification=verification,record=learned,
                                  academy_geometry=self.geometry.compare_delta(surface['pooled_control'],
                                                                                canonical['pooled_control']),
                                  status=('PASS' if accepted and gold['op'] not in EVIDENCE_ONLY else
                                          'UNRESOLVED')))

    def interpret(self,text,store,state=(),statement=False):
        if self.learned is None:
            return super().interpret(text,store,state,statement)
        try:
            records=self.language(text)
        except ValueError:
            return super().interpret(text,store,state,statement)
        if not polarity(records):
            exact,revised=self.exact(records,store,state,statement)
            if exact and exact['status']=='EXECUTED':
                return exact,revised
        trace=segment_alignments(records,self.learned,store,state)
        if not any('program_key' in cand for span in trace for cand in span['candidates']):
            return super().interpret(text,store,state,statement)
        if any(len(span['candidates'])!=1 for span in trace):
            original,revised=super().interpret(text,store,state,statement)
            original['transformations']=trace
            supported=[span['candidates'][0]['operation'] for span in trace if len(span['candidates'])==1]
            if (original['status']!='EXECUTED' and supported and not polarity(records)
                    and all(op['op'] not in EVIDENCE_ONLY|{'edge'} for op in supported)):
                attempt=self.try_native(supported,state,statement)
                cognitive=self.explore([attempt])
                if answer(attempt.get('native',{})) is not None:
                    original.update(type='conditional' if all(op['op'] in QUESTIONS for op in supported)
                                    else 'conditional_mutation',cognitive=cognitive,
                                    attempts=[{k:v for k,v in attempt.items() if k!='revised'}],
                                    reason='This reading uses only the supported clauses. Other content is unresolved.')
            return original,revised
        ops=[span['candidates'][0]['operation'] for span in trace]
        if any(op['op']=='edge' for op in ops):
            return dict(status='UNRESOLVED',type='route_objective',reason='Checking the directed relation.',
                        transformations=trace),state
        if any(op['op'] in EVIDENCE_ONLY for op in ops):
            op=next(op for op in ops if op['op'] in EVIDENCE_ONLY)
            if op['op']=='attribute_query':
                known=any(f['owner']==op['owner'] and f['item']==op['item'] and f.get('attribute')
                          for f in state)
                reason=(f"The question asks for {op['property']} of {op['owner']}'s {op['item']}. "
                        + ('The native property objective is unavailable for this evidence.' if known else
                           'I have no verified evidence for that property.'))
                kind='native_capability_limit' if known else 'missing_property_evidence'
            else:
                reason='The negative inventory claim is understood. No native negative-inventory update is available.'
                kind='native_capability_limit'
            return dict(status='UNRESOLVED',operations=ops,reason=reason,type=kind,
                        issues=[dict(kind=kind,detail=reason)],transformations=trace),state
        if polarity(records):
            return super().interpret(text,store,state,statement)
        attempt=self.try_native(ops,state,statement)
        cognitive=self.explore([attempt])
        diagnostic=dict(operations=ops,transformations=trace,cognitive=cognitive)
        if 'native' in attempt:
            run=attempt['native']
            return dict(diagnostic,status=run['status'],plan=attempt['plan'],native=run),(
                attempt['revised'] if run['status']=='EXECUTED' else state)
        issues=[attempt.get('issue',dict(kind='native_uncertainty'))]
        return dict(diagnostic,status='UNRESOLVED',issues=issues,
                    reason=issues[0].get('detail','The transformed objective is unresolved.')),state

    def relational(self,text,store):
        if self.learned is None:
            return super().relational(text,store)
        try:
            record=self.native.observe([dict(text=text)])[0]
        except ValueError:
            return super().relational(text,store)
        if polarity([record]):
            return None
        rules=accepted_programs(self.learned)
        fragments=accepted_fragments(self.learned)
        tokens=record['tokens']
        edges,queries,coverage,transformations,unread=[],[],[],[],[]
        for lo,hi,punctuation in g.spans(tokens):
            scope=store.licensed('coverage',g.words(tokens[lo:hi]))
            if scope is not None:
                coverage.append(scope['binding_constraint'])
                continue
            choices=match(tokens[lo:hi],lo,punctuation,store,rules,fragments)
            learned=[x for x in choices if x['operation']['op']=='edge']
            if len(learned)==1 and punctuation!='?':
                roles=learned[0]['arguments']
                edges.append([roles[x]['span'][0] for x in ('source','destination')])
                transformations.extend(learned)
                continue
            base=g.lexical_candidates(record,lo,hi,'objective' if punctuation=='?' else 'relation',
                                      store,self.native.similarity)
            if len(base)!=1:
                unread.append([lo,hi])
                continue
            selected=base[0]
            if punctuation=='?':
                queries.append([*selected['endpoints'],selected['limit']['binding_constraint']])
            else:
                edges.append(selected['endpoints'])
        if not transformations:
            return super().relational(text,store)
        if unread or not 1<=len(edges)<=3 or len(queries)!=1:
            return None
        candidate=dict(edges=edges,query=queries[0],complete=bool(coverage) and all(coverage))
        native,trace=self.native.execute(tokens,candidate)
        return dict(native=native,trace=trace,transformations=transformations,tokens=tokens,
                    candidates=[candidate],selected=0,retrieval=dict(unread=unread,scope=coverage))
