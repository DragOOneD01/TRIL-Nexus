"""Cold evaluation. Private targets stay on the scoring side of the interface."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from evaluate091r4 import EXPECTED_RETENTION, context_regressions, guarded_interpreter, outcome, predicted_route
from study091r4 import evidence
from train092 import PARENT, load_parent, measured, restore


TARGETS = dict(declaration=.95, transition=.80, independent_binding=.90,
               two=.80, extended=.60, objective=.95)


def rates(observed):
    family = observed['family']
    two = observed['dimensions']['two']
    total = observed['total']
    return dict(
        **{name:family[name].get('exact',0)/family[name]['total']
           for name in ('declaration','transition','two','extended')},
        independent_binding=two.get('binding_exact',0)/two['two_total'],
        objective=total.get('objective_recalled',0)/total['objective_total'])


def solved(row):
    return row['semantic_exact'] and row['native_exact'] and row['world_exact']


def pick(selection):
    return max(selection['arms'], key=lambda arm:tuple(selection['arms'][arm]['score']))


def pinned_model(folder, core, emit):
    selection = load(folder/'training.json')
    if selection['status'] != 'TRAINED_DIAGNOSTIC' or selection['teacher_calls'] != 0:
        raise ValueError(f'No completed native training selection in {folder}')
    arm = pick(selection)
    pinned = selection['arms'][arm]['selected']
    return open_checkpoint(pinned, core, emit, arm)


def open_checkpoint(pinned, core, emit, arm):
    path = Path(pinned['path'])
    if sha(path)!=pinned['sha256']:
        raise ValueError(f'Development-selected checkpoint changed: {path}')
    emit('CHECKPOINT', arm=arm, pid=os.getpid(), path=str(path), sha256=pinned['sha256'])
    model, metadata = restore(path, core)
    if metadata['arm']!=arm or metadata['step']!=pinned['step']:
        raise ValueError('Checkpoint metadata differs from the development selection')
    return model.eval()


def conversation_probes(core,base,model,folder,emit):
    from runtime090r3 import Dialogue
    examples=[
        ('box_restatement',['Mina owns 14 boxes.','How many boxes does Mina have left?',
                            'Mina owns 18 boxes.','How many boxes does Mina have left?']),
        ('bird_new_topic',['I have 12 pears.','Loran has 7 birds.',
                           'How many birds does Loran have left?','How many birds does Mori have?']),
        ('scope',['Oriel owns 16 cups.','Oriel loses 3 cups.',
                  'How many cups did Oriel have initially?','How many cups does Oriel have left?']),
        ('communicative_intent',['Good morning.','Thanks for your time.','Can you help me plan a trip?']),
    ]
    results={}
    original, advisory = guarded_interpreter(core,model,emit)
    try:
        for route, interpreter in (('historical',original),('integrated',advisory)):
            core.interpret=interpreter
            results[route]={}
            for name,utterances in examples:
                dialogue=Dialogue(core,base,folder/route/name)
                events=[dialogue.speak(text) for text in utterances]
                results[route][name]=[dict(text=e['input'],status=e['type'],
                    native=e.get('interpretation',{}).get('native'),
                    operations=e.get('interpretation',{}).get('operations',[]),
                    unchanged=e['world_unchanged'],response=e['response']) for e in events]
    finally:
        core.interpret=original
    write(folder/'conversation-probes.json',dict(
          provenance='New thematic box and bird controls; original transcripts unavailable. Outside unseen exam.',
          runs=results))
    return results


def examine(release, core, base, lexical, family, head, fit, prepared, folder, emit):
    selection_file = fit/'training.json'
    selection = load(selection_file)
    seal = load(prepared/'split-seal.json')
    exam_file = prepared/'exam.json'
    if selection['status']!='TRAINED_DIAGNOSTIC' or selection['teacher_calls']!=0:
        raise ValueError('A completed native training selection is required')
    if (selection['training_pid']==os.getpid() or selection['exam_sha256']!=seal['exam']
            or sha(exam_file)!=seal['exam']):
        raise ValueError('The sealed exam must run in a cold process with its original partition')
    write(folder/'exam-custody.json', dict(selection=sha(selection_file), manifest=seal,
           exam_pid=os.getpid(), training_pid=selection['training_pid']))
    rows = load(exam_file)
    historical = {}
    for row in rows:
        result,world = core.interpret(row.get('turn_text',row['text']),base,row['background'],True)
        historical[row['id']] = dict(id=row['id'],family=row['family'],route='historical_only',
                                     **outcome(result,world,row))
    write(folder/'historical.json', list(historical.values()))
    warm, _ = load_parent(PARENT,core)
    baseline = measured(warm,core,base,rows)
    write(folder/'parent-detailed.json',baseline)
    del warm
    arms = {}
    for arm, spec in selection['arms'].items():
        model = open_checkpoint(spec['selected'],core,emit,arm)
        neural, native, integrated = [], [], []
        # Seal every autonomous prediction from raw inputs before using scored traces.
        predictions = [model.propose(row['text']) for row in rows]
        display = measured(model,core,base,rows)
        if predictions!=[row['predicted'] for row in display['cases']]:
            raise RuntimeError(f'{arm}: batched measurement differs from autonomous decoding')
        for row, proposed in zip(rows,predictions,strict=True):
            route_id = dict(id=row['id'],family=row['family'])
            neural.append(dict(**route_id,route='native_translator_only',proposal=proposed,
                               semantic_exact=proposed==row['operations']))
            text = row.get('turn_text',row['text'])
            access = core.request_access(text,row['background'],bool(proposed),{})
            proof = evidence(core,row,proposed)
            native.append(dict(**route_id,route='typed_frontier_diagnostic',authorization='none',
                               semantic_exact=proposed==row['operations'],access=access,**proof))
            found,world,route = predicted_route(core,text,base,row['background'],True,proposed)
            integrated.append(dict(**route_id,route=route,**outcome(found,world,row)))
        for name, result in [('neural',neural),('native',native),('integrated',integrated),('detailed',display)]:
            write(folder/f'{arm}-{name}.json',result)
        gain = [r['id'] for r in integrated if solved(r) and not solved(historical[r['id']])]
        loss = [r['id'] for r in integrated if not solved(r) and solved(historical[r['id']])]
        values = rates(display)
        arms[arm] = dict(values=values,gates={k:values[k]>=v for k,v in TARGETS.items()},
            families=display['family'], counts=display['total'], binding=display['dimensions']['two'],
            neural_exact=sum(r['semantic_exact'] for r in neural),
            native_exact=sum(r['semantic_exact'] and r['executed'] and r['world_exact'] and
                             r['objective_exact'] and r['numeric'] for r in native),
            integrated_exact=sum(solved(r) for r in integrated),
            historical_fallback=sum(r['route']=='historical_fallback' for r in integrated),
            verified_reconsideration=sum(r['route']=='frontier_reconsideration' and solved(r) for r in integrated),
            newly_solved=gain,regressed=loss,net_gain=len(gain)-len(loss),selected=spec['selected'])
        emit('EXAM_ARM', arm=arm, results=arms[arm])
        del model
    best = pick(selection)
    model = open_checkpoint(selection['arms'][best]['selected'],core,emit,best)
    access = release.run_architecture(core,base,lexical,family,lambda stage,row:emit(stage,**row),head)
    baseline_dir = folder/'historical-retention'
    integrated_dir = folder/'integrated-retention'
    baseline_dir.mkdir()
    integrated_dir.mkdir()
    retained = release.old.retention(core,baseline_dir)
    original, advisory = guarded_interpreter(core,model,emit)
    core.interpret = advisory
    try:
        integrated_retained = release.old.retention(core,integrated_dir)
    finally:
        core.interpret = original
    regressions = context_regressions(core,base,folder/'context-regressions',model,emit)
    probes = conversation_probes(core,base,model,folder,emit)
    from evaluate091r4 import holdout as historical_partition
    old_rows, old_provenance = historical_partition()
    old_scores = measured(model,core,base,old_rows)
    write(folder/'091R4-regression.json',dict(provenance=old_provenance,**old_scores))
    access_pass = len(access)==11 and all(test['passed'] for test in access)
    retention_pass = all(list(retained[k])==v and list(integrated_retained[k])==v
                         for k,v in EXPECTED_RETENTION.items())
    retention_pass = access_pass and retention_pass and core.unchanged()
    parent = rates(baseline)
    selected = arms[best]
    improved = any(selected['values'][k]>parent[k] for k in ('two','extended'))
    return dict(status='PARTIAL' if retention_pass and improved else 'FAIL',
                diagnostic_targets=TARGETS,all_diagnostic_targets_met=retention_pass and all(selected['gates'].values()),
                teacher_calls=0,promotion='NONE',human_exam='UNAVAILABLE',arms=arms,parent=parent,
                selected_by_development=best,selection_scope='development only', exam_total=len(rows),
                historical_exact=sum(solved(r) for r in historical.values()),retention_met=retention_pass,
                access=access,retention=retained,integrated_retention=integrated_retained,
                conversational_regressions=regressions,conversation_probes=probes,
                historical_exam_regression=old_scores['total'])
