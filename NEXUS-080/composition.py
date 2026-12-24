"""Native bounded composition over acquired action effects. No evaluator import."""
from dataclasses import asdict
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'NEXUS-079'),str(ROOT/'NEXUS-078'),str(ROOT)]
import address as previous
from address import parent, memory
import nexus076r2 as reconsider
import nexus021r1 as hrl
import nexus071r4_relational_grounder as academy_schema

RAW_CATALOG = (
    ('address_occurrences', ('utterance',), 'occurrences'),
    ('read_academy_relations', ('utterance',), 'relational_evidence'),
    ('check_relation_contract', ('occurrences', 'relational_evidence'), 'decision'),
)


class Planner:
    def __init__(self, engine, journal):
        self.engine=engine
        self.journal=journal
        self.rt=engine.rt
        self.maps={}
        self.feedback_maps={}

    def declared_actions(self,case,journal):
        result={}
        for name,cue in case['operations'].items():
            record=self.engine.recall(journal,cue['scope'],cue['expression'])
            if record:
                result[name]=record['port']
        return result

    def effects(self,case,binding=True):
        key=(case['scene_id'],binding)
        if key in self.maps:
            return self.maps[key]
        rt=self.rt
        r=rt.r9
        scene=tuple(map(tuple,case['scene']))
        nodes=sorted({n for _,a,b in scene for n in (a,b)}|set(case['initial'].values()))
        if binding:
            rows,trace=self.engine.predict(case['scene_id'],[(scene,node) for node in nodes])
        else:
            inputs=[self.engine.route_input(case['id'],scene,node,port) for node in nodes for port in parent.PORTS]
            proposals,_=r.initial(rt.models['core'],inputs,'clean',rt.a.seed,rt.d,rt.a.batch)
            rows=[tuple(p[-1] for p in proposals[i:i+2]) for i in range(0,len(proposals),2)]
            trace=[dict(initial=p,repair_disabled=True) for p in proposals]
        landscape=dict(states=nodes,trace=trace,edges={
            node:{port:r.SYMBOLS[value] for port,value in zip(parent.PORTS,answer)
                  if value!=parent.ABSTAIN and r.SYMBOLS[value] in nodes}
            for node,answer in zip(nodes,rows)})
        self.maps[key]=landscape
        return landscape

    def step_effect(self,case,start,port,feedback):
        if feedback is None:
            return None
        key=(case['scene_id'],start,port,feedback)
        if key not in self.feedback_maps:
            rt=self.rt
            scene=tuple(map(tuple,case['scene']))
            typed=self.engine.route_input(case['id'],scene,start,port,1)
            if not typed.graph:
                return None
            graph=rt.r9.r6.Input(case['id'],typed.graph,start,'forward',2,'base')
            symbols={x:x for edge in typed.graph for x in edge}
            self.feedback_maps[key]=reconsider.feedback_route(rt,graph,typed,symbols,None,feedback)
        return self.feedback_maps[key]

    def plan(self,case,*,binding=True,composition=True,empty=False,feedback=None,corrupt=None):
        expected={'id','scene_id','scene','operations','initial','objective','budget'}
        if set(case)!=expected:
            raise ValueError('Planner received private or malformed world fields')
        journal=memory.Journal() if empty else self.journal
        actions=self.declared_actions(case,journal)
        trace=dict(memory_calls=len(case['operations']),operations=actions,frontier=[],recurrent=[],
                   controller_calls=0,frontier_steps=0)
        if corrupt=='association' and len(actions)==2:
            a,b=actions
            actions=dict(actions)
            actions[a],actions[b]=actions[b],actions[a]
            trace['perturbed_operations']=actions
        goal=case['objective']['state']
        entity=case['objective']['entity']
        if not actions or goal is None or entity not in case['initial']:
            return [],dict(trace,reason='missing action, goal, or authorized argument')
        public=self.effects(case,binding)
        nodes,landscape=public['states'],public['edges']
        if goal not in nodes:
            return [],dict(trace,reason='target unavailable in public action landscape')
        # Landscape contains only native-predicted primitive effects. No
        # requested goal labels or evaluator paths are encoded in its edges.
        edges=tuple(sorted({(node,y) for node,links in landscape.items() for port,y in links.items()
                            if port in actions.values() and node!=y}))
        start=case['initial'][entity]
        state=start
        program=[]
        for i in range(case['budget'] if composition else 1):
            if state==goal and program:
                break
            choices=[(name,landscape[state][port]) for name,port in actions.items()
                     if port in landscape[state] and landscape[state][port]!=state]
            if not choices:
                break
            if feedback is not None:
                amended=[]
                for name,previous_state in choices:
                    step=self.step_effect(case,state,actions[name],feedback)
                    if step:
                        y,diagnostic=step
                        trace['recurrent'].append(dict(operation=name,before=state,predicted=previous_state,
                                                       recurrent=y,**diagnostic))
                        if y in nodes and y!=state:
                            amended.append((name,y))
                choices=amended
                if not choices:
                    break
            if composition:
                size=next(n for n in (6,8,12,16) if n>=len(nodes))
                predictions,calls=self.engine.core.composer.paths(edges,[y for _,y in choices],goal,size,case['id'])
                trace['controller_calls']+=calls
                trace['frontier_steps']+=sum(p['steps'] for p in predictions)
                options=[(0 if y==goal and p['distance']==0 else p['distance'],idx)
                         for idx,((_,y),p) in enumerate(zip(choices,predictions)) if 0<=p['distance']<16]
                trace['frontier'].append(dict(state=state,options=choices,predictions=predictions,edges=edges))
                options.sort()
                if not options or len(options)>1 and options[0][0]==options[1][0]:
                    return [],dict(trace,reason='no uniquely supported native continuation',partial=program)
                index=options[0][1]
            else:
                index=0  # one-primitive, declared-order comparison, no planner
            name,after=choices[index]
            program.append(dict(operation=name,entity=entity,occurrence=i+1,before=state,after=after))
            state=after
        if composition and state!=goal:
            return [],dict(trace,reason='unresolved goal within native budget',partial=program)
        return program,trace

    def raw_candidates(self,addresser,utterance):
        candidates,receipt=addresser.index.retrieve(utterance)
        occurrences=[]
        for position,candidate in candidates:
            records=addresser.index.records[candidate.key]
            occurrences.append(dict(position=position,cue=candidate.id,variants=[
                dict(record=row.id,identity=dict(row.graph)['expression'],scope=dict(row.graph)['scope'],
                     revision=row.revision,episode=dict(row.typed).get('episode')) for row in records]))
        # Multiple candidates are preserved as cognitive evidence. No
        # precedence or argument relation is invented from position/order.
        return occurrences,receipt

    def examine_raw(self, addresser, request):
        state = {'utterance': request['utterance']}
        events = []
        calls = 0
        reason = 'Native contract selection unresolved'
        for step in range(len(RAW_CATALOG)):
            ready,ids,target,edges,size = hrl.graph(
                RAW_CATALOG,state,set(),'decision',80043+step)
            if not ready:
                break
            paths, count = self.engine.core.composer.paths(
                edges,[ids[row[0]] for row in ready],target,size,request['id'])
            calls += count
            viable = [(path['distance'],idx) for idx,path in enumerate(paths)
                      if 0 < path['distance'] < 16]
            if not viable:
                break
            name,_,out = ready[min(viable)[1]]
            event = dict(capability=name,ready=[row[0] for row in ready],native_distances=paths)
            events.append(event)
            if name=='address_occurrences':
                state[out],event['associative_evidence'] = self.raw_candidates(addresser,state['utterance'])
            elif name=='read_academy_relations':
                graph = self.engine.academy.interface.ground_document([state['utterance']])
                state[out] = dict(tokens=graph.tokens,roles=graph.token_roles,
                                  edges=[asdict(edge) for edge in graph.edges])
                event['academy'] = state[out]
            else:
                # The historical schema includes temporal attachment, but it
                # exposes no verified occurrence-to-occurrence order contract.
                # Preserve all hypotheses and leave the program unresolved.
                reason = 'No validated precedence and argument binding contract for acquired occurrences'
                event.update(status='UNRESOLVED',available_relations=list(academy_schema.REL_TYPES))
                state[out] = None
        return dict(id=request['id'],utterance=state['utterance'],occurrences=state.get('occurrences',[]),
                    academy=state.get('relational_evidence'),events=events,controller_calls=calls,
                    status='UNRESOLVED',reason=reason)

