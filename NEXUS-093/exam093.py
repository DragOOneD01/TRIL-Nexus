"""Oracle transport preflight, cold integrated examination and dynamic controls."""

import os
from pathlib import Path
import subprocess
import sys

from cognition093 import Contact,R1,inventory
from corpus091r3 import load,reference,sha,write
from data092r1 import OLD_PREP,legacy_corpus
from evaluate091r4 import EXPECTED_RETENTION,guarded_interpreter,holdout
from train093 import parent,protected_copy,restore


REGRESSIONS=('hello','what did you learned so far?','Who are you?','What have you learned so far?',
             'What are you still unable to do?','Can you remember what we were discussing?',
             'I have five red apples and five yellow apples.','I eat two red apples.',
             'How many apples do I have now?','What color are my shoes?',
             'Actually, I ate three red apples, not two.','How many apples do I have now?')


def oracle(frames=(),inventory_ops=()):
    return dict(frames=list(frames),inventory=list(inventory_ops),source='oracle_preflight_only')


def preflight(core,base,folder,prepared,emit):
    pre=folder/'preflight'
    pre.mkdir()
    records=inventory()
    model=parent(core)
    test=Contact(core,base,pre/'dialogue',records,route='native')
    first=test.speak('My dial is amber.',oracle([['@assert','@user','dial','amber']]))
    cases=[
        ('greeting','Good afternoon.',[['@contact','@open']],[['@contact','@open']]),
        ('identity','Identify the current assistant.',[['@ask','@self','@identity']],[['@read','@self','@identity','tril-nexus']]),
        ('competency','Tell me about your established abilities.',[['@ask','@self','@skills']],
         [['@claim',r['status'],r['id']] for r in records if r['group']=='@skills']),
        ('limitation','Describe your unresolved limits.',[['@ask','@self','@limits']],
         [['@claim',r['status'],r['id']] for r in records if r['group']=='@limits']),
        ('prior_turn','Recall that earlier detail.',[['@ask','@self','@turn']],[['@read','@user','dial','amber']]),
        ('correction','Correction, my dial is green.',[['@correct','@user','dial','green']],[['@read','@user','dial','green']]),
        ('factual','What is my dial?', [['@ask','@user','dial']],[['@read','@user','dial','green']]),
    ]
    events=[]
    for label,text,frames,expected in cases:
        got=test.speak(text,oracle(frames))
        events.append(dict(case=label,passed=got['response_frames']==expected and got['world_unchanged'],event=got))
    inv={'op':'init','owner':'i','item':'cups','quantity':12}
    goal={'op':'current','owner':'i','item':'cups'}
    test.dialogue.world=[inv]
    result=test.speak('How many cups do I have?',oracle(inventory_ops=[goal]),independent={'objective':goal})
    native=result['inventory_diagnostic']['trial'].get('native',{})
    events.append(dict(case='inventory',passed=native.get('status')=='EXECUTED' and native.get('answer')==12,event=result))
    passed=bool(first['response_frames']) and all(row['passed'] for row in events)
    sample=load(prepared/'study.json')
    from language093 import expanded,flatten,supervised,tokens
    import torch
    torch.manual_seed(93003)
    legacy=legacy_corpus()
    model=expanded(model,sample,protected_copy([*legacy['original'],*legacy['mechanical']])).eval()
    reverse=[]
    with torch.no_grad():
        for row in [next(r for r in sample if r['family']==f and r['speaker']=='tril')
                    for f in ('social_response','identity_response','competency_response','response','uncertainty')]:
            loss=supervised(model,flatten(row['frames']),tokens(row['text']),'@rev',model.context(None))
            realized=model.realize_frames(row['frames'])
            reverse.append(dict(target=row['frames'],training_pair_transportable=bool(torch.isfinite(loss)),
                                realized=realized,verified=bool(realized) and model.hypotheses(realized,'tril')['frames']==row['frames']))
    passed=passed and all(r['training_pair_transportable'] for r in reverse)
    write(pre/'summary.json',dict(passed=passed,targets=events,reverse=reverse,
        reverse_baseline_limitation='New response primitives have no learned realization in the historical checkpoint.'))
    emit('PREFLIGHT',passed=passed,oracle_cases=len(events),reverse=reverse)
    if not passed:
        raise RuntimeError(f'Native preflight failed. See {pre / "summary.json"}')


