"""Frozen semantic cue addressing over the original 010 index and 078 memory."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'NEXUS-078'),str(ROOT)]

import torch
from torch.nn import functional as F
import native as parent
import nexus010 as memory
import nexus012r6 as epistemic
import nexus015ir3 as ir3
import nexus021r1 as hrl
import nexus076r2 as reconsider

PORTS = parent.PORTS
THRESHOLD = (.64,.12)
CATALOG = (
    ('associative_recall',('utterance',),'retrieved'),
    ('authorize',('retrieved',),'eligible'),
    ('resolve',('eligible',),'binding'),
    ('apply',('binding',),'outcome'),
)


class AddressIndex:
    """Associative keys from frozen activations. Acquired records retain their IDs."""
    def __init__(self, engine, journal):
        self.engine = engine
        self.entries = defaultdict(list)
        for record in journal.active():
            graph = dict(record.graph)
            values = dict(record.typed)
            if set(graph)!={'scope','expression'} or values.get('status')!='verified':
                continue
            if (record.id!=ir3.ident(graph['scope'],graph['expression']) or
                    record.key!=ir3.bipolar(record.id) or values.get('port') not in PORTS):
                raise ValueError('Semantic journal identity mismatch')
            self.entries[graph['expression']].append(record)
        self.records = {}
        for expression,records in self.entries.items():
            cues,_ = self.encode(expression)
            if len(cues)!=1:
                continue
            cue = tuple(cues[0])
            group = self.records.setdefault(cue,[])
            group.extend(records)
        declarations = [
            memory.Record(f'cue-{idx}',1,cue,tuple(('memory',row.id) for row in records),
                          (('kind','academy-sketch'),))
            for idx,(cue,records) in enumerate(self.records.items())
        ]
        self.index = memory.Index(declarations) if len(declarations)>=2 else None

    @torch.no_grad()
    def encode(self,utterance):
        context = self.engine.academy
        model = context.model
        captured = {}
        handles = []
        try:
            for name in ('word_emb','pref_emb','suff_emb'):
                def capture(_m,_args,out,name=name):
                    captured[name]=out[0]
                handles.append(getattr(model,name).register_forward_hook(capture))
            tokens, hidden, _ = context.encode([utterance])
        finally:
            for handle in handles:
                handle.remove()
        lexical = sum(F.normalize(captured[name],dim=-1)*w for name,w in
                      [('word_emb',1.),('pref_emb',.5),('suff_emb',.5)])
        # Fixed feature slices, no trained projections or comparisons to spellings.
        if memory.D!=128 or lexical.shape[-1]<96 or hidden.shape[-1]<32:
            raise ValueError('Academy/010 cue shape incompatible')
        sketch = torch.cat((lexical[:,:96],hidden[0,:,:32]),dim=-1)
        return torch.where(sketch>=0,1,-1).cpu().tolist(),tokens[0]

    def retrieve(self,utterance,*,perturb=False):
        if not self.records:
            return [],dict(reason='No committed cues',positions=0)
        try:
            cues,tokens = self.encode(utterance)
        except ValueError as exc:
            return [],dict(reason=str(exc),positions=0)
        if self.index is None:
            return [],dict(reason='Original 010 rank needs at least two records',positions=len(cues))
        ranks = self.index.rank(cues)
        candidates,traces = [],[]
        for position,(cue,rank) in enumerate(zip(cues,ranks)):
            selected = self.index.choose(cue,rank,THRESHOLD)
            traces.append(dict(position=position,score=rank[1],margin=rank[2],
                               best=self.index.records[rank[0]].id,admitted=selected.id if selected else None))
            if selected:
                candidates.append((position,selected))
        clean = [record.id for _,record in candidates]
        if perturb and candidates:
            position,original = candidates[0]
            alternatives = [record for record in self.index.records if record.id!=original.id]
            candidates[0] = (position,alternatives[0])
        return candidates,dict(tokens=tokens,positions=len(cues),rank=traces,original_candidates=clean,
                               candidates=[r.id for _,r in candidates],perturbed=perturb and bool(candidates),
                               threshold=THRESHOLD,feature_digest=ir3.ident('academy-010',json.dumps(cues)))

    def authorized(self,candidates,scope):
        meanings = self.meanings(candidates)
        if scope is not None:
            meanings = [record for record in meanings if dict(record.graph)['scope']==scope]
        return meanings

    def meanings(self,candidates):
        if len(candidates)!=1:
            return []
        rows = self.records[candidates[0][1].key]
        # An associative collision must not alias identities into one mapping.
        if len({dict(record.graph)['expression'] for record in rows})!=1:
            return []
        return rows


class Addressing:
    def __init__(self,engine,journal):
        self.engine = engine
        self.index = AddressIndex(engine,journal)

    def verify_action(self, request, port, feedback):
        if feedback is None:
            pair,trace = self.engine.predict(request['id'],[(tuple(map(tuple,request['scene'])),request['start'])])
            value = pair[0][PORTS.index(port)]
            return self.engine.rt.r9.SYMBOLS[value] if value!=epistemic.ABSTAIN else None,trace
        rt = self.engine.rt
        typed = self.engine.route_input(request['id'],tuple(map(tuple,request['scene'])),request['start'],port,1)
        row = rt.r9.r6.Input(request['id'],typed.graph,typed.start,'forward',2,'base')
        symbols = {symbol:symbol for edge in typed.graph for symbol in edge}
        result,trace = reconsider.feedback_route(rt,row,typed,symbols,None,feedback)
        return result,trace

    def investigate(self, request, records, query, feedback):
        """Compare existing memories against public, independently observed consequences."""
        if {dict(record.typed)['port'] for record in records}!=set(PORTS) or not request.get('cards'):
            return None,[]
        if feedback is None:
            scenes = [(tuple(map(tuple,card['scene'])),card['start']) for card in request['cards']]
            predictions,trace = self.engine.predict(request['id'],scenes)
        else:
            predictions,trace = [],[]
            for card in request['cards']:
                options = []
                for action in PORTS:
                    chosen,detail = self.verify_action(dict(card,id=request['id']),action,feedback)
                    options.append(self.engine.rt.r9.IDX[chosen] if chosen is not None else epistemic.ABSTAIN)
                    trace.append(dict(port=action,native=detail))
                predictions.append(options)
        public = dict(id=request['id'],scope='investigation:'+request['id'],cards=request['cards'])
        port,events,observations = self.engine.investigate(public,predictions,query,.5)
        return port,dict(native_predictions=trace,epistemic_events=events,observations=observations)

    def apply(self,request,*,query=None,verify=True,feedback=None,corrupt=False):
        if set(request)-{'id','utterance','scope','scene','start','cards'}:
            raise ValueError('Raw addressing does not accept a key, span or grading field')
        state = {'utterance':request['utterance']}
        events = []
        calls = 0
        scope = request.get('scope')
        for step in range(len(CATALOG)):
            ready,ids,target,edges,size = hrl.graph(CATALOG,state,set(),'outcome',79001+step)
            if not ready:
                break
            paths,count = self.engine.core.composer.paths(edges,[ids[row[0]] for row in ready],target,size,request['id'])
            calls += count
            possible = [(path['distance'],idx) for idx,path in enumerate(paths) if 0<path['distance']<16]
            if not possible:
                break
            name,_,out = ready[min(possible)[1]]
            event = dict(operation=name,native_paths=paths)
            events.append(event)
            if name=='associative_recall':
                state[out],event['associative'] = self.index.retrieve(request['utterance'],perturb=corrupt)
            elif name=='authorize':
                state[out] = self.index.authorized(state['retrieved'],scope)
                if verify and corrupt:
                    # Reject an altered proposal using the intact associative
                    # evidence. Replay the original native index under HRL.
                    proposals, detail = self.index.retrieve(request['utterance'])
                    checked = self.index.authorized(proposals,scope)
                    if [row.id for row in checked]!=[row.id for row in state[out]]:
                        event['conflict'] = 'Proposed memory conflicts with original associative evidence'
                        event['recovery']=detail
                        state[out]=checked
                event['records'] = [dict(id=row.id,revision=row.revision,scope=dict(row.graph)['scope'],
                                         provenance=dict(row.typed).get('episode')) for row in state[out]]
            elif name=='resolve':
                ports = {dict(row.typed)['port'] for row in state['eligible']}
                if len(ports)==1:
                    state[out] = next(iter(ports))
                elif verify and len(ports)>1:
                    state[out],event['investigation'] = self.investigate(request,state['eligible'],query,feedback)
                else:
                    state[out] = None
                if len(state.get('retrieved',[]))>1:
                    event['gap'] = 'No validated order/binding for multiple expression cues'
            else:
                port = state['binding']
                if port is None:
                    state[out] = None
                else:
                    state[out],event['execution'] = self.verify_action(request,port,feedback)
        return dict(utterance=request['utterance'],value=state.get('outcome'),binding=state.get('binding'),
                    controller_calls=calls,trace=events)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--device',required=True)
    parser.add_argument('--journal',type=Path,required=True)
    parser.add_argument('--empty',type=Path,required=True)
    parser.add_argument('--public',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    engine = parent.Engine(args.device)
    requests = json.loads(args.public.read_text(encoding='utf-8'))
    recalled = Addressing(engine,memory.Journal.restore(args.journal))
    empty = Addressing(engine,memory.Journal.restore(args.empty))
    results = [dict(id=request['id'],committed=recalled.apply(request),empty=empty.apply(request)) for request in requests]
    with args.out.open('x',encoding='utf-8') as fp:
        json.dump(dict(pid=__import__('os').getpid(),integrity=engine.integrity(),results=results),fp,indent=2)


if __name__=='__main__':
    main()

