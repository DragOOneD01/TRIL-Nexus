"""Adapters to existing 010 knowledge, 019R1 slots and Frontier execution."""

import os
from hashlib import sha256

import grammar085 as g
from native085 import ROOT
from native_bridge import execute as inject
import alignment
from quant086 import Unresolved,plan_for
from runtime088 import Runtime as Parent
from transforms088 import segment_alignments


R88=ROOT/'NEXUS-088/runs/1797871399427487700'
R1=ROOT/'NEXUS-086R1/runs/1797858871160117600'
BASE='1511c45a0714a497bfc3854812216c5ddbe3ffed4c333f643dce7a0a874e7c82'
TRANSFORMS='5a0dd2bb20b4cf7fe7fbb97c53e91d3d35328e349447f0c194599350b156b761'


def memory_store(runtime,path,expected):
    if sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError(f'Protected journal mismatch at {path}')
    memory=runtime.native.parent.memory
    return g.Store(runtime.engine,memory,memory.Journal.restore(path))


class Bridge(Parent):
    def __init__(self,device):
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
        super().__init__(device)
        self.base=memory_store(self,R1/'operations.jsonl',BASE)
        self.transform=memory_store(self,R88/'transformations.jsonl',TRANSFORMS)
        self.route_cache={}
        self.feedback_routes={}

    def teachers(self,refs):
        targets,addresses=[],[]
        for i,row in enumerate(refs):
            ids={n['id']:n['position'] for n in row['nodes']}
            names=sorted({row['tokens'][ids[key]].casefold() for kind,a,b in row['edges']
                          if kind=='route' for key in (a,b)})
            aliases={name:chr(65+pos) for pos,name in enumerate(names)}
            for kind,a,b in row['edges']:
                if kind=='route':
                    targets.append((i,ids[a],ids[b]))
                    addresses.append((aliases[row['tokens'][ids[a]].casefold()],
                                      aliases[row['tokens'][ids[b]].casefold()]))
        if not targets:
            return []
        vectors=self.native.slots(addresses).to(self.rt.d).detach()
        return [(*meta,vec) for meta,vec in zip(targets,vectors,strict=True)]

    def correct(self,record,graph):
        """A separate evidence arm. It never uses an examination graph or answer."""
        tokens=record['tokens']
        support=[]
        for lo,hi,mark in g.spans(tokens):
            if mark=='?':
                continue
            found=g.lexical_candidates(record,lo,hi,'relation',self.base,self.native.similarity)
            if len(found)==1 and not any(
                word.casefold() in {'not','no','never','cannot','without','lacks'} or word.casefold().endswith("n't")
                for word in tokens[lo:hi]
            ):
                support.append(dict(span=[lo,hi],endpoints=found[0]['endpoints'],
                                    provenance=found[0]['cue'],source='085 verified grammar'))
        for clause in segment_alignments([record],self.transform,self.base,()):
            choices=[c for c in clause['candidates'] if c['operation']['op']=='edge' and 'program_key' in c]
            if len(choices)==1:
                choice=choices[0]
                bound=choice['arguments']
                span=clause['span']
                if not any(witness['span']==span for witness in support):
                    support.append(dict(span=span,endpoints=[bound[role]['span'][0]
                                                            for role in ('source','destination')],
                                        provenance=choice['provenance'],source='088 verified transformation'))
        if not support:
            return graph,dict(status='NO_INDEPENDENT_MATCH',received=[])
        edges=[e.copy() for e in graph['edges']]
        nodes={i:kind for i,kind in graph['nodes']}
        promoted=[]
        for witness in support:
            a,b=witness['endpoints']
            lo,hi=witness['span']
            # This certified clause supports directed-relation occurrences only.
            if any(k!='route' and (lo<=u<hi or lo<=v<hi) for k,u,v in edges):
                continue
            if any(n not in ('entity',None) for n in (nodes.get(a),nodes.get(b))):
                continue
            old=[e for e in edges if e[0]=='route' and lo<=e[1]<hi and lo<=e[2]<hi]
            # Conflicting cross-clause assignments cannot be silently removed.
            if any(k=='route' and (lo<=u<hi)!=(lo<=v<hi) for k,u,v in edges):
                continue
            for edge in old:
                edges.remove(edge)
            edges.append(['route',a,b])
            nodes[a]=nodes[b]='entity'
            promoted.append(witness)
        if not promoted:
            return graph,dict(status='EVIDENCE_CONFLICT',received=support)
        rejected=[x for x in graph.get('rejected',[]) if not (
            x['edge'][0]=='route' and any(all(w['span'][0]<=i<w['span'][1] for i in x['edge'][1:])
                                          for w in promoted))]
        result=dict(nodes=sorted([i,k] for i,k in nodes.items()),edges=sorted(edges),rejected=rejected)
        return result,dict(status='REVISED' if result!=graph else 'CORROBORATED',received=promoted)

    def inventory(self,tokens, graph, feedback=False):
        edges=graph['edges']
        owners={}
        attrs={}
        amounts={}
        slots={'owns':owners,'contains':owners,'attribute':attrs,'quantity':amounts}
        for kind,a,b in edges:
            if kind not in slots or b in slots[kind]:
                return dict(status='UNRESOLVED',reason='Unsupported or competing inventory bindings')
            slots[kind][b]=a
        expected_items={p for p,kind in graph['nodes'] if kind=='item'}
        if not owners or set(owners)!=set(attrs) or set(attrs)!=set(amounts) or set(owners)!=expected_items:
            return dict(status='UNRESOLVED',reason='Inventory coverage or an owner is missing')
        try:
            facts=[dict(op='init',owner=tokens[e].casefold(),item=tokens[obj].casefold(),
                        attribute=tokens[attrs[obj]].casefold(),quantity=int(tokens[amounts[obj]]))
                   for obj,e in owners.items()]
        except ValueError:
            return dict(status='UNRESOLVED',reason='Quantity has no supported literal representation')
        facts.sort(key=lambda t:(t['owner'],t['attribute'],t['item']))
        try:
            # Typed serialization only. The existing VM evaluates the objective.
            initial,_=plan_for(facts,statement=True)
            initial['query']['targets']=list(range(len(initial['groups'])))
            native=self.run_plan(initial)
        except Unresolved as exc:
            return dict(status='UNRESOLVED',reason=str(exc))
        if native['status']!='EXECUTED':
            return dict(status='UNRESOLVED',trace=native)
        groups=initial['groups']
        results=[[g0['entity'],g0['attribute'],g0['item'],n]
                 for g0,n in zip(groups,native['snapshots'][-1],strict=True)]
        return dict(status='EXECUTED',behavior=dict(kind='inventory',inventory=results,total=native['answer']),
                    plan=initial,trace=native,soft_feedback=self.soft_binding(initial) if feedback else None)

    def route_feedback(self,names,edges,results):
        labels=tuple(chr(65+i) for i in range(len(names)))
        pairs=tuple((labels[a],labels[b]) for a,b in edges)
        r=self.rt.r9
        out=[]
        for result in results:
            if result.get('distance')!=2:
                continue
            start=labels[names.index(result['source'])]
            goal=labels[names.index(result['destination'])]
            key=(pairs,start,goal)
            if key not in self.feedback_routes:
                g0=r.r6.Input('089-correction',pairs,start,'forward',2,'base')
                typed=r.Input('089-correction',tuple(('R',a,b) for a,b in pairs),pairs,start,
                              (('R','forward'),),start,'mixed',r.N,'base')
                try:
                    value,receipt=self.native.parent.reconsider.feedback_route(
                        self.rt,g0,typed,{s:s for s in labels},None,True)
                    self.feedback_routes[key]=dict(selected=value,expected=goal,matches=value==goal,trace=receipt)
                except (RuntimeError,ValueError) as exc:
                    self.feedback_routes[key]=dict(unresolved=str(exc),expected=goal)
            out.append(self.feedback_routes[key])
        return out

    def routes(self,tokens,graph,learned_slots=None,feedback=False):
        edges=graph['edges']
        if not 1<=len(edges)<=3 or any(k!='route' for k,_,_ in edges):
            return dict(status='UNRESOLVED',reason='Outside the native directed slot budget')
        names=sorted({tokens[p].casefold() for _,a,b in edges for p in (a,b)})
        if len(names)<2:
            return dict(status='UNRESOLVED',reason='No distinct native endpoint identities')
        canon=tuple(sorted((names.index(tokens[a].casefold()),names.index(tokens[b].casefold())) for _,a,b in edges))
        if len(set(canon))!=len(canon) or any(u==v for u,v in canon):
            return dict(status='UNRESOLVED',reason='Duplicate or reflexive typed edges')
        if learned_slots is None and canon in self.route_cache:
            cached=self.route_cache[canon]
        else:
            queries=((0,len(names)-1),(len(names)-1,0))
            cached=[]
            if learned_slots is None:
                for start,goal in queries:
                    c=dict(edges=canon,query=[start,goal,2],complete=True)
                    result,trace=self.native.execute(list(names),c)
                    cached.append(dict(start=start,goal=goal,result=result,trace=trace))
                self.route_cache[canon]=cached
            else:
                # This lane tests the learned 128-vector through the same 083R2 injection hook.
                order=sorted(range(len(edges)),key=lambda i:(names.index(tokens[edges[i][1]].casefold()),
                                                             names.index(tokens[edges[i][2]].casefold())))
                vectors=learned_slots[order]
                aliases=alignment.alias_map(names,range(len(names)))
                for start,goal in queries:
                    c=dict(edges=canon,query=[start,goal,2],complete=True)
                    result,trace=inject(self.rt,names,c,aliases,vectors)
                    cached.append(dict(start=start,goal=goal,result=result,trace=trace))
        results=[dict(source=names[item['start']],destination=names[item['goal']],**item['result'])
                 for item in cached]
        if any(x['status']=='UNRESOLVED' for x in results):
            return dict(status='UNRESOLVED',trace=cached)
        return dict(status='EXECUTED',behavior=dict(kind='route',results=results),trace=cached,
                    soft_feedback=self.route_feedback(names,canon,results) if feedback else None)

    def execute_graph(self,tokens,graph,learned_slots=None,feedback=False):
        if graph.get('rejected'):
            return dict(status='UNRESOLVED',reason='The predicted graph still has unresolved endpoint constraints')
        edges=graph['edges']
        if any(kind=='route' for kind,_,_ in edges):
            return self.routes(tokens,graph,learned_slots,feedback)
        if any(kind in ('transfer_source','transfer_destination') for kind,_,_ in edges):
            return dict(status='UNRESOLVED',reason='The transfer scene supplies no verified starting balances')
        if not edges:
            return dict(status='UNRESOLVED',reason='No executable typed relation')
        return self.inventory(tokens,graph,feedback)
