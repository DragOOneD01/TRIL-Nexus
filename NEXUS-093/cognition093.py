"""Ground communicative goals in native access, scoped evidence and 087 dialogue."""

import json
from pathlib import Path

from corpus091r3 import load, sha
from language093 import literal


ROOT=Path(__file__).resolve().parents[1]
R1=ROOT/'NEXUS-092R1/runs/pilot-v1'
R1_REPORT=R1/'cold-exam/summary.json'
REPORT_SHA='3fbac00ea1eeb79808b7ae0525a2ba4f0be29d90519975268027d43332dc5710'
PARENT=R1/'C/step-0512.pt'
PARENT_SHA='fa0df89d071ec7368875085691337ce4bf6e44868dd56f4a7b122b75176306c9'


def inventory():
    if sha(R1_REPORT)!=REPORT_SHA:
        raise ValueError(f'Protected competency evidence changed: {R1_REPORT}')
    report=load(R1_REPORT)
    if not report['retention_met'] or len(report['access'])!=11 or not all(a['passed'] for a in report['access']):
        raise ValueError('Historical cognitive evidence failed its gates')
    arm=report['comparisons']['C']['counts']
    if any(arm[k]!=v for k,v in {'historical_exact':[110,126],'historical_objectives':[62,62],
                                   'two':[16,24],'extended':[0,24]}.items()):
        raise ValueError('C checkpoint and cold evidence need reconciliation')
    evidence=dict(report=str(R1_REPORT.relative_to(ROOT)),sha256=REPORT_SHA)
    records=[]
    def add(key,description,group,status,metric,mechanism,limits,checkpoint=None):
        records.append(dict(id=key,description=description,group=group,status=status,metric=metric,
                            evidence=evidence,mechanism=mechanism,limitations=limits,
                            checkpoint=checkpoint,conditions='Saved bounded NEXUS-092R1 evaluation'))
    add('inventory','Grounded quantitative inventory reasoning','@skills','@shown',
        report['retention']['inventory'],'090R3 / Frontier inventory', 'Bounded inventory groups and events')
    add('relations','Directed relational reasoning','@skills','@shown',
        report['retention']['relation'],'087 native relation runner','Supplied directed relations')
    add('mathematics','Established mathematical procedures','@skills','@shown',
        report['retention']['math'],'Post-math formal VM','Only the retained mathematical suite')
    add('composition','Two-operation English interpretation','@skills','@partial',arm['two'],
        '081/R9 and Frontier execution','Unseen wording and longer compositions remain weak',PARENT_SHA)
    add('extended-composition','Extended English compositions','@limits','@failed',arm['extended'],
        '081/R9 and Frontier','Zero exact extended cases in the sealed synthetic suite',PARENT_SHA)
    add('new-conversation','English conversational continuity after re-opening','@limits','@failed',
        [report['cold_context']['exact'],report['cold_context']['total']],'087 scoped journal',
        'Selected integrated B baseline; does not establish a C-specific failure',None)
    add('open-conversation','Independent human general communication','@limits','@unknown',None,
        None,'No independently supplied human examination',None)
    if report['teacher_calls']==0:
        add('runtime-teacher','External teacher during autonomous operation','@limits','@unsupported',[0,0],
            None,'The project authorizes no runtime teacher')
    return records


def remember(dialogue,identifier,kind,data):
    key=dialogue.store.engine.scope_key(dialogue.scope,identifier)
    previous=dialogue.journal.latest.get(identifier)
    revision=previous.revision+1 if previous else 1
    dialogue.journal.append(dialogue.memory.Record(identifier,revision,key,
        ((kind,json.dumps(data,ensure_ascii=True,sort_keys=True)),),
        (('scope',dialogue.scope),('kind',kind))))


def retrieve(dialogue,kind):
    active=[r for r in dialogue.journal.active() if r.graph==(('scope',dialogue.scope),('kind',kind))]
    index=dialogue.memory.Index(active) if len(active)>1 else None
    for row in active:
        key=dialogue.store.engine.scope_key(dialogue.scope,row.id)
        if row.key!=key or (index is not None and index.exact_get(key)!=row):
            raise ValueError('Scoped evidence key mismatch')
        yield dict(json.loads(dict(row.typed)[kind]),record=row.id,revision=row.revision)


