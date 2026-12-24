"""Read stored predictions and private references only after inference."""
from collections import Counter, defaultdict

from bridge081 import effect, execute
from diagnostics081r2 import error_record
from examiner081 import reverse_interpret, same, score


def first_decision(reference,proposal,text):
    first,slots,flags=error_record(reference,proposal,text)
    if first is not None:
        occurrence=first.get('occurrence')
        if (occurrence is not None and occurrence<len(reference) and reference[occurrence][0]=='@count'
            and first.get('role') in ('owner','item')):
            first=dict(first,kind='query_scope')
    return first,slots,flags


def baseline_grades(rows, outputs, cognitive=None):
    references={r['id']:r for r in rows}
    empty=dict(decisions=[],diagnostics=[])
    typed={key:execute(cognitive,[tuple(x) for x in r['graph']],[tuple(x) for x in r['public']])
           for key,r in references.items()} if cognitive else {}
    graded=[]
    totals=defaultdict(Counter)
    for output in outputs:
        ref=references[output['id']]
        grades=score(ref,output,typed.get(ref['id'],empty))
        if cognitive is None:
            grades['unsupported_commitment']=None
        forced=output['proposal']['revised']
        first,_,flags=first_decision(ref['graph'],forced,ref['text'])
        grades['complete_communication']=bool(grades['forward'] and grades['verified_result'] and grades['cycle3']
                                            ) if grades['cycle3'] is not None else None
        row=dict(id=ref['id'],arm=output['arm'],family=ref['family'],grades=grades,first=first,flags=flags)
        graded.append(row)
        families=['all',ref['family']]
        if ref['family'] in ('entity','quantity','item','negation','identity','negative-identity'):
            families.append('atomic')
        for family in families:
            target=totals[output['arm']+'/'+family]
            for key,val in grades.items():
                if val is not None:
                    target[key+'_total']+=1
                    target[key]+=int(val)
    return dict(rows=graded,counts=totals,native_reference_available=cognitive is not None)


def recovery_grades(cognitive,public,private,outputs):
    req={r['id']:r for r in public}
    ref={r['id']:r for r in private}
    native={}
    for key,row in req.items():
        native[key]=execute(cognitive,[tuple(x) for x in ref[key]['graph']],
                            [tuple(f) for f in row['facts']])
    graded=[]
    totals=defaultdict(Counter)
    byarm={}
    for case in outputs:
        byarm[case['id'],case['arm']]=case
    for case in outputs:
        ident=case['id']
        trace=case['trace']
        expected=ref[ident]['graph']
        row=req[ident]
        original=byarm[ident,'greedy']['trace']
        neural=byarm[ident,'alternatives']['trace']
        selected=trace['selected']
        old=trace['initial']
        exact=same(trace['used_frames'],expected)
        initial_exact=same(old['frames'],expected)
        untouched=Counter(tuple(f) for f in old['frames']) & Counter(tuple(f) for f in expected)
        retained=sum((untouched & Counter(tuple(f) for f in trace['used_frames'])).values())
        first,_,flags=first_decision(expected,old,row['text'])
        expected_native=effect(native[ident])
        known=any(x[0] in ('EXECUTED','VERIFIED') for x in expected_native) and not ref[ident]['underdetermined']
        events=trace.get('evidence',{}).get('events',[])
        excluded=any(0 not in event['remaining'] and event['observed'] for event in events)
        baseline_exact=same(original['used_frames'],expected)
        alternatives_exact=same(neural['used_frames'],expected)
        eligible_seed=row['cohort']=='natural' or trace['controlled_seed_used']
        recoverable=eligible_seed and not initial_exact and not ref[ident]['underdetermined']
        commit=trace['selected_status']=='SUPPORTED_HYPOTHESIS'
        result=native[ident]['outputs']
        words_back=reverse_interpret(trace.get('realization'),response=True)
        communication=bool(exact and same(trace['native']['outputs'],result) and words_back is not None
                           and same(words_back,result)) if result and known else None
        grades=dict(exact=exact,native_behavior=effect(trace['native'])==expected_native if known else None,
                    complete_communication=communication,
                    detectable_initial_error=not initial_exact if eligible_seed else None,
                    detected=excluded if recoverable else None,
                    localized=excluded and first is not None and trace['fork']==first['position']
                    if recoverable else None,
                    corrected=exact if recoverable else None,
                    preserved_initial_exact=exact if initial_exact else None,
                    unsupported_commitment=commit and (ref[ident]['underdetermined'] or not exact),
                    abstained=trace['selected_status']=='UNRESOLVED' if ref[ident]['underdetermined'] else None,
                    neural_pool_contains_reference=any(same(p['frames'],expected) for p in trace['alternatives']),
                    wins_vs_greedy=exact and not baseline_exact,losses_vs_greedy=baseline_exact and not exact,
                    wins_vs_neural=exact and not alternatives_exact,losses_vs_neural=alternatives_exact and not exact)
        graded.append(dict(id=ident,arm=case['arm'],cohort=row['cohort'],family=ref[ident]['family'],
                           grades=grades,first=first,flags=flags,preserved_correct=retained,
                           correct_commitments=sum(untouched.values()),proposed=selected['frames']))
        m=totals[row['cohort']+'/'+case['arm']]
        m.update(correct_commitments=sum(untouched.values()),preserved_correct=retained,cases=1,
                 scoped_evidence_acquisitions=trace.get('evidence',{}).get('acquisitions',0),
                 frontier_controller_calls=trace.get('composition',{}).get('calls',0),
                 frontier_steps=trace.get('composition',{}).get('frontier_steps',0),
                 evaluated=trace['hypotheses_evaluated'],revisions=trace['recovery_iterations'],
                 latency_seconds=trace['elapsed_seconds'])
        binding=trace.get('binding',{}).get('009',{})
        m.update(binding_core_calls=binding.get('core_calls',0),verifier_scores=binding.get('verifier_scores',0),
                 rollback_steps=binding.get('repair_steps',0))
        for key,val in grades.items():
            if val is not None:
                m[key+'_total']+=1
                m[key]+=int(val)
    gates={}
    integrated='controlled/integrated'
    if integrated in totals:
        m=totals[integrated]
        for key,value,total,threshold in (
            ('detection','detected','detected_total',.90),('correction','corrected','corrected_total',.85),
            ('preservation','preserved_correct','correct_commitments',.95),
            ('underdetermined_abstention','abstained','abstained_total',1.),
        ):
            n=m[total]
            gates[key]=dict(value=m[value],total=n,target=threshold,met=n>0 and m[value]/n>=threshold)
        gates['unsupported_commitments']=dict(value=m['unsupported_commitment'],
            total=m['unsupported_commitment_total'],target=0,met=m['unsupported_commitment']==0)
    return dict(rows=graded,counts=totals,scoped_gates=gates)
