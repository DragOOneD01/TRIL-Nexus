"""Permanent access regressions with fault injection only at the linguistic boundary."""


def inventory(owner,item,attribute,amount):
    return dict(op='init',owner=owner,item=item,attribute=attribute,quantity=amount)


def objective(owner,attribute='red',op='current'):
    return dict(op=op,owner=owner,item='apples',attribute=attribute)


def initial(*ops,alternatives=(),confidence=None):
    def collect(_text,_store,state,_statement):
        return (dict(status='UNRESOLVED',operations=list(ops),hypotheses=list(alternatives),
                     confidence=confidence,provenance='linguistic_fault_fixture'),state)
    return collect


def observed_numbers(receipt):
    return {x.get('native',{}).get('answer') for x in receipt.get('attempts',[])
            if x.get('native',{}).get('status')=='EXECUTED'}


def run(core,base,emit):
    world=[inventory('aster','apples','red',7),inventory('aster','apples','green',11),
           dict(op='sub',owner='aster',item='apples',attribute='red',quantity=2)]
    query='How many red apples does Aster have left?'
    correct=objective('aster')
    incorrect=objective('aster','green')
    original=list(world)
    results=[]

    def gate(name,text,checks,*,state=world,collector=None,independent=None):
        reading,after=core.interpret(text,base,state,collector=collector,independent=independent)
        receipt=reading['residual']
        access=receipt['access']
        native=bool(access['paths']) and len(access['paths'])==len(access['ready'])
        verified=dict(actual_frontier_access=native,caller_evidence_unchanged=state==(
            original if state is world else []))
        verified.update(checks(reading,receipt,after))
        result=dict(id=name,text=text,checks=verified,passed=all(verified.values()),
                    interpretation=reading,world_unchanged=state==after)
        results.append(result)
        emit('ARCHITECTURAL_GATE',result)

    def repaired(reading,receipt,after):
        return dict(original_and_revision_executed={5,11}<=observed_numbers(receipt),
                    access_to_recovery=receipt['recovery_invocation']['accessible'],
                    correct_choice=reading['status']=='EXECUTED' and reading['native']['answer']==5 and
                                   reading['operations']==[correct],world_preserved=after==world)

    gate('unique_incorrect',query,repaired,collector=initial(incorrect))
    gate('high_confidence_incorrect',query,repaired,collector=initial(incorrect,confidence=.9999))

    wrong=inventory('depot','red','boxes',12)
    requested=dict(op='current',owner='depot',item='boxes',attribute='red')
    text='In a Depot are 12 boxes red. How many red boxes are in the Depot?'
    gate('attribute_object_inversion',text,lambda o,r,w:dict(
        role_conflict=any(x.get('kind')=='role_type_conflict' for clause in r['proposals']
                          for cand in clause['suggestions'] for x in cand.get('issues',[])),
        recovery_access=r['recovery_invocation']['accessible'] and any(
            call['contract']=='residual_role_pointer' for call in r['hrl_calls']),
        admits_native_revision=12 in observed_numbers(r),
        correct_binding=o['status']=='EXECUTED' and o['operations']==[
            inventory('depot','boxes','red',12),requested]),state=[],collector=initial(wrong,requested))

    def route_parser(_t,_s,state,_st):
        return dict(status='UNRESOLVED',relation_candidates=[
            dict(edges=[[1,0],[2,1]],query=[0,2,2],complete=True)]),state
    gate('reversed_relation','Read the certified directed scene and test reachability.',
         lambda o,r,w:dict(both_routed_natively=len(r['relation_trials'])==2 and all(
             x['trace'].get('injection') for x in r['relation_trials']),
             recovered=o['native_relation']==dict(status='ANSWER',distance=2),
             original_disagrees=r['relation_trials'][0]['native']['status']=='UNREACHABLE',
             no_mutation=not w),state=[],collector=route_parser,
         independent=dict(tokens=['Alder','Birch','Cedar'],
                          relation=dict(edges=[[0,1],[1,2]],query=[0,2,2],complete=True)))

    gate('competing_interpretations','How many red apples does Aster have at that point?',
         lambda o,r,w:dict(two_executions={5,7}<=observed_numbers(r),
                           no_unconditional=o['status']=='UNRESOLVED',world_preserved=w==world),
         collector=initial(correct,alternatives=[ [objective('aster',op='initial')] ]))

    def independent_access(o,r,w):
        probe=r['snapshot']
        return dict(independent_state_passed=r['access']['supplied']['verified_inventory']==world,
                    actual_native_snapshot=probe['native']['status']=='EXECUTED' and probe['native']['answer']==5
                                           and bool(r['hrl_calls']),
                    no_unconditional=o['status']=='UNRESOLVED',world_preserved=w==world)

    gate('empty_parser','Please examine that evidence.',independent_access,collector=initial())

    def fail(_t,_s,_w,_st):
        raise ValueError('Injected linguistic collection failure')

    gate('parser_exception','Please reconsider those facts.',lambda o,r,w:dict(
        independent_access(o,r,w),caught=r['collection_error']['error']=='ValueError'),collector=fail)

    gate('unknown_fragment','Aster gloams.',lambda o,r,w:dict(
        independent_access(o,r,w),fragment_visible=bool(r['proposals'][0]['unresolved'])),collector=initial())

    def contradiction(o,r,w):
        return dict(native_rejection=any(x.get('native',{}).get('reason')=='inventory underflow'
                                         for x in r['attempts']),
                    no_unconditional=o['status']=='UNRESOLVED',world_preserved=w==world)

    gate('contradiction_after_execution','Aster eats six red apples. How many red apples does Aster have left?',
         contradiction,collector=initial(dict(op='sub',owner='aster',item='apples',
                                               attribute='red',quantity=6),correct))

    gate('correct_existing',query,lambda o,r,w:dict(
        native_answer=o['status']=='EXECUTED' and o['native']['answer']==5,
        preserved=o['operations']==[correct] and r['outcome']=='preserved',
        no_mutation=w==world))

    gate('insufficient_evidence','How many gold apples does Aster have left?',lambda o,r,w:dict(
        no_unconditional=o['status']=='UNRESOLVED',world_preserved=w==world,
        unresolved=any(x.get('issue',{}).get('kind')=='missing_world_knowledge'
                       for x in r['attempts'])))
    return results