def session(core,base,folder,model,records=None,route='integrated'):
    return Contact(core,base,folder,inventory() if records is None else records,model,route)


def evaluation_cases(core,base,model,rows,folder,records):
    scored=[]
    for row in rows:
        family=row['family']
        dialogue=session(core,base,folder/row['id'],model,records)
        if family=='inventory':
            dialogue.dialogue.world=list(row['background'])
            event=dialogue.speak(row['text'])
            result=event.get('interpretation',{})
            native=result.get('native',{})
            predicted=event['hypotheses']['inventory']
            expected=[*row['background'],*(op for op in row['operations'] if op['op'] not in ('initial','current'))]
            verified=(native.get('status')=='EXECUTED' and native.get('answer')==reference(row)
                      and event['verified_world']==expected)
            scored.append(dict(id=row['id'],family=family,exact=predicted==row['operations'],
                               grounded=predicted==row['operations'] and verified,event=event))
            continue
        prefix=None
        if family in ('memory','correction') or (family=='information' and row['frames'][0][0]=='@ask'):
            prefix=dialogue.speak(row['initial'])
        event=dialogue.speak(row['text'])
        expected=[]
        for tag,*args in row['frames']:
            if tag=='@contact':
                expected.append([tag,*args])
            elif args[-1]=='@identity':
                expected.append(['@read','@self','@identity','tril-nexus'])
            elif args[-1] in ('@skills','@limits'):
                expected.extend(['@claim',r['status'],r['id']] for r in records if r['group']==args[-1])
            else:
                value=row['changed'] if tag=='@correct' else row['value']
                expected.append(['@read','@user',row['key'],value])
        exact=event['hypotheses']['frames']==row['frames']
        meaning=event['response_frames']==expected
        scored.append(dict(id=row['id'],family=family,exact=exact,meaning=meaning,
                           grounded=exact and meaning and event['realized'] and event['world_unchanged'],
                           expected=expected,prefix=prefix,event=event))
    return scored


def dynamic(core,base,model,folder,fit_path,emit):
    records=inventory()
    utterance='Describe the skills you have already acquired.'
    left=session(core,base,folder/'mutation-first',model,[records[0]])
    right=session(core,base,folder/'mutation-second',model,[records[1]])
    empty=session(core,base,folder/'empty',model,[])
    a,b,c=(d.speak(utterance) for d in (left,right,empty))
    a_gold=[['@claim',records[0]['status'],records[0]['id']]]
    b_gold=[['@claim',records[1]['status'],records[1]['id']]]
    def verified(event,expected):
        return event['response_frames']==expected and event['realized'] and event['world_unchanged']
    q='Which value is my marker?'
    scope=folder/'persistent'
    one=session(core,base,scope,model)
    other=session(core,base,folder/'substitution',model)
    received=one.speak('My marker is quartz.')
    substituted=other.speak('My marker is jade.')
    old=one.speak(q)
    different=other.speak(q)
    revise=one.speak('I need to correct my marker to cedar.')
    current=one.speak(q)
    receipt=folder/'restart.json'
    command=[sys.executable,'-u','-B',str(Path(__file__).with_name('run.py')),'--mode','reopen',
             '--fit-dir',str(fit_path),'--device','cpu','--session',str(scope),'--query',q,'--out',str(receipt)]
    child=subprocess.run(command,cwd=Path(__file__).resolve().parents[1],check=False)
    reopened=load(receipt) if child.returncode==0 and receipt.is_file() else {}
    expected=lambda value:[['@read','@user','marker',value]]
    results=dict(
        competency_mutation=verified(a,a_gold) and verified(b,b_gold) and a['response']!=b['response'],
        empty_evidence=verified(c,[['@missing','@self','@skills']]),
        conversational_substitution=verified(old,expected('quartz')) and verified(different,expected('jade')),
        correction=verified(current,expected('cedar')) and verified(old,expected('quartz')),
        process_restart=bool(reopened) and reopened['pid']!=os.getpid() and verified(reopened['event'],expected('cedar')),
        isolation=all(e['world_unchanged'] for e in (a,b,c,received,substituted,old,different,revise,current)))
    write(folder/'dynamic.json',dict(gates=results,mutation=[a,b,c],
          dialogue=[received,substituted,old,different,revise,current],restarted=reopened,command=command))
    emit('DYNAMIC',**results)
    return results


