"""Persistent conversational commitments and grounded clarification."""

import json
from hashlib import sha256
import re
import time

import grammar085 as g
from quant086 import DOMAINS, QUESTIONS
from reason087 import TEMPORAL, answer


CHOICE = re.compile(r'(?:option\s+)?([1-4])[.!]?\Z',re.I)
REVISION = re.compile(r'/revise\s+([1-4])\Z',re.I)


def digest(value):
    return sha256(g.encode(value).encode()).hexdigest()


def answer_reply(result):
    native = result.get('native',{})
    number = answer(native)
    if number is None:
        detail = result.get('reason') or native.get('reason')
        return "I couldn't verify that." + (f' {detail}' if detail else '')
    goal = next((op for op in result['operations'] if op['op'] in QUESTIONS),None)
    if goal is None:
        return 'I recorded the verified update.'
    item = ' '.join(filter(None,(goal.get('attribute'),goal['item'])))
    verb = 'started with' if goal['op']=='initial' else 'has'
    return f"{goal['owner'].title()} {verb} {number} {item}."


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


class Conversation:
    def __init__(self, runtime, store, folder):
        self.runtime,self.store,self.folder = runtime,store,folder
        self.memory = store.memory
        self.journal = self.memory.Journal()
        self.scope = 'nexus087-conversation:' + folder.name
        self.key = store.engine.scope_key(self.scope,'session')
        self.induction = g.Induction(store)
        self.turn = 0
        self.world = []
        self.pending = None
        self.registry = {}
        checkpoints = sorted(folder.glob('snapshots/*/seal.json'))
        if checkpoints:
            checkpoint = checkpoints[-1]
            seal = json.loads(checkpoint.read_bytes())
            expected_parent = digest([r.id + ':' + str(r.revision) for r in store.journal.records])
            if seal['parent']!=expected_parent:
                raise ValueError('Conversation parent journal differs from the validated base.')
            for name in ('state','language'):
                path = checkpoint.parent/f'{name}.jsonl'
                if file_hash(path)!=seal[name]:
                    raise ValueError(f'Conversation checkpoint seal mismatch: {path}')
            self.journal = self.memory.Journal.restore(checkpoint.parent/'state.jsonl')
            self.store = g.Store(store.engine,store.memory,self.memory.Journal.restore(
                checkpoint.parent/'language.jsonl'))
            self.induction = g.Induction(self.store)
            latest = self.journal.latest['session']
            if latest.key!=self.key or latest.graph!=(('scope',self.scope),):
                raise ValueError('Conversation scope mismatch')
            restored = json.loads(dict(latest.typed)['dialogue'])
            self.turn,self.world,self.pending = (restored[k] for k in ('turn','world','pending'))
            self.registry = restored['witness_registry']
            for contract,cue,items in restored['evidence']:
                self.induction.evidence[contract,tuple(cue)].update(items)
            self.induction.retired.update(restored['withdrawn'])
        self.parent = digest([r.id + ':' + str(r.revision) for r in store.journal.records])

    def checkpoint(self, event):
        data = dict(turn=self.turn,world=self.world,pending=self.pending,
                    evidence=[[kind,list(cue),items] for (kind,cue),items in self.induction.evidence.items()],
                    withdrawn=sorted(self.induction.retired),witness_registry=self.registry,
                    question=event['input'],result=event['type'],response=event['response'],
                    bindings=event.get('resumption',event.get('interpretation',{})).get('plan'),
                    provenance=f'{self.scope}/turn/{self.turn}')
        self.journal.append(self.memory.Record('session',self.turn,self.key,(('dialogue',g.encode(data)),),
                                               (('scope',self.scope),)))
        path = self.folder/'snapshots'/str(time.time_ns())
        path.mkdir(parents=True,exist_ok=False)
        self.journal.save(path/'state.jsonl')
        self.store.journal.save(path/'language.jsonl')
        with (path/'seal.json').open('x',encoding='utf-8') as stream:
            json.dump(dict(parent=self.parent,state=file_hash(path/'state.jsonl'),
                           language=file_hash(path/'language.jsonl')),stream)
        with (self.folder/'conversation.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(g.encode(event)+'\n')

    @staticmethod
    def offer(result):
        options = [x for x in result.get('attempts',[]) if answer(x.get('native',{})) is not None
                   and x.get('operations') and all(op['op'] in QUESTIONS for op in x['operations'])]
        if not options:
            return [],''
        descriptions = []
        for i,item in enumerate(options,1):
            op = item['operations'][-1]
            scope = 'current recorded inventory' if op['op']=='current' else 'inventory before recorded changes'
            desc = ' '.join(filter(None,(op.get('attribute'),op['item'])))
            descriptions.append(f"{i}) {scope} of {desc} for {op['owner'].title()}: {answer(item['native'])}.")
        return options,' '.join(descriptions)

    def clarification_evidence(self, index, count):
        epi = self.runtime.native.parent.epistemic
        states = [i%count for i in range(8)]
        public = dict(n=[.5]*3,b=[.5]*3,preds=states,wp=[states]+[[epi.ABSTAIN]*8 for _ in range(3)],
                      cards=[dict(certified=True,accuracy=1.)]+[dict(certified=False,accuracy=.5) for _ in range(3)])
        compatible = epi.allowed(public,{0:index})
        return dict(selected=epi.consensus(public,compatible),compatible=compatible,
                    posterior=epi.neural(self.runtime.engine.verifier,public,{0:index},self.runtime.rt.d))

    def learn(self, pending, selected, revision):
        extension = pending.get('extension')
        if extension is None:
            return dict(status='no_lexical_extension')
        options = pending['options']
        quantities = [answer(x['native']) for x in options]
        if len(quantities)!=2 or quantities[0]==quantities[1]:
            return dict(status='non_discriminating_witness')
        cue = extension['cue']
        witness = digest([extension['operation']['owner'],extension['operation']['item'],
                          extension['operation'].get('attribute'),quantities])
        previous = pending.get('evidence')
        if previous and not revision:
            return dict(status='already_confirmed')
        operation = options[selected]['operations'][-1]['op']
        if operation not in TEMPORAL:
            return dict(status='outside_temporal_contract')
        row = dict(id=f'objective-{pending["turn"]}-clarification-{self.turn}',
                   provenance=f'{self.scope}/turn/{self.turn} for objective {pending["turn"]}')
        if previous:
            row['withdraws'] = [previous]
        # 085 compares candidate values for equality. Keep world provenance in the evidence ID
        # and a separate signature list; the reusable binding contains only semantic fields.
        for signature in self.registry.get(g.encode(cue),[]):
            if signature['witness']==witness and signature['id']!=previous and (
                    signature['id'] not in self.induction.retired):
                return dict(status='duplicate_witness')
        value = dict(operation=operation,binding=extension['binding'])
        before = self.store.retrieve(DOMAINS['frame'],cue)
        self.induction.add(DOMAINS['frame'],cue,row,value,extension['context'])
        self.registry.setdefault(g.encode(cue),[]).append(dict(witness=witness,id=row['id']))
        pending['evidence'] = row['id']
        after = self.store.retrieve(DOMAINS['frame'],cue)
        return dict(status='acquired' if after['status']=='verified' and not (
                        before and before['status']=='verified') else after['status'],
                    cue=cue,operation=operation,record=after)

    def resume(self, selected, revision):
        pending = self.pending
        if not pending or pending['world']!=digest(self.world):
            return dict(type='targeted_clarification',response='Please restate the question for the current inventory.')
        if not 0<=selected<len(pending['options']):
            return dict(type='targeted_clarification',response='Please choose one of the displayed option numbers.')
        if pending.get('resolved') and not revision:
            return dict(type='targeted_clarification',response='That question is resolved. Use /revise with an option number to change it.')
        observed = self.clarification_evidence(selected,len(pending['options']))
        if observed['selected']!=selected:
            return dict(type='targeted_clarification',response='That selection did not identify one reading.',evidence=observed)
        chosen = pending['options'][selected]
        attempt = self.runtime.try_native(chosen['operations'],self.world,False)
        execution = self.runtime.explore([attempt])
        if answer(attempt.get('native',{})) is None or attempt['revised']!=list(self.world):
            return dict(type='unsupported',response='I could not reverify that read-only answer.',
                        evidence=observed,resumption=attempt,cognitive=execution)
        pending['resolved'] = True
        learned = self.learn(pending,selected,revision)
        response = answer_reply(attempt)
        if learned['status']=='acquired':
            response += ' I acquired this question form from the confirmed examples.'
        elif learned['status']=='unresolved' and len(learned['record']['alternatives'])>1:
            response += ' The usage conflicts with earlier evidence, so the shared interpretation remains unresolved.'
        return dict(type='acquired' if learned['status']=='acquired' else 'resumed',response=response,
                    evidence=observed,resumption=attempt,cognitive=execution,learning=learned,
                    original_question=pending['question'],objective_turn=pending['turn'])

    def restated_choice(self, assessed, fingerprint):
        pending = self.pending
        if not pending or pending.get('resolved') or pending['world']!=fingerprint:
            return None
        if assessed.get('source')!='verified_R1_frame' or len(assessed['operations'])!=1:
            return None
        only = assessed['operations'][0]
        matches = [i for i,option in enumerate(pending['options']) if option['operations']==[only]]
        return matches[0] if len(matches)==1 else None

    def speak(self, text):
        self.turn += 1
        before = digest(self.world)
        revision = REVISION.fullmatch(text.strip())
        choice = revision or CHOICE.fullmatch(text.strip())
        if choice and (self.pending or revision):
            result = self.resume(int(choice[1])-1,revision is not None)
        else:
            assessed,revised = self.runtime.interpret(text,self.store,self.world,statement=True)
            if assessed['status']=='EXECUTED':
                selected = self.restated_choice(assessed,before)
                if selected is not None:
                    result = self.resume(selected,False)
                else:
                    self.world = revised
                    result = dict(type='verified',response=answer_reply(assessed),interpretation=assessed)
            else:
                options,choices = self.offer(assessed)
                kind = assessed.get('type','unsupported')
                if kind=='conditional_mutation':
                    trial = next(x for x in assessed['attempts'] if answer(x.get('native',{})) is not None)
                    group = trial['plan']['groups'][trial['plan']['query']['targets'][0]]
                    label = ' '.join(filter(None,(group.get('attribute'),group['item'])))
                    result = dict(type='conditional',interpretation=assessed,
                                  response=f"If the unresolved wording does not change the event, "
                                           f"{group['entity'].title()} would have {answer(trial['native'])} {label}. "
                                           'I have kept the verified inventory. Which reading did you mean?')
                    self.pending = dict(turn=self.turn,question=text,options=[],world=before,
                                        unresolved=assessed.get('alignment',[]))
                elif kind in ('temporal_options','competing','conditional') and options:
                    same = len({answer(x['native']) for x in options})==1
                    if kind=='temporal_options' and not same or kind=='competing':
                        lead = 'Conditional readings for the verified inventory: ' if kind=='temporal_options' else 'The verified readings differ: '
                        response = lead + choices + ' Which scope did you intend? Choose an option number, or restate the question.'
                        self.pending = dict(turn=self.turn,question=text,options=options,
                                            extension=assessed.get('extension'),world=before)
                        result = dict(type='competing',response=response,interpretation=assessed)
                    else:
                        hint = assessed.get('extension',{}).get('fragment')
                        fragment = ' '.join(hint) if hint else None
                        scope = (f'if "{fragment}" does not change the scope' if fragment else
                                 'if the unresolved wording does not change the requested scope')
                        response = f'Based on the recorded facts, {scope}: ' + choices
                        if kind=='temporal_options':
                            response += ' Which scope did you intend? Choose an option number, or specify another time.'
                            self.pending = dict(turn=self.turn,question=text,options=options,
                                                extension=assessed['extension'],world=before)
                        result = dict(type='conditional',response=response,interpretation=assessed)
                else:
                    issues = assessed.get('issues',[])
                    kind = next((x.get('kind') for x in issues if isinstance(x,dict)),'unsupported')
                    native = assessed.get('native',{})
                    result = dict(type=kind,response=assessed.get('reason') or native.get('reason') or
                                  'Which action or point in time did you mean?',interpretation=assessed)
                    if not assessed.get('operations') and not any(
                            item.get('operations') for item in assessed.get('attempts',[])):
                        route = self.runtime.relational(text,self.store)
                        if route:
                            native_route = route['native']
                            if native_route['status']=='ANSWER':
                                result = dict(type='verified_relation',relational=route,
                                              response=f"The stated route takes {native_route['distance']} step(s).")
                            elif native_route['status']=='UNREACHABLE':
                                result = dict(type='verified_relation',relational=route,
                                              response='There is no route within the limit on the stated complete map.')
                    if result['type']=='unknown_linguistic_expression':
                        self.pending = dict(turn=self.turn,question=text,options=[],world=before,
                                            unresolved=assessed.get('issues',[]))
        event = dict(turn=self.turn,input=text,world_unchanged=before==digest(self.world),
                     verified_world=self.world,pending=self.pending,**result)
        self.checkpoint(event)
        return event
