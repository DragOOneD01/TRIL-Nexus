"""Public inference only. Gets a typed request and never imports the examiner."""
from collections import Counter
import time

from bridge081 import execute
from cognition081r4 import bind_branch, compose, investigate, localized_feedback, normalized
from decoder081r4 import Session

ARMS=('greedy','alternatives','binding','verification','recovery','composition',
      'integrated','without-r6','shuffled','withheld','regeneration')
EMPTY=dict(ids=[],tokens=[],pointers=[],partial=[],frames=[],score=0.,terminated=False)


def prepare(model,request):
    session=Session.open(model,request['text'])
    if session is None:
        return None,None,[dict(EMPTY)],False
    forced=session.ids_for(request['seed']) if request.get('seed') else None
    original=session.extend(forced or ())
    fork,candidates=session.shortlist(original)
    return session,fork,candidates,bool(forced)


def preserves(initial,revised,facts,scope):
    protected=Counter(f for f in normalized(initial['frames'] or [r['frame'] for r in initial['partial']])
                      if f in normalized(facts+scope))
    return not (protected-Counter(normalized(revised['frames'])))


def assess(cognitive,request,prepared,arm,*,shuffled_source=None):
    begin=time.monotonic()
    session,fork,candidates,injected=prepared
    initial=candidates[0]
    facts=[tuple(f) for f in request['facts']]
    scope=[tuple(f) for f in request['scope']]
    observed=list(facts)
    called_scope=list(scope)
    closed=request['closed']
    if arm=='withheld':
        facts,scope,observed,called_scope,closed=[],[],[],[],False
    elif arm=='shuffled':
        alternate=shuffled_source or {}
        observed=[tuple(f) for f in alternate.get('facts',[])]
        called_scope=[tuple(f) for f in alternate.get('scope',[])]
        closed=bool(alternate.get('closed'))
    case=request['id']
    history=dict(fork=fork,controlled_seed_used=injected,branch_count=len(candidates),
                 alternatives=candidates,arm=arm,recovery_iterations=0)
    selected=initial
    status='HYPOTHESIS' if initial['frames'] and initial['frames']!=[('@unknown',)] else 'UNRESOLVED'
    evaluated=0
    if arm=='alternatives':
        selected=max(candidates,key=lambda p:(bool(p['frames']),p['score']))
        status='HYPOTHESIS' if selected['frames'] and selected['frames']!=[('@unknown',)] else 'UNRESOLVED'
    if arm not in ('greedy','alternatives'):
        index,observations=investigate(cognitive,candidates,observed,called_scope,closed,case)
        history['evidence']=observations
        history['observed_frames']=observed
        history['observed_scope']=called_scope
        history['evidence_source']=shuffled_source['id'] if arm=='shuffled' and shuffled_source else case
        evaluated=len(candidates)
        selected=dict(EMPTY)
        status='UNRESOLVED'
        if index is not None and candidates[index]['frames']:
            choice=candidates[index]
            mode=arm if arm in ('binding','verification') else 'recovery'
            verified,proof=bind_branch(cognitive,index,len(candidates),case,mode)
            history['binding']=proof
            history['localization']=dict(fork=fork,initial=initial['tokens'],proposed=choice['tokens'])
            if verified and preserves(initial,choice,facts,scope):
                selected=choice
                status='SUPPORTED_HYPOTHESIS'
                if session is not None and index!=0 and arm in ('integrated','without-r6','shuffled','withheld','regeneration'):
                    history['recovery_iterations']=1
                    edited,ranking=session.feedback_rank(fork,initial,candidates,[0.]*6)
                    if arm!='without-r6':
                        signal,trace=localized_feedback(cognitive,index,case)
                        history['r6']=trace
                        if signal is not None:
                            edited,ranking=session.feedback_rank(fork,initial,candidates,signal)
                            if arm=='regeneration':
                                edited=session.memory+session.model.revision(session.memory.new_tensor(signal))[None,None,:]
                    history['localized_feedback']=ranking
                    branch=ranking['revised_rank'][0]
                    prefix=() if arm=='regeneration' else candidates[branch]['ids'][:fork+1]
                    suffix=session.extend(prefix,memory=edited)
                    updated=[*candidates]
                    updated[branch]=suffix
                    winner,review=investigate(cognitive,updated,observed,called_scope,closed,case)
                    history['revision_review']=review
                    if winner==branch and suffix['frames'] and preserves(choice,suffix,facts,scope):
                        confirmed,check=bind_branch(cognitive,branch,len(candidates),case,'recovery')
                        history['revision_binding']=check
                        if confirmed:
                            selected=suffix
                    history['revised_suffix']=suffix
    # Keep independently attested clauses even when the complete proposal is undecided.
    partial=[r for r in initial['partial'] if normalized([r['frame']])[0] in normalized(facts+scope)]
    meaning=selected['frames']
    if not meaning and status=='UNRESOLVED':
        meaning=[r['frame'] for r in partial]
    if arm in ('composition','integrated','without-r6','shuffled','withheld','regeneration'):
        native,independent,dispatch=compose(cognitive,meaning,facts,scope,case)
        history['composition']=dispatch
    else:
        native=execute(cognitive,meaning,facts)
        independent=execute(cognitive,scope,facts)
    history.update(selected_status=status,retained_partial=partial,native=native,independent=independent,
                   initial=initial,selected=selected,used_frames=meaning,hypotheses_evaluated=evaluated,
                   elapsed_seconds=time.monotonic()-begin)
    return history
