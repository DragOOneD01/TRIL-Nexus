"""Cold route-separated evaluation and advisory interactive operation."""

import os
from pathlib import Path
import re
import sys

from corpus091r3 import load,reference,rows,sha,write,PILOT
from learner091r2 import tokens
from lessons091r2 import lesson,QUESTIONS,output_frame
from study091r4 import BASE,measure,restore


ROOT=Path(__file__).resolve().parents[1]
R3=ROOT/'NEXUS-091R3'
EXPECTED_RETENTION=dict(inventory=[48,48],relation=[32,32],conversation=[28,28],
                        transformations=[43,43],math=[5,5])
THRESHOLDS=dict(transition=.70,composition=.50,objective_recall=.90,declaration=.95)


def canon(text):
    return tuple(tokens(text or ''))


def holdout():
    exposed=set()
    for row in rows(PILOT/'teacher-output.jsonl'):
        exposed.update(canon(row.get(field)) for field in ('text','seed'))
    previous=R3/'runs/diagnostic-v2-cold/autonomous.json'
    data=load(previous)
    exposed.update(canon(row['text']) for family in ('single','composition') for row in data['A'][family]['cases'])
    exposed.update(canon(turn['input']) for family in ('conversation','epistemic')
                   for case in data['A'][family]['cases'] for turn in case['turns'])
    known=load(previous.with_name('known-regressions.json'))
    exposed.update(canon(event['input']) for event in known)
    exposed.update(canon(lesson('dev',i)['seed']) for i in range(32))
    for part in ('study','development'):
        exposed.update(canon(row['text']) for row in load(
            ROOT/'NEXUS-091R4/runs/phase-a-v1/phase-a.json')['selected'][part])
    unseen=[]
    removed=[]
    seen=set()
    for i in range(128):
        lesson_row=lesson('exam',i)
        surface=canon(lesson_row['seed'])
        if surface in exposed or surface in seen:
            removed.append(lesson_row['id'])
            continue
        unseen.append(lesson_row)
        seen.add(surface)
    return unseen,dict(provenance='existing R2 reserved synthetic partition',previous_exam_sha256=sha(previous),
                       proposed=128,retained=len(unseen),excluded=removed,independent_human='UNAVAILABLE',
                       exam_types='held-out lexical combinations; repeated grammar families present')


def predicted_route(runtime,text,store,state,statement,proposed):
    """Preserve historical access; learned proposals enter as reconsiderable hypotheses."""
    from access090r1 import Runtime as Access
    result,revised=runtime.interpret(text,store,state,statement)
    if not proposed or result['status'] in ('EXECUTED','EXECUTED_RELATION'):
        return result,revised,'historical_fallback'
    def collector(*args):
        return dict(result,hypotheses=[*(result.get('hypotheses') or []),proposed]),state
    assessed,world=Access.interpret(runtime,text,store,state,statement,collector=collector)
    return assessed,world,'frontier_reconsideration'


def outcome(result,world,row):
    expected=row['operations']
    delta=[op for op in expected if op['op'] not in QUESTIONS]
    native=result.get('native') or {}
    return dict(status=result['status'],operations=result.get('operations',[]),
                semantic_exact=result.get('operations')==expected,
                native_exact=native.get('status')=='EXECUTED' and native.get('answer')==reference(row),
                world_exact=world==[*row['background'],*delta],
                epistemic=[issue for issue in result.get('issues',[]) if isinstance(issue,dict)],
                objective=(result.get('plan') or {}).get('query'))


def scores(check):
    f=check['family']
    rate=lambda n,d:n/d if d else None
    ans={name:rate(f.get(name,{}).get('exact',0),f.get(name,{}).get('total',0))
         for name in ('transition','composition','declaration')}
    ans['objective_recall']=rate(check['total'].get('objective_recalled',0),
                                  check['total'].get('objective_total',0))
    return dict(values=ans,gates={k:v is not None and v>=THRESHOLDS[k] for k,v in ans.items()},targets=THRESHOLDS)