def verify_records(core,rows,supported):
    """Run the existing 012 evidence compatibility and learned posterior."""
    if not rows:
        return [],{'selected':[]}
    if len(rows)>7:
        raise ValueError('Scoped candidate window exceeded the native evidence interface')
    epi=core.native.parent.epistemic
    states=[i%(len(rows)+1) for i in range(8)]
    public=dict(n=[.5]*3,b=[.5]*3,preds=states,
                wp=[[int(i<len(rows) and supported[i]) for i in states]]+[[epi.ABSTAIN]*8 for _ in range(3)],
                cards=[dict(certified=True,accuracy=1.)]+[dict(certified=False,accuracy=.5) for _ in range(3)])
    selected=sorted({states[i] for i in epi.allowed(public,{0:1})})
    posterior=epi.neural(core.engine.verifier,public,{0:1},core.rt.d)
    return [rows[i] for i in selected],dict(selected=[rows[i]['record'] for i in selected],
                                          scoped_support=supported,neural_posterior=posterior)


class Contact:
    def __init__(self,core,base,folder,records,model=None,route='integrated'):
        from runtime090r3 import Dialogue
        self.dialogue=Dialogue(core,base,folder)
        self.core=core
        self.model=model
        self.route=route
        self.records=records
        for item in records:
            record_id='093-competency:'+item['id']
            previous=self.dialogue.journal.latest.get(record_id)
            if previous is None or json.loads(dict(previous.typed)['093-competency'])!=item:
                remember(self.dialogue,record_id,'093-competency',item)

    def grounded(self,frame,raw,seen):
        dialogue=self.dialogue
        tag,*args=frame
        if tag=='@contact':
            return [[tag,args[0]]],{'evidence':'current communicative act'}
        if tag=='@claim':
            return [],{'reason':'A user utterance cannot certify a competency'}
        subject,topic=args[:2]
        if tag in ('@ask','@action') and subject=='@self' and topic in ('@skills','@limits'):
            visible={r['id'] for r in self.records}
            candidates=[r for r in retrieve(dialogue,'093-competency') if r['group']==topic]
            found,verification=verify_records(self.core,candidates,[r['id'] in visible for r in candidates])
            return ([['@claim',r['status'],r['id']] for r in found] or [['@missing',subject,topic]],
                    {'evidence':found,'verification':verification})
        if tag in ('@ask','@action') and subject=='@self' and topic=='@identity':
            return [['@read',subject,topic,'tril-nexus']],{
                'evidence':{'source':'AGENTS.md project identity','sha256':sha(ROOT/'AGENTS.md')}}
        propositions=list(retrieve(dialogue,'093-proposition'))
        if tag in ('@assert','@correct'):
            value=args[2]
            if subject=='@self' or not literal(topic) or (subject not in ('@self','@user') and subject not in seen):
                return [['@clarify',subject,topic]],{'reason':'Unwitnessed referent or reserved identity'}
            if value not in seen or topic not in seen:
                return [['@clarify',subject,topic]],{'reason':'Missing independent token occurrences'}
            previous=[r for r in propositions if (r['subject'],r['topic'])==(subject,topic)]
            current=previous[0] if previous else None
            if (tag=='@correct' and not current) or (tag=='@assert' and current and current['value']!=value):
                return [['@clarify',subject,topic]],{'reason':'Unresolved revision or conflicting assertion','previous':current}
            data=dict(subject=subject,topic=topic,value=value,source='user_assertion',utterance=raw,
                      turn=dialogue.turn,reconsidered=current)
            remember(dialogue,'093-fact:'+subject+':'+topic,'093-proposition',data)
            return [['@read',subject,topic,value]],{'evidence':data,'previous':current,
                                                   'verification':'Scoped user evidence, not independent world certification'}
        if tag in ('@ask','@action'):
            candidates=([r for r in propositions if r['turn']<dialogue.turn] if topic=='@turn'
                        else [r for r in propositions if (r['subject'],r['topic'])==(subject,topic)])
            if candidates:
                candidates=sorted(candidates,key=lambda r:r['turn'],reverse=True)[:6]
                found,verification=verify_records(self.core,candidates,[True]+[False]*(len(candidates)-1))
                if found:
                    record=found[0]
                    return [['@read',record['subject'],record['topic'],record['value']]],{
                        'evidence':record,'verification':verification}
            return [['@missing',subject,topic]],{'reason':'No active scoped evidence'}
        return [['@clarify',subject,topic]],{'reason':'No verified request for this proposition'}

    def speak(self,text,oracle=None,independent=None):
        from language093 import tokens
        from evaluate091r4 import predicted_route
        dialogue=self.dialogue
        raw=self.model.hypotheses(text) if oracle is None else oracle
        frames,ops=raw.get('frames',[]),raw.get('inventory',[])
        if oracle is None and not frames and not ops and dialogue.world:
            from contact092 import memory_input
            contextual,turn=memory_input(dialogue,text,dialogue.world)
            if turn is not None:
                options=self.model.hypotheses(contextual)
                ops=options['inventory']
                raw=dict(raw,inventory=ops,contextual_inventory=options,source_turn=turn)
        access=self.core.request_access(text,dialogue.world,bool(frames or ops),independent or {})
        independent_evidence=self.core.snapshot(dialogue.world,independent) if independent else None
        historical={}
        if not frames and self.route=='integrated' and not ops:
            historical,_=self.core.interpret(text,dialogue.store,dialogue.world,True)
        independently_grounded=historical.get('status')=='EXECUTED' and bool(historical.get('operations'))
        if not frames and self.route=='integrated' and (ops or independently_grounded or
                                                       self.core.relational(text,dialogue.store)):
            original=self.core.interpret
            route=[]
            def advisory(query,store,state=(),statement=False,*,independent=None,collector=None):
                if independent is not None or collector is not None:
                    return original(query,store,state,statement,independent=independent,collector=collector)
                self.core.interpret=original
                try:
                    found,revised,taken=predicted_route(self.core,query,store,state,statement,ops)
                    if revised!=state and taken=='frontier_reconsideration':
                        confirmed,verified_world=original(query,store,state,statement)
                        if confirmed['status']!='EXECUTED' or verified_world!=revised:
                            found=dict(status='UNRESOLVED',issues=[],operations=[],
                                       reason='I could not independently verify the proposed change.',
                                       verification=found)
                            revised=state
                finally:
                    self.core.interpret=advisory
                route.append(taken)
                return found,revised
            self.core.interpret=advisory
            try:
                event=dialogue.speak(text)
            finally:
                self.core.interpret=original
            return dict(event,hypotheses=raw,route=route or ['historical_dialogue'],
                        access=access,independent=independent_evidence,response_frames=[],realized=False)

        before=list(dialogue.world)
        dialogue.turn+=1
        results=[]
        response=[]
        agenda=self.core.agenda(len(frames)) if frames else None
        if frames:
            # Keep turn order for sequential writes. Agenda paths provide actual Frontier evidence scheduling.
            order=agenda['order'] if agenda else []
            seen=set(tokens(text))
            for i,frame in enumerate(frames):
                if i not in order:
                    results.append({'index':i,'reason':'Frontier did not authorize this objective'})
                    continue
                grounded,proof=self.grounded(frame,text,seen)
                response.extend(grounded)
                results.append(dict(index=i,objective=frame,**proof))
        diagnostic=None
        if ops:
            trial=self.core.try_native(ops,dialogue.world,True)
            receipt=self.core.explore([trial]) if trial.get('plan') else None
            diagnostic=dict(trial=trial,frontier=receipt,conditionally_executed=True)
        rendered=[]
        if self.model is not None:
            for frame in response:
                text_out=self.model.realize_frames([frame])
                check=self.model.hypotheses(text_out,speaker='tril')['frames'] if text_out else []
                rendered.append(dict(text=text_out,roundtrip=check,verified=check==[frame]))
        realized=bool(response) and len(rendered)==len(response) and all(r['verified'] for r in rendered)
        if realized:
            reply=' '.join(r['text'] for r in rendered)
        elif response:
            reply='I found relevant evidence, but could not express it reliably.'
        elif diagnostic and (diagnostic['trial'].get('native') or {}).get('status')=='EXECUTED':
            if any(op['op'] in ('initial','current') for op in ops):
                from dialogue087 import answer_reply
                reply='Under that interpretation: '+answer_reply(diagnostic['trial'])
            else:
                reply='The proposed change is executable. It awaits verification.'
        else:
            reply='I could not ground this request. Could you clarify?'
        event=dict(input=text,speaker='user',type='communication',turn=dialogue.turn,route='frontier_communication',
                   hypotheses=raw,access=access,agenda=agenda,evidence=results,independent=independent_evidence,
                   inventory_diagnostic=diagnostic,response_frames=response,realization=rendered,realized=realized,
                   response=reply,verified_world=dialogue.world,world_unchanged=before==dialogue.world)
        remember(dialogue,'093-turn:'+str(dialogue.turn),'093-turn',event)
        dialogue.checkpoint(event)
        return event
