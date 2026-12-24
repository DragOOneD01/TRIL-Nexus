"""Cold, route-separated measurement with diagnostic and retention gates."""

from collections import Counter, defaultdict
import json
import os
from pathlib import Path

from contact092 import memory_input
from corpus091r3 import load, reference, sha, write
from data092r1 import OLD_PREP
from evaluate091r4 import EXPECTED_RETENTION, context_regressions, guarded_interpreter, holdout, outcome, predicted_route, render
from examine092 import conversation_probes, pick, solved
from metrics092r1 import measure
from study091r4 import evidence
from train092r1 import VERSION,load_r1,parent


THRESHOLDS=dict(declaration=18,transition=18,binding=18,two=12,extended=8,objective_scope=36,
                historical_exact=101,historical_objectives=60)


def selected(record,arm,core,emit):
    p=record['arms'][arm]['selected']
    candidate,metadata=load_r1(Path(p['path']),core,p['sha256'])
    if metadata['arm']!=arm or metadata['step']!=p['step'] or metadata['development']!=record['development']:
        raise ValueError(f'Checkpoint selection metadata mismatch for {arm}')
    emit('RELOAD',arm=arm,pid=os.getpid(),checkpoint=p)
    return candidate.eval()


def collect(rows, report):
    factors=defaultdict(Counter)
    for row,observed in zip(rows,report['cases'],strict=True):
        counts=factors[row['factor']]
        predicted,expected=observed['predicted'],row['operations']
        known=Counter(json.dumps(op,sort_keys=True) for op in expected)
        actual=Counter(json.dumps(op,sort_keys=True) for op in predicted)
        counts['examples']+=1
        counts['exact']+=predicted==expected
        counts['exact_operations']+=sum((actual&known).values())
        counts['predicted_operations']+=sum(actual.values())
        counts['expected_operations']+=sum(known.values())
        counts['premature_eos']+=observed['terminated'] and len(observed['free'])<len(observed['gold'])
        counts['forced_exact']+=observed['forced']==[*observed['gold'],'@end']
    return {key:dict(c,operation_precision=c['exact_operations']/c['predicted_operations'] if c['predicted_operations'] else None,
                     operation_recall=c['exact_operations']/c['expected_operations'])
            for key,c in factors.items()}


def sessions(core,base,model,rows,folder,emit):
    """Learned proposals receive only raw text and a verified scoped journal."""
    from runtime090r3 import Dialogue
    original=core.interpret
    entries=[]
    try:
        for row in rows:
            if not row.get('prior_turns'):
                continue
            session=folder/row['id']
            first=Dialogue(core,base,session)
            prior=[first.speak(text) for text in row['prior_turns']]
            dialogue=Dialogue(core,base,session)
            route=[]
            def advisory(text,store,state=(),statement=False,*,independent=None,collector=None):
                if independent is not None or collector is not None:
                    return original(text,store,state,statement,independent=independent,collector=collector)
                contextual,turn=memory_input(dialogue,text,state)
                proposal=model.propose(contextual)
                core.interpret=original
                try:
                    result,revised,taken=predicted_route(core,text,store,state,statement,proposal)
                finally:
                    core.interpret=advisory
                route.append(dict(route=taken,source_turn=turn,proposal=proposal,
                                  verification=result.get('residual',{}).get('outcome')))
                return result,revised
            core.interpret=advisory
            try:
                event=dialogue.speak(row['turn_text'])
            finally:
                core.interpret=original
            read=event.get('interpretation',{})
            result=outcome(dict(status='UNRESOLVED',**{k:v for k,v in read.items() if k!='status'})
                           if 'status' not in read else read,event['verified_world'],row)
            entries.append(dict(id=row['id'],prior=[t['type'] for t in prior],journal_restored=dialogue.turn==len(prior)+1,
                                world_before_matches=bool(prior) and prior[-1]['verified_world']==row['background'],
                                route=route,response=render(model,original,base,event,emit),
                                native_answer=read.get('native',{}).get('answer'),expected=reference(row),
                                **result))
    finally:
        core.interpret=original
    return entries


