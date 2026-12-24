"""Frozen learner. This module has no evaluator imports or access to hidden mappings."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import torch
import nexus010 as memory
import nexus012r6 as epistemic
import nexus015ir3 as ir3
import nexus021r1 as hrl
import nexus075r3_core as trunk
import nexus076r2 as reconsider
import nexus076_e1 as academy
from nexus.checkpoint import file_hash

CATALOG = (
    ('recall', ('request',), 'record'),
    ('predict', ('scene', 'actions'), 'predictions'),
    ('investigate', ('predictions', 'record'), 'consensus'),
    ('trial', ('consensus',), 'checked'),
    ('commit', ('checked',), 'result'),
)
PORTS = ('R','S')
ABSTAIN = epistemic.ABSTAIN


class Engine:
    def __init__(self,device):
        self.core = trunk.Nexus075R3Core(device=device)
        if self.core.device_str != device:
            raise RuntimeError(f'Requested device unavailable: {device}')
        reconsider.restore_formal_memory(self.core)
        self.rt = self.core.rt
        self.academy = academy.Context(self.rt.d)
        path = ROOT/'runs/NEXUS-012R6/premise_verifier.pt'
        digest = file_hash(path)
        if digest!='d6d69f2f26d45cceb2692d1f224efc69de5efac8708ca4ce86fd259e2f6798b5':
            raise ValueError('012R6 checkpoint hash mismatch')
        self.rt.paths[str(path)] = digest
        self.rt.paths[str(academy.ACADEMY)] = academy.ACADEMY_SHA
        self.verifier = epistemic.PremiseVerifier().to(self.rt.d)
        self.verifier.load_state_dict(torch.load(path,weights_only=True,map_location=self.rt.d)['model'])
        self.verifier.eval().requires_grad_(False)
        self.hash_model = trunk.parent.base021.modelhash
        self.extra_before = [self.hash_model(model) for model in (self.academy.model,self.verifier)]

    def route_input(self, request, scene, start, port, hops=2):
        r = self.rt.r9
        return r.Input(request,scene,tuple((a,b) for rel,a,b in scene if rel==port),start,
                       ((port,'forward'),)*hops,start,'mixed',r.N,'base')

    def predict(self,request,scenes):
        inputs = [self.route_input(request,scene,start,port) for scene,start in scenes for port in PORTS]
        r = self.rt.r9
        m = self.rt.models
        initial,_ = r.initial(m['core'],inputs,'clean',self.rt.a.seed,self.rt.d,self.rt.a.batch)
        checked = r.repair(m['core'],m['verifier'],inputs,initial,'top4',2,self.rt.vth,self.rt.d,self.rt.a.batch)
        outputs = []
        detail = []
        for i in range(0,len(inputs),2):
            pair = []
            for j in (i,i+1):
                q = inputs[j]
                step = q.start
                # Independent physical-edge consistency is a safety gate on native traces.
                valid = len(checked[j]['trace'])==2
                for symbol in checked[j]['trace']:
                    after = r.SYMBOLS[symbol]
                    valid &= (step,after) in q.graph
                    step = after
                pair.append(r.IDX[step] if valid else ABSTAIN)
                detail.append(dict(start=q.start,port=q.operations[0][0],initial=initial[j],verified=checked[j],valid=valid))
            outputs.append(pair)
        return outputs,detail

    def observe_academy(self,text):
        try:
            tokens, hidden, _ = self.academy.encode([text])
            return dict(tokens=tokens[0], context_hash=reconsider.hash_tensor(hidden[0]))
        except ValueError as exc:
            return dict(abstained=str(exc))

    @staticmethod
    def scope_key(scope,expression):
        return ir3.bipolar(ir3.ident(scope,expression))

    def recall(self,journal,scope,expression):
        if expression is None:
            return None
        key = self.scope_key(scope,expression)
        records = journal.active()
        row = memory.Index(records).exact_get(key) if len(records)>1 else (
            records[0] if records and records[0].key==key else None)
        if row is None:
            return None
        if row.id!=ir3.ident(scope,expression) or row.graph!=(('scope',scope),('expression',expression)):
            raise ValueError('Scoped expression identity mismatch')
        values = dict(row.typed)
        if values['port'] not in PORTS or values['status']!='verified':
            raise ValueError('Invalid semantic journal record')
        return values

    def investigate(self,public,predict,query,prior):
        """Use the native 012R6 scoring, compatibility, consensus and query policy."""
        # One uncertain bit selects between the two exposed primitive ports.
        # The other two bits are irrelevant duplicate worlds required by the
        # original checkpoint's fixed public feature shape.
        model = dict(n=[prior,.5,.5],b=[prior,.5,.5],
            preds=[i&1 for i in range(8)],
            wp=[[pair[i&1] for i in range(8)] for pair in predict],
            cards=[dict(certified=True,accuracy=1.) for _ in predict])
        observed = {}
        events = []
        journal = ir3.EvidenceMemory(memory)
        for step in range(5):
            compatible = epistemic.allowed(model,observed)
            weights = epistemic.neural(self.verifier,model,observed,self.rt.d)
            best = max(compatible,key=lambda i:weights[i]) if compatible else None
            event = dict(observed=dict(observed),compatible=compatible,posterior=weights,
                         provisional=None if best is None else PORTS[best&1])
            events.append(event)
            # Unvalidated primitive predictions may not establish uniqueness.
            certain = epistemic.consensus(model,compatible)
            if certain!=ABSTAIN and observed and all(ABSTAIN not in predict[i] for i in observed):
                event['decision'] = PORTS[certain]
                return PORTS[certain],events,observed
            if not compatible or step==4 or query is None:
                break
            masked = epistemic.normalized([weights[i] if i in compatible else 0. for i in range(8)])
            card = epistemic.choose(model,observed,masked)
            event['card'] = card
            value, provenance = query(card)
            letter = public['cards'][card]['start']
            if value not in self.rt.r9.IDX:
                raise ValueError('Unrecognized public observation')
            observed[card] = self.rt.r9.IDX[value]
            journal.record(public['scope'],provenance,2,f'{letter}:{value}')
            event['provenance'] = provenance
        return None,events,observed

    def trial(self,public,port,observed,feedback):
        if port is None or not observed:
            return False,[]
        checks = []
        for index,value in observed.items():
            card = public['cards'][index]
            typed = self.route_input(public['id'],tuple(map(tuple,card['scene'])),card['start'],port,1)
            native = self.rt.r9.r6.Input(public['id'],typed.graph,typed.start,'forward',2,'base')
            symbols = {symbol:symbol for pair in typed.graph for symbol in pair}
            selected,trace = reconsider.feedback_route(self.rt,native,typed,symbols,None,feedback)
            trace.update(card=index,observed=self.rt.r9.SYMBOLS[value],selected=selected)
            checks.append(trace)
        return all(trace['selected']==trace['observed'] for trace in checks),checks

    def acquire(self,public,query,feedback=True,persist=True,prior=.5):
        allowed = {'id','scope','expression','utterance','cards'}
        if set(public)!=allowed or len(public['cards'])!=4:
            raise ValueError('Acquisition interface rejects private or malformed fields')
        journal = memory.Journal()
        state = dict(request=public['utterance'],scene=public['cards'],actions=PORTS)
        contextual = self.observe_academy(public['utterance'])
        events = []
        call_count = 0
        for step in range(len(CATALOG)):
            ready,ids,target,edges,size = hrl.graph(CATALOG,state,set(),'result',78001+step)
            if not ready:
                break
            paths,calls = self.core.composer.paths(edges,[ids[row[0]] for row in ready],target,size,public['id'])
            call_count += calls
            possible = [(path['distance'],idx) for idx,path in enumerate(paths) if 0<path['distance']<16]
            if not possible:
                break
            name,_,out = ready[min(possible)[1]]
            event = dict(operation=name,ready=[row[0] for row in ready],native_paths=paths)
            events.append(event)
            if name=='recall':
                state[out] = self.recall(journal,public['scope'],public['expression'])
            elif name=='predict':
                scenes = [(tuple(map(tuple,card['scene'])),card['start']) for card in public['cards']]
                state[out],event['binding_trace'] = self.predict(public['id'],scenes)
            elif name=='investigate':
                state[out],event['epistemic_trace'],state['observed'] = self.investigate(public,state['predictions'],query,prior)
            elif name=='trial':
                state[out],event['soft_feedback'] = self.trial(public,state['consensus'],state['observed'],feedback)
            else:
                port = state['consensus'] if state['checked'] else None
                if port and persist:
                    scope,expression = public['scope'],public['expression']
                    rid = ir3.ident(scope,expression)
                    witnesses = tuple((f'witness:{j}',public['cards'][j]['start']+':'+self.rt.r9.SYMBOLS[v])
                                      for j,v in sorted(state['observed'].items()))
                    sources = tuple((f'provenance:{entry["card"]}',entry['provenance'])
                        for trace in events for entry in trace.get('epistemic_trace',[]) if 'provenance' in entry)
                    journal.append(memory.Record(rid,1,self.scope_key(scope,expression),
                        (('port',port),('status','verified'),('episode',public['id']),*witnesses,*sources),
                        (('scope',scope),('expression',expression))))
                state[out] = port
        record = journal.active()
        return dict(utterance=public['utterance'], proposed=state.get('consensus'),result=state.get('result'),
                    committed=bool(record), engram=record, academy=contextual, events=events,
                    controller_calls=call_count, observations=len(state.get('observed',{})))

    def apply(self,request,journal_path):
        journal = memory.Journal.restore(journal_path)
        contextual = self.observe_academy(request['utterance'])
        row = self.recall(journal,request['scope'],request.get('expression'))
        if row is None:
            return dict(value=None,reason='No certified expression cue in scope',academy=contextual)
        pair,trace = self.predict(request['id'],[(tuple(map(tuple,request['scene'])),request['start'])])
        value = pair[0][PORTS.index(row['port'])]
        return dict(value=None if value==ABSTAIN else self.rt.r9.SYMBOLS[value],
                    recalled=row['port'],native_trace=trace,academy=contextual)

    def integrity(self):
        self.rt.finish()
        return dict(weights=self.core.rt_report['weights_unchanged'],
                    additional=self.extra_before==[self.hash_model(m) for m in (self.academy.model,self.verifier)],
                    files=all(file_hash(Path(path))==value for path,value in self.rt.paths.items()),
                    hashes=self.rt.paths,peak_cuda_allocated=torch.cuda.max_memory_allocated())


def frozen_apply():
    parser = argparse.ArgumentParser()
    parser.add_argument('--device',required=True)
    parser.add_argument('--journal',type=Path,required=True)
    parser.add_argument('--observation-only-journal',type=Path,required=True)
    parser.add_argument('--public',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    engine = Engine(args.device)
    requests = json.loads(args.public.read_text(encoding='utf-8'))
    answers = [engine.apply(request,args.journal) for request in requests]
    without_commit = [engine.apply(request,args.observation_only_journal) for request in requests
                      if request['id'].endswith('-apply')]
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(dict(pid=__import__('os').getpid(),answers=answers,without_commit=without_commit,
                       integrity=engine.integrity()),fp,indent=2)


if __name__=='__main__':
    frozen_apply()

