"""English contact using the existing scoped journal and Frontier adjudication."""

import json

from evaluate091r4 import render
from learner091r2 import CAP, tokens
from lessons091r2 import QUESTIONS


def memory_input(dialogue,text,state):
    if not state:
        return text,None
    for record in reversed(dialogue.journal.records):
        if record.id!='session' or record.graph!=(('scope',dialogue.scope),):
            continue
        prior=json.loads(dict(record.typed)['dialogue'])
        if prior['result']!='verified' or prior['world']!=list(state):
            continue
        statement=prior['question']
        joined=statement+' | '+text
        if '?' not in statement and len(tokens(joined))<CAP:
            return joined,prior['turn']
    return text,None


def describe(proposal):
    if not proposal:
        return 'unrecognized'
    if any(op['op'] in QUESTIONS for op in proposal):
        return 'inventory_question'
    return 'inventory_assertion_or_change'


def interactive(core,base,model,route,folder,emit):
    from access090r1 import Runtime as Access
    from runtime090r3 import Dialogue
    original=core.interpret
    dialogue=Dialogue(core,base,folder)

    def proposals(text,state):
        joined,turn=memory_input(dialogue,text,state)
        direct=model.propose(text)
        contextual=model.propose(joined) if turn else []
        alternatives=[ops for ops in (direct,contextual) if ops]
        if len(alternatives)==2 and alternatives[0]==alternatives[1]:
            alternatives.pop()
        emit('INTERPRET',text=text,route=route,intent=describe(direct or contextual),direct=direct,
             contextual=contextual,prior_turn=turn,scope=dialogue.scope,
             semantic_coverage=dict(operations=len(direct or contextual),
                                    objective=any(op['op'] in QUESTIONS for op in (direct or contextual))))
        return alternatives

    def advisory(text,store,state=(),statement=False,*,independent=None,collector=None):
        if independent is not None or collector is not None:
            return original(text,store,state,statement,independent=independent,collector=collector)
        suggested=proposals(text,state)
        found,world=original(text,store,state,statement)
        taken='historical_fallback'
        if suggested and found['status'] not in ('EXECUTED','EXECUTED_RELATION'):
            def additional(*args):
                return dict(found,hypotheses=[*(found.get('hypotheses') or []),*suggested]),state
            found,world=Access.interpret(core,text,store,state,statement,collector=additional)
            taken='frontier_reconsideration'
        emit('FRONTIER',route=taken,status=found['status'],operations=found.get('operations'),
             access=found.get('residual',{}).get('access'),verification=found.get('residual',{}).get('outcome'))
        return found,world

    if route=='integrated':
        core.interpret=advisory
    print('TRIL > English contact ready. Type /quit to leave.',flush=True)
    try:
        while True:
            try:
                text=input('You > ').strip()
            except (EOFError,KeyboardInterrupt):
                break
            if text.casefold() in ('/quit','quit','exit'):
                break
            if not text:
                continue
            if route=='native':
                suggested=proposals(text,dialogue.world)
                access=core.request_access(text,dialogue.world,bool(suggested),{})
                trials=[]
                for ops in suggested:
                    trial=core.try_native(ops,dialogue.world,True)
                    trace=core.explore([trial]) if trial.get('plan') else None
                    trials.append(dict(operations=ops,native=trial.get('native'),verification=trace,
                                       issue=trial.get('issue')))
                emit('NATIVE_DIAGNOSTIC',historical_fallback=False,access=access,trials=trials,
                     verified_memory=dialogue.world,committed=False)
                reply='The native interpretation is provisional.' if trials else 'I could not ground this utterance.'
            else:
                event=dialogue.speak(text)
                reply=render(model,original,base,event,emit)
                emit('DIALOGUE',result=event['type'],turn=event['turn'],pending=event['pending'],
                     memory=event['verified_world'],response=reply)
            print('TRIL > '+reply,flush=True)
    finally:
        core.interpret=original