def guarded_interpreter(core,model,emit):
    from access090r1 import Runtime as Access
    original=core.interpret
    def advisory(text,store,state=(),statement=False,*,independent=None,collector=None):
        if independent is not None or collector is not None:
            return original(text,store,state,statement,independent=independent,collector=collector)
        proposed=model.propose(text)
        found,world=original(text,store,state,statement)
        route='historical_fallback'
        if proposed and found['status'] not in ('EXECUTED','EXECUTED_RELATION'):
            def additional(*args):
                return dict(found,hypotheses=[*(found.get('hypotheses') or []),proposed]),state
            found,world=Access.interpret(core,text,store,state,statement,collector=additional)
            route='frontier_reconsideration'
        emit('INTERPRET',text=text,route=route,proposed=proposed,accepted=found.get('operations'),
             semantic_coverage=dict(predicted_operations=len(proposed),objective=any(
                 op['op'] in QUESTIONS for op in proposed)),status=found['status'],
             frontier=found.get('residual',{}).get('access'),
             verification=found.get('residual',{}).get('outcome'))
        return found,world
    return original,advisory


def render(model,original,base,event,emit):
    result=event.get('interpretation',{})
    goal=next((x for x in result.get('operations',[]) if x['op']=='current'),None)
    number=result.get('native',{}).get('answer')
    if not goal or type(number) is not int or event['type']!='verified':
        return event['response']
    fact=output_frame(goal['owner'],goal['item'],goal.get('attribute'),number)
    sentence=model.realize([fact])
    candidate,_=original(sentence,base,(),True) if sentence else ({},[])
    valid=candidate.get('status')=='EXECUTED' and candidate.get('operations')==[dict(fact,op='init')]
    emit('REALIZATION',proposed=sentence,verified=valid)
    return sentence if valid else event['response']


def context_regressions(core,base,folder,model,emit):
    from runtime090r3 import Dialogue
    from exam091r3 import known,scenario
    original,advisory=guarded_interpreter(core,model,emit)
    core.interpret=advisory
    try:
        worlds={}
        for kind in ('conversation','epistemic'):
            results=[]
            for i in range(32):
                dialogue=Dialogue(core,base,folder/kind/f'{i:02}')
                sequence,answer=scenario(i,uncertain=kind=='epistemic')
                events=[dialogue.speak(text) for text in sequence]
                result=[event.get('interpretation',{}).get('native',{}).get('answer')
                        if event['type']=='verified' else None for event in events]
                success=events[0]['type']=='verified' and (result[-2:]==[answer,answer]
                        if answer is not None else result[-1] is None and events[-1]['world_unchanged'])
                results.append(success)
            worlds[kind]=[sum(results),len(results)]
        write(folder/'known-regressions.json',known(core,base,folder/'known'))
        return worlds
    finally:
        core.interpret=original