def examine(release,core,base,lexical,family,head,fit,prepared,folder,emit):
    path=fit/'training.json'
    receipt=load(path)
    seal=load(prepared/'seal.json')
    exam_file=prepared/'exam.json'
    if receipt['version']!=VERSION or receipt['status']!='TRAINED_DIAGNOSTIC' or receipt['teacher_calls']!=0:
        raise ValueError('Expected a completed native R1 training selection')
    if (receipt['training_pid']==os.getpid() or receipt['exam']!=seal['partitions']['exam']['sha256']
            or receipt['exam']!=sha(exam_file)):
        raise ValueError('Cold exam custody check failed')
    write(folder/'custody.json',dict(selection_sha256=sha(path),seal=seal,pid=os.getpid(),
                                    training_pid=receipt['training_pid']))
    rows=load(exam_file)
    prior,_=parent(core)
    parent_report=measure(prior,core,base,rows)
    write(folder/'parent-exam.json',parent_report)
    del prior
    old_r4,provenance=holdout()
    old_092=load(OLD_PREP/'exam.json')
    write(folder/'regression-custody.json',dict(exam091r4=provenance,exam092=sha(OLD_PREP/'exam.json')))
    historic={}
    for row in rows:
        got,world=core.interpret(row.get('turn_text',row['text']),base,row['background'],True)
        historic[row['id']]=dict(id=row['id'],family=row['family'],route='historical_only',**outcome(got,world,row))
    write(folder/'historical.json',list(historic.values()))
    scores={}
    best=pick(receipt)
    for arm in 'ABC':
        model=selected(receipt,arm,core,emit)
        output=folder/arm
        output.mkdir()
        predictions=[model.propose(row['text']) for row in rows]
        detailed=measure(model,core,base,rows)
        if predictions!=[r['predicted'] for r in detailed['cases']]:
            raise ValueError(f'Batched diagnostic and autonomous decoding disagree for {arm}')
        neural,native,integrated=[],[],[]
        for row,pred in zip(rows,predictions,strict=True):
            common=dict(id=row['id'],family=row['family'],factor=row['factor'])
            exact=pred==row['operations']
            text=row.get('turn_text',row['text'])
            neural.append(dict(**common,route='native_translator',semantic_exact=exact,operations=pred))
            access=core.request_access(text,row['background'],bool(pred),{})
            native.append(dict(**common,route='typed_frontier_diagnostic',semantic_exact=exact,
                               access=access, authorization='none',**evidence(core,row,pred)))
            result,world,route=predicted_route(core,text,base,row['background'],True,pred)
            integrated.append(dict(**common,route=route,verification=result.get('residual',{}).get('outcome'),
                                   **outcome(result,world,row)))
        regression091=measure(model,core,base,old_r4)
        regression092=measure(model,core,base,old_092)
        for name,value in [('neural',neural),('native',native),('integrated',integrated),
                           ('detailed',detailed),('regression-091r4',regression091),('regression-092',regression092)]:
            write(output/f'{name}.json',value)
        gain=[r['id'] for r in integrated if solved(r) and not solved(historic[r['id']])]
        loss=[r['id'] for r in integrated if not solved(r) and solved(historic[r['id']])]
        counts={k:detailed['profile'].get(k,[0,0]) for k in THRESHOLDS if not k.startswith('historical')}
        totals=regression091['total']
        counts.update(historical_exact=[totals['exact'],totals['total']],
                      historical_objectives=[totals['objective_recalled'],totals['objective_total']])
        scores[arm]=dict(counts=counts,gates={k:counts[k][0]>=v for k,v in THRESHOLDS.items()},
                         by_factor=collect(rows,detailed),newly_solved=gain,regressed=loss,net_gain=len(gain)-len(loss),
                         raw_semantic=sum(r['semantic_exact'] for r in neural),
                         typed_exact=sum(r['semantic_exact'] and r['executed'] and r['numeric'] and
                                         r['world_exact'] and r['objective_exact'] for r in native),
                         integrated_exact=sum(solved(r) for r in integrated),
                         historical_fallback=sum(r['route']=='historical_fallback' for r in integrated))
        emit('EXAM_ARM',arm=arm,**scores[arm])
        del model
    model=selected(receipt,best,core,emit)
    session_rows=sessions(core,base,model,rows,folder/'fresh-dialogue',emit)
    write(folder/'fresh-dialogue.json',session_rows)
    access=release.run_architecture(core,base,lexical,family,lambda stage,row:emit(stage,**row),head)
    hist_dir=folder/'historical-retention'
    integrated_dir=folder/'integrated-retention'
    hist_dir.mkdir()
    integrated_dir.mkdir()
    hist_retention=release.old.retention(core,hist_dir)
    original,advisory=guarded_interpreter(core,model,emit)
    core.interpret=advisory
    try:
        retention=release.old.retention(core,integrated_dir)
    finally:
        core.interpret=original
    contextual=context_regressions(core,base,folder/'context-regressions',model,emit)
    conversation_probes(core,base,model,folder/'conversation-probes',emit)
    retained=len(access)==11 and all(test['passed'] for test in access) and core.unchanged() and all(
        list(retention[k])==v and list(hist_retention[k])==v for k,v in EXPECTED_RETENTION.items())
    improved=any(scores[best]['counts'][k][0]>parent_report['profile'].get(k,[0,0])[0]
                 for k in ('two','extended','declaration','objective_scope','binding'))
    return dict(status='PARTIAL' if retained and improved else 'FAIL',promotion='NONE',
                teacher_calls=0,human_exam='UNAVAILABLE',audit_cases=len(rows),selected_by_development=best,
                comparisons=scores,baseline=parent_report['profile'],targets=THRESHOLDS,
                all_diagnostic_targets_met=retained and all(scores[best]['gates'].values()),
                cold_context=dict(exact=sum(solved(r) for r in session_rows),total=len(session_rows)),
                access=access,retention=retention,historical_retention=hist_retention,retention_met=retained,
                context_regressions=contextual,historical_exact=sum(solved(r) for r in historic.values()))
