"""Cold evaluation with disjoint typed worlds and separate historical probes."""

import os
from pathlib import Path

from corpus091r3 import load, reference, sha, write, PILOT
from lessons091r2 import lesson


THRESHOLDS=dict(single=.90,composition=.80,conversation=.80,epistemic=.90)
RETENTION=dict(inventory=[48,48],relation=[32,32],conversation=[28,28],
               transformations=[43,43],math=[5,5])


def partitions():
    singles=[]
    for i in range(128):
        index=5000+(i//3)*4+i%3
        row=lesson('exam',index)
        singles.append(row)
    compositions=[]
    for i in range(128):
        row=lesson('exam',6003+4*i)
        primary,side,goal=row['operations']
        second=lesson('exam',7500+4*i)['operations'][0]['owner']+'ex'
        row['seed']=row['seed'].replace(f"{side['owner'].capitalize()} owns",f'{second.capitalize()} owns',1)
        side['owner']=second
        compositions.append(row)
    return singles,compositions


def scenario(index, uncertain=False):
    row=lesson('exam',9000+4*index)
    fact=row['operations'][0]
    owner,item,attr=(fact[k] for k in ('owner','item','attribute'))
    full=f'How many {attr} {item} does {owner.capitalize()} have left?'
    if uncertain:
        query=f'How many {attr} {item} does {owner.capitalize()}ex have left?'
        if index%2:
            query=f'How many {attr} {item} does {owner.capitalize()} have at handover?'
        return [row['seed'],query],None
    return [row['seed'],full,f'How many {attr} {item}?'],fact['quantity']


def conversations(core,base,folder,adapter=None,model=None,realize=None,emit=None):
    from runtime090r3 import Dialogue
    historical=core.interpret
    original=historical
    if adapter is not None:
        core.interpret,original=adapter(core,model,emit)
    outcomes={}
    try:
        for kind in ('conversation','epistemic'):
            entries=[]
            for i in range(32):
                dialogue=Dialogue(core,base,folder/kind/f'{i:02}')
                utterances, expected=scenario(i,uncertain=kind=='epistemic')
                turns=[]
                numbers=[]
                for text in utterances:
                    event=dialogue.speak(text)
                    result=event.get('interpretation',{})
                    answer=result.get('native',{}).get('answer') if event['type']=='verified' else None
                    reply=event['response'] if realize is None else realize(model,original,base,event,emit)
                    turns.append(dict(input=text,type=event['type'],answer=answer,response=reply,
                                 world_unchanged=event['world_unchanged']))
                    numbers.append(answer)
                ok=turns[0]['type']=='verified' and (
                    numbers[-2:]==[expected,expected] if expected is not None else
                    numbers[-1] is None and turns[-1]['world_unchanged'])
                entries.append(dict(id=f'{kind}-{i:02}',correct=ok,turns=turns))
            outcomes[kind]=dict(total=len(entries),correct=sum(e['correct'] for e in entries),cases=entries)
    finally:
        core.interpret=historical
    return outcomes


def known(core,base,folder):
    from runtime090r3 import Dialogue
    examples=[
        'In a warehouse are 10 boxes red and 10 boxes yellow. How many boxes are in the warehouse?',
        'in the warehouse are 10 red boxes and 10 yellow bixes. how many boxes are in the warehouse?',
        'I have 10 apples and 10 cheeries. How many aples do I have?',
    ]
    return [Dialogue(core,base,folder/str(i)).speak(text) for i,text in enumerate(examples)]


def examine(args, setup, adapter, realize, emit_to):
    from fit091r3 import load_model,measure
    results=load(args.fit_dir/'training.json')
    source=load(args.fit_dir/'summary.json') if (args.fit_dir/'summary.json').is_file() else {}
    if source.get('training_pid')==os.getpid():
        raise ValueError('The autonomous examination must run in a fresh process')
    emit=emit_to(args.out)
    release,core,base,lexical,family,head=setup(args.device)
    single,composition=partitions()
    # Literal and lexical-family exposure checks against the complete teacher input and output.
    from corpus091r3 import rows
    teacher=rows(PILOT/'teacher-output.jsonl')
    old_material={str(row.get(field)).strip().casefold() for row in teacher for field in ('text','seed')}
    seen=[row['id'] for row in [*single,*composition] if row['seed'].strip().casefold() in old_material]
    if seen:
        raise ValueError(f'Examination text appeared in the teacher campaign: {seen}')
    write(args.out/'exam-custody.json',dict(signatures=[row['id'] for row in [*single,*composition]],
        examined_teacher_corpus=sha(PILOT/'teacher-output.jsonl'),literal_overlap=seen,
        provenance='synthetic diagnostic worlds with disjoint lexical families; no independent human set'))
    outcomes={}
    a_dir=args.out/'A-sessions'
    outcomes['A']=dict(single=measure(None,core,base,single),composition=measure(None,core,base,composition),
                       **conversations(core,base,a_dir))
    for arm,fit in results.items():
        if not fit.get('selected'):
            continue
        path=Path(fit['selected'])
        if sha(path)!=fit['selected_sha256']:
            raise ValueError(f'{arm} selected checkpoint changed')
        model,_=load_model(path,core)
        model.eval()
        emit('COLD_RELOAD',arm=arm,pid=os.getpid(),checkpoint=str(path),sha256=fit['selected_sha256'])
        outcomes[arm]=dict(single=measure(model,core,base,single),
                           composition=measure(model,core,base,composition),
                           **conversations(core,base,args.out/(arm+'-sessions'),adapter,model,realize,emit))
    write(args.out/'autonomous.json',outcomes)
    write(args.out/'known-regressions.json',known(core,base,args.out/'known-sessions'))
    access=release.run_architecture(core,base,lexical,family,lambda stage,row:emit(stage,**row),head)
    retention=release.old.retention(core,args.out)
    eligible={key:value for key,value in results.items() if value.get('selected')}
    integrated={}
    integrated_arm=None
    if eligible:
        integrated_arm=max(eligible,key=lambda key:tuple(
            eligible[key]['selected_development'][field] for field in ('joint','reverse','semantic')))
        path=Path(eligible[integrated_arm]['selected'])
        model,_=load_model(path,core)
        model.eval()
        integrated_dir=args.out/'integrated-retention'
        integrated_dir.mkdir()
        original=core.interpret
        try:
            core.interpret,_=adapter(core,model,emit_to(integrated_dir))
            integrated=release.old.retention(core,integrated_dir)
        finally:
            core.interpret=original
    if not core.unchanged():
        raise RuntimeError('Frozen historical cognition changed during autonomous evaluation')
    verdicts={}
    for arm,measurements in outcomes.items():
        verdicts[arm]={key:dict(correct=value['joint'] if key in ('single','composition') else value['correct'],
                              total=value['total']) for key,value in measurements.items()}
        for key,row in verdicts[arm].items():
            row['required']=THRESHOLDS[key]
            row['met']=row['correct']/row['total']>=row['required']
    retained=all(list(retention[k])==v and list(integrated.get(k,[]))==v
                 for k,v in RETENTION.items()) and len(access)==11 and all(row['passed'] for row in access)
    uptake=any(f.get('actual_updates',0)>0 and (
        f['selected_development']['joint']>f['baseline_development']['joint'] or
        f['selected_development']['reverse']>f['baseline_development']['reverse'] or
        f['selected_study']['joint']>f['baseline_study']['joint'] or
        f['selected_study']['reverse']>f['baseline_study']['reverse']) for f in results.values())
    return dict(status='PARTIAL' if retained and uptake else 'FAIL',teacher_calls=0,
          independent_human_exam='UNAVAILABLE',promotion='NONE',access=access,retention=retention,
          integrated_retention=integrated,integrated_arm=integrated_arm,
          retention_met=retained,measured_learning=uptake,exam=verdicts,pid=os.getpid())