def examine(args,setup,emit):
    selection_file=args.fit_dir/'training.json'
    selected=load(selection_file)
    if selected.get('status')!='TRAINED_DIAGNOSTIC' or selected.get('teacher_calls')!=0:
        raise ValueError(f'Expected a completed native training run at {selection_file}')
    release,core,base,lexical,family,head=setup(args.device)
    examples,provenance=holdout()
    write(args.out/'exam-custody.json',dict(provenance,selection_sha256=sha(selection_file),
                                           examiner_sha256=sha(Path(__file__))))
    if not examples:
        raise RuntimeError('No untouched rows remain from the reserved partition')
    historic=[]
    for row in examples:
        result,world=core.interpret(row['seed'],base,row['background'],True)
        historic.append(dict(id=row['id'],family=row['family'],route='historical_only',**outcome(result,world,row)))
    write(args.out/'route-historical.json',historic)
    from fit091r3 import load_model
    unadapted,_=load_model(BASE,core)
    before=measure(unadapted,core,base,examples)
    write(args.out/'r3-initial-detailed.json',before)
    baseline_values=scores(before)
    del unadapted
    arms={}
    for arm,record in selected['arms'].items():
        pinned=record['selected']
        path=Path(pinned['path'])
        if sha(path)!=pinned['sha256']:
            raise ValueError(f'Checkpoint selection changed for {arm}')
        emit('COLD_RELOAD',arm=arm,pid=os.getpid(),checkpoint=str(path),sha256=pinned['sha256'])
        model,_=restore(path,core)
        checked=measure(model,core,base,examples)
        neural=[]
        native=[]
        integrated=[]
        for row,observed in zip(examples,checked['cases'],strict=True):
            proposal=observed['predicted']
            neural.append(dict(id=row['id'],family=row['family'],route='neural_only',proposal=proposal,
                               expected=row['operations'],semantic_exact=proposal==row['operations']))
            access=core.request_access(row['seed'],row['background'],bool(proposal),{})
            native.append(dict(id=row['id'],family=row['family'],route='typed_proposal_native_diagnostic',
                         access=access,semantic_exact=proposal==row['operations'],
                         objective_present=any(op['op'] in QUESTIONS for op in row['operations']),
                         **observed['native']))
            interpreted,world,route=predicted_route(core,row['seed'],base,row['background'],True,proposal)
            integrated.append(dict(id=row['id'],family=row['family'],route=route,**outcome(interpreted,world,row)))
        write(args.out/f'{arm}-neural.json',neural)
        write(args.out/f'{arm}-native.json',native)
        write(args.out/f'{arm}-integrated.json',integrated)
        write(args.out/f'{arm}-detailed.json',checked)
        arms[arm]=dict(**scores(checked),counts=checked['total'],families=checked['family'],
             routes=dict(neural_exact=sum(x['semantic_exact'] for x in neural),
                         native_executed=sum(x['executed'] for x in native),
                         native_objective=sum(x['objective_present'] and x['objective_exact'] and
                                              x['numeric'] for x in native),
                         integrated_exact=sum(x['semantic_exact'] and x['native_exact'] and x['world_exact']
                                              for x in integrated),
                         reconsideration=sum(x['route']=='frontier_reconsideration' for x in integrated)),
             selected=pinned)
        emit('EXAM_ARM',arm=arm,values=arms[arm]['values'],routes=arms[arm]['routes'])
    access=release.run_architecture(core,base,lexical,family,lambda stage,row:emit(stage,**row),head)
    retention=release.old.retention(core,args.out)
    best=max(selected['arms'],key=lambda arm:tuple(selected['arms'][arm]['score']))
    model,_=restore(Path(selected['arms'][best]['selected']['path']),core)
    model.eval()
    integrated_dir=args.out/'integrated-retention'
    integrated_dir.mkdir()
    original,advisory=guarded_interpreter(core,model,emit)
    core.interpret=advisory
    try:
        integrated_retention=release.old.retention(core,integrated_dir)
    finally:
        core.interpret=original
    conversational=context_regressions(core,base,args.out/'context-regressions',model,emit)
    if not core.unchanged():
        raise RuntimeError('Frozen historical cognition changed')
    retained=len(access)==11 and all(test['passed'] for test in access) and all(
        list(retention[key])==value and list(integrated_retention[key])==value
        for key,value in EXPECTED_RETENTION.items())
    improved=any(any((r['values'][k] or 0)>(baseline_values['values'][k] or 0)
                     for k in ('transition','composition','objective_recall')) for r in arms.values())
    return dict(status='PARTIAL' if retained and improved else 'FAIL',teacher_calls=0,promotion='NONE',
                selected_by_development=best,arms=arms,access=access,retention=retention,
                integrated_retention=integrated_retention,retention_met=retained,context_regressions=conversational,
                historical_exact=sum(row['semantic_exact'] and row['native_exact'] and row['world_exact']
                                     for row in historic),provenance=provenance,r3_before=baseline_values,pid=os.getpid())


def interactive(args,setup,emit):
    _,core,base,_,_,_=setup(args.device)
    from runtime090r3 import Dialogue
    model,_=restore(args.checkpoint,core)
    model.eval()
    original,advisory=guarded_interpreter(core,model,emit)
    core.interpret=advisory
    dialog=Dialogue(core,base,args.out)
    while True:
        try:
            text=input('You > ').strip()
        except (KeyboardInterrupt,EOFError):
            return 0
        if text.casefold() in ('quit','exit'):
            return 0
        if not text or len(text)>1200:
            continue
        event=dialog.speak(text)
        reply=render(model,original,base,event,emit)
        emit('DIALOGUE',memory=event['verified_world'],response=reply)
        print('TRIL > '+reply,flush=True)