def examine(release,core,base,lexical,family,head,folder,fit_path,prepared,emit):
    run=load(fit_path/'training.json')
    exam_file=prepared/'exam.json'
    if run['training_pid']==os.getpid() or sha(exam_file)!=run['exam']:
        raise ValueError('Cold exam custody check failed')
    selected=run['selection']
    model,_=restore(Path(selected['path']),core,selected['sha256'])
    model.eval()
    write(folder/'custody.json',dict(pid=os.getpid(),training_pid=run['training_pid'],exam=run['exam'],selection=selected))
    rows=load(exam_file)
    scores=evaluation_cases(core,base,model,rows,folder/'scenes',inventory())
    write(folder/'independent-exam.json',scores)
    totals={}
    for row in scores:
        result=totals.setdefault(row['family'],dict(semantic=0,grounded=0,total=0))
        result['semantic']+=row['exact']
        result['grounded']+=row['grounded']
        result['total']+=1
    d=folder/'dynamic'
    d.mkdir()
    dyn=dynamic(core,base,model,d,fit_path,emit)
    displayed=session(core,base,folder/'motivating-regressions',model)
    write(folder/'motivating-regressions.json',[displayed.speak(text) for text in REGRESSIONS])
    access=release.run_architecture(core,base,lexical,family,lambda stage,row:emit(stage,**row),head)
    prior=folder/'retention'
    prior.mkdir()
    original,advisory=guarded_interpreter(core,model,emit)
    core.interpret=advisory
    try:
        retained=release.old.retention(core,prior)
    finally:
        core.interpret=original
    from metrics092r1 import measure
    old_r4,_=holdout()
    old_r1=load(R1/'prepared/exam.json')
    language={}
    baseline=parent(core)
    for label,examples in [('091R4',old_r4),('092R1',old_r1),('092',load(OLD_PREP/'exam.json'))]:
        # R1 scoring of a pure inventory stream remains the original typed comparator.
        original_profile=measure(baseline,core,base,examples)
        checked=[]
        for row in examples:
            proposal=model.hypotheses(row.get('text') or row['seed'])['inventory']
            checked.append(dict(id=row['id'],expected=row['operations'],predicted=proposal,
                                exact=proposal==row['operations']))
        losses=[r['id'] for r,p in zip(checked,original_profile['cases'],strict=True)
                if p['predicted']==p['expected'] and not r['exact']]
        language[label]=dict(parent=original_profile['total']['exact'],current=sum(r['exact'] for r in checked),
                             total=len(checked),regressed=losses)
        write(folder/f'linguistic-retention-{label}.json',dict(summary=language[label],cases=checked))
    native_ok=len(access)==11 and all(item['passed'] for item in access) and core.unchanged() and all(
        list(retained[k])==v for k,v in EXPECTED_RETENTION.items())
    general=[v for k,v in totals.items() if k!='inventory']
    rate=sum(v['grounded'] for v in general)/sum(v['total'] for v in general)
    isolation=all(row['event']['world_unchanged'] for row in scores if row['family']!='inventory')
    gates=dict(grounded=rate>=.80,families=all(v['grounded']/v['total']>=.75 for v in general),
               dynamic=all(dyn.values()),isolation=isolation,native_retention=native_ok,
               linguistic_retention=all(not v['regressed'] for v in language.values()))
    return dict(status='PARTIAL' if native_ok and isolation and rate>0 else 'FAIL',
                teacher_calls=0,promotion='NONE',human_exam='UNAVAILABLE',families=totals,
                general_grounded_rate=rate,gates=gates,dynamic=dyn,access=access,native_retention=retained,
                linguistic_retention=language)
