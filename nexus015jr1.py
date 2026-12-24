"""015JR1: typed measurement grounding and English realization, no new model.

Uses the original 015J network, Academy encoder, 010 memory, 012 investigator,
013A transport and acquired formal procedures with HLR branch selection.
The new finite token grammar is an exploratory adapter, not neural language
understanding or a general entailment checker. A bare scalar never proves age.
No external LLM, source answer key or benchmark question embedded.
"""
import argparse, itertools, json, re, time, traceback, zipfile
from pathlib import Path
import nexus015j as j
ir3=j.ir3;c=j.c;CHECK=j.CHECK

# Small general-purpose typed interface, not acquired world knowledge.
# These lexical categories only propose interpretations. No conversion factors.
DIMENSIONS={u:d for d,units in {
    'time':'second minute hour day week month year decade century',
    'length':'millimeter centimeter meter kilometer inch foot yard mile',
    'mass':'gram kilogram milligram pound ounce tonne',
    'volume':'liter litre milliliter gallon cup',
    'money':'dollar euro cent',
    'temperature':'degree',
}.items() for u in units.split()}
PAST={'was','were','had','held','contained','weighed','measured','stood','cost','owned'}
PRESENT={'am','is','are','has','have','holds','contains','weighs','measures','stands','costs','owns'}
FAMILY={v:f for f,vs in {'copula':'was were am is are','possession':'had has have owned owns','holding':'held holds','containment':'contained contains','weight':'weighed weighs','measure':'measured measures','standing':'stood stands','cost':'cost costs'}.items() for v in vs.split()}
PRONOUNS={'i','you','he','she','it','we','they'}
DETERMINERS={'the','a','an','my','your','his','her','its','our','their','this','that'}
BOUNDARY={'.','?','!',';',',','and','but','when','while','although','because','then','now'}
INTERVAL={'elapsed','passed','difference','interval','change','changed','increase','increased','decrease','decreased','older','younger','more','less','longer','shorter','long','ago','between','remaining'}
# Avoid treating additive/multiplicative or negated requests as a difference.
COMPETING={'total','sum','combined','product','times','multiply','ratio','average','mean','percent','percentage','double','twice'}
NEGATION={'not','never','no','neither','cannot',"n't"}

def tokens(text,sem):return list(sem.tokenize(text))
def unit(w):return j.singular(w) if isinstance(w,str) else None

def frame(q,sem):
    # Only the actual interrogative clause, not narration, specifies the goal.
    f=j.focus(q);ts=tokens(f,sem);ws=set(ts);units=[];qual=[]
    for k,t in enumerate(ts):
        u=unit(t)
        if u not in DIMENSIONS:continue
        units.append(u)
        # Coordinated modifiers immediately before a unit: e.g. X and Y units.
        if k>=3 and ts[k-2] in ('and','or') and all(t.isalpha() and t not in j.STOP and t not in INTERVAL and t not in COMPETING for t in (ts[k-3],ts[k-1])):
            qual.extend((ts[k-3],ts[k-1]))
    units=list(dict.fromkeys(units));qual=list(dict.fromkeys(qual))
    ds=sorted({DIMENSIONS[u] for u in units})
    markers=sorted(ws&INTERVAL);competing=sorted(ws&COMPETING)
    return dict(text=f,tokens=ts,units=units,dimensions=ds,qualifiers=qual,interval_markers=markers,competing=competing,negated=bool(ws&NEGATION),interval_candidate=bool(markers and not competing and not ws&NEGATION),elapsed_candidate=bool(ws&{'elapsed','passed','ago','long'} and ds==['time']))

def measurements(q,sem):
    """Propose a subject/property/time binding, preserving source token spans.
    Strict local grammar; no coreference resolution beyond exact subject match.
    Do not silently bind a number in an unrelated subordinate clause.
    """
    ts=tokens(q,sem);out=[]
    for a in j.quantities(q,sem,False):
        if not a['explicit']:continue
        k=a['start'];v=k-1
        # Number immediately after measurement/copular verb, or 'at' after verb.
        if v>=0 and ts[v]=='at':v-=1
        if v<1 or ts[v] not in PAST|PRESENT:continue
        s=v-1
        if ts[s] in PRONOUNS:subject=ts[s]
        elif ts[s].isalpha() and ts[s] not in j.STOP and ts[s] not in PAST|PRESENT:
            if s>=1 and ts[s-1] in DETERMINERS:s-=1
            subject=' '.join(ts[s:v])
        else:continue
        if set(ts[max(0,s-2):k])&NEGATION:continue
        # A bare value may be an age, a score, a label, etc. Preserve uncertainty.
        raw_unit=unit(a['unit']);raw_unit=None if raw_unit in {'before','earlier','later','previously','currently','today','yesterday','tomorrow','recently','ago'} else raw_unit;u=raw_unit if raw_unit in DIMENSIONS else None
        out.append(dict(id=len(out),value=a['value'],unit=u,raw_unit=raw_unit,dimension=DIMENSIONS.get(u),subject=subject,predicate=ts[v],predicate_family=FAMILY[ts[v]],tense='past' if ts[v] in PAST else 'present',span=' '.join(ts[s:a['end']]),token_range=[s,a['end']],bare=raw_unit is None))
    return out

def bindings(q,sem):
    f=frame(q,sem);ms=measurements(q,sem);out=[];rejected=[]
    for a,b in itertools.permutations(ms,2):
        why=[]
        if not f['interval_candidate']:why.append('NO_INTERVAL_INTENT')
        if a['subject']!=b['subject']:why.append('SUBJECT_MISMATCH')
        if (a['tense'],b['tense'])!=('past','present'):why.append('NO_PAST_PRESENT_ORDER')
        if a['unit']!=b['unit']:why.append('UNIT_MISMATCH')
        if a['predicate_family']!=b['predicate_family']:why.append('PROPERTY_FAMILY_MISMATCH')
        if (a['unit'] is None and not a['bare']) or (b['unit'] is None and not b['bare']):why.append('UNSUPPORTED_UNIT_OR_LABEL')
        if a['unit'] and f['units'] and a['unit'] not in f['units']:why.append('REQUEST_UNIT_MISMATCH')
        if a['bare'] and not (b['bare'] and a['subject'] in PRONOUNS and a['predicate_family']=='copula' and f['elapsed_candidate'] and len(f['units'])==1):why.append('UNBOUND_MEASUREMENT_PROPERTY')
        if a['value']>b['value']:why.append('SIGNED_OR_REVERSED_CHANGE_UNSUPPORTED')
        if why:rejected.append(dict(past=a['id'],present=b['id'],reasons=why));continue
        assumptions=['Both values describe the same property of the same subject.']
        if a['bare']:assumptions.append('The two bare values measure that subject in '+f['units'][0]+'s; the property is not explicitly stated.')
        out.append(dict(operation_symbol='-',arguments=[b['value'],a['value']],unit=a['unit'] or f['units'][0],past=a,present=b,status='CONDITIONAL_BINDING',assumptions=assumptions))
    # Multiple possible pairs must remain alternatives, not arbitrary decisions.
    return dict(frame=f,measurements=ms,candidates=out,rejected=rejected,unique=len(out)==1)

def grounded_calculations(q,sem,mem,nt,execute):
    b=bindings(q,sem);candidates=[];name=nt.get('-')
    for p in b['candidates'][:8]:
        event=dict(p,procedure=name,answer=None)
        if name not in mem:event['error']='Subtraction procedure unavailable'
        else:
            try:event.update(execute(name,p['arguments']));event['source_sha256']=mem[name].get('source_sha256')
            except Exception as exc:event['error']=str(exc)
        candidates.append(event)
    b['calculations']=candidates;return b

def goal_queries(q,sem,b):
    """Generate missing-relation search proposals from typed goal and modifiers.
    No facts, source titles, or conversion ratios supplied. Search is not proof.
    """
    f=b['frame'];ws=list(dict.fromkeys(j.words(f['text'],sem.tokenize)));dim=f['dimensions'];qual=f['qualifiers'];us=set(f['units'])
    context=[w for w in ws if unit(w) not in us and w not in INTERVAL and w not in COMPETING and w not in qual]
    proposed=[]
    def add(parts):
        s=' '.join(dict.fromkeys(parts)).strip()
        if len(s.split())>=2 and len(s)<=180 and s not in proposed:proposed.append(s)
    if len(dim)==1 and (qual or len(us)>1):
        add([*qual,*dim]);add([*context,*dim]);add([*qual,*f['units']]);add([*context,*qual,*dim]);add([*f['units'],*dim,'conversion'])
        for w in context[:3]:add([w,*dim]);add([w,*qual])
    # Generic fallback if typed frame is not supported. Never use irrelevant
    # retrieved titles as fresh goals; this prevents topic drift from decoys.
    extra=j.choose_queries(f['text'],sem,16)
    for s,_ in extra:add(s.split())
    scores=dict(sem.rank(f['text'],proposed))
    return [(s,scores.get(k)) for k,s in enumerate(proposed)]

def investigate_grounded(q,sem,net,policy,mem,b,query_limit,doc_limit):
    f=b['frame'];goals=goal_queries(q,sem,b);scope=c.digest(['015jr1-unverified-goal-retrieval',q]);sources={};searches=[];docs=[];errors=[];relations=[];attempted=set()
    # Both providers see each of the first typed goal proposals, budget permitting.
    for text,score in goals:
        for host in j.HOSTS:
            if len(searches)>=query_limit:break
            ev=dict(host=host,query=text,semantic_score=score);searches.append(ev);print('  [search]',host,text,flush=True)
            try:
                for e in net.search(host,text):
                    key=e['host']+':'+str(e['pageid']);sources.setdefault(key,e)
            except Exception as exc:ev['error']=str(exc)
        if len(searches)>=query_limit:break
    focus_words=j.lexical(f['text'],sem);qual=set(f['qualifiers']);dimensions=set(f['dimensions'])
    keys=list(sources);rr=dict(sem.rank(f['text'],[sources[k]['title']+' '+sources[k]['snippet'] for k in keys]));score={k:rr.get(n) for n,k in enumerate(keys)}
    def relevance(text):
        w=j.lexical(text,sem);dim={DIMENSIONS[t] for t in w if t in DIMENSIONS}
        comparison=any(dimensions&{DIMENSIONS.get(z['left']['unit']),DIMENSIONS.get(z['right']['unit'])} for z in j.ratios(text,sem))
        return (int(comparison),len(dim&dimensions),len(w&qual),len(w&focus_words))
    # Representation of goal compatibility, not replacement of original
    # Investigator. Within the ordered inventory its action is still selected
    # by 012R5/R6. No fabricated credibility or positive observations.
    keys=sorted(keys,key=lambda k:(relevance(sources[k]['title']+' '+sources[k]['snippet']),score[k] if score[k] is not None else -2),reverse=True)[:48]
    def fetch(k):
        attempted.add(k);print('  [read]',sources[k]['title'],flush=True)
        try:
            d=net.fetch(sources[k]);text=d.pop('text');ps=j.passages(text,sem)
            # Skip wiki navigation and table metadata, preserve raw bytes in 013A cache.
            ps=[p for p in ps if not p.lstrip().startswith(('|','{{','[[Category:','}}'))]
            local=[]
            for p in ps:
                for z in j.ratios(p,sem):
                    ds={DIMENSIONS.get(z['left']['unit']),DIMENSIONS.get(z['right']['unit'])}
                    if dimensions and not ds&dimensions:continue
                    z.update(source_url=d['source_url'],raw_sha256=d['raw_sha256'],title=d['title']);local.append(z)
            local=sorted(local,key=lambda z:relevance(z['text']),reverse=True)[:64]
            scores=dict(sem.rank(f['text'],[z['text'] for z in local]))
            for n,z in enumerate(local):z['semantic_score']=scores.get(n)
            relations.extend(local);d['comparison_hypotheses']=local;d['passages_scanned']=len(ps)
            top=sorted(ps,key=relevance,reverse=True)[:32];ranks=dict(sem.rank(f['text'],top));d['passages']=[dict(text=p,semantic_score=ranks.get(n)) for n,p in enumerate(top[:5])];docs.append(d)
            return None,'UNVERIFIED_TEXT_WITH_COMPARISON' if local else 'UNVERIFIED_TEXT_NO_COMPARISON_IN_SCOPE'
        except Exception as exc:errors.append(dict(source=k,error=str(exc)));return None,'ACQUISITION_FAILED'
    trace=policy(keys,scope,mem,fetch,doc_limit) if keys else None
    return dict(searches=searches,search_proposals=[dict(text=s,semantic_score=v) for s,v in goals],candidates=[sources[k] for k in keys],documents=docs,comparison_hypotheses=relations,errors=errors,investigation=trace,scope=scope)

def solve(q,sem,net,policy,mem,x,a):
    execute=lambda name,args:ir3.i.call(name,args,x.mem,x.select,a.steps,a.seconds_per_item)
    # Grounding failure must not block other evidence/inference routes.
    try:b=grounded_calculations(q,sem,x.mem,x.nt,execute)
    except Exception as exc:b=dict(frame=frame(q,sem),measurements=[],candidates=[],calculations=[],unique=False,error=str(exc))
    out=dict(status='HYPOTHESES',answer=None,grounding=b,reason='No general semantic entailment certificate.')
    # Preserve the original independent hypothesis route if grounding fails.
    # Avoid executing every unrelated operation after a unique successful binding.
    if not b['unique'] or not any(type(z.get('answer')) is int for z in b['calculations']) or a.diagnostic_baseline:
        fallback=lambda name,args:ir3.i.call(name,args,x.mem,x.select,min(a.steps,1000000),min(a.seconds_per_item,4))
        try:out['calculation_hypotheses']=j.candidate_calculations(q,sem,x.mem,x.nt,fallback)
        except Exception as exc:out['calculation_hypotheses']=dict(candidates=[],error=str(exc))
    else:out['calculation_hypotheses']=dict(candidates=[],status='SKIPPED_REDUNDANT_ENUMERATION')
    f=b['frame'];needs_external=not b['unique'] or not any(type(z.get('answer')) is int for z in b['calculations']) or len(f['qualifiers'])>=2 or len(f['units'])>1
    if needs_external and not a.offline:
        try:out.update(investigate_grounded(q,sem,net,policy,mem,b,a.query_limit,a.doc_limit))
        except Exception as exc:out['investigation_error']=str(exc)
    # Retain conditional conversion candidates only from structurally bound
    # base values. Unit frame equivalence remains unresolved; never promote.
    base=[]
    for p in b['calculations']:
        if type(p.get('answer')) is int:
            base.append(dict(p,semantic_score=None,label=' '.join(map(str,p['arguments']))+' '+p['unit']))
    try:out['composed_hypotheses']=j.compose_hypotheses(q,sem,dict(candidates=base),out.get('comparison_hypotheses',[]),x.nt,execute) if base else dict(candidates=[])
    except Exception as exc:out['composed_hypotheses']=dict(candidates=[],error=str(exc))
    if b['unique'] and len(base)==1:
        out['status']='PARTIAL_CONDITIONAL' if needs_external else 'CONDITIONAL_ANSWER';out['partial_answer']=dict(value=base[0]['answer'],unit=base[0]['unit'],assumptions=base[0]['assumptions'])
    # The legacy composer does not constrain the starting unit of each path.
    # Reject incompatible paths here, never certify the remaining analogies.
    comp=out.get('composed_hypotheses',{});valid=[];rejected=[]
    for p in comp.get('candidates',[]):
        edges=p.get('source_comparisons',[])
        if edges and p.get('base',{}).get('unit')==edges[0]['src']:valid.append(p)
        else:rejected.append(p)
    comp['candidates']=valid;comp['rejected_unit_mismatch']=rejected
    out['missing_external_relation']=bool(needs_external);out['offline']=a.offline;return out

def realize(out):
    """Faithful, deterministic English renderer. No new facts or reasoning."""
    if 'grounding' not in out:
        if out.get('status')=='ANSWER':return 'My result is '+str(out.get('answer',out.get('distance')))+'.'
        if 'skills' in out:return 'I have these procedures: '+', '.join(sorted(out['skills']))+'.'
        return 'I cannot answer this yet. '+str(out.get('reason',''))
    b=out['grounding'];partial=out.get('partial_answer');lines=[]
    if partial:
        p=b['calculations'][0];u=partial['unit'];n=partial['value'];a,z=p['arguments']
        if p['past']['bare']:lines.append('If the two values measure the same subject in '+u+'s, the elapsed interval is '+str(n)+' '+u+('' if n==1 else 's')+' ('+str(a)+' minus '+str(z)+').')
        else:lines.append('If the two measurements describe the same property, their difference is '+str(n)+' '+u+('' if n==1 else 's')+' ('+str(a)+' minus '+str(z)+').')
    elif b.get('calculations'):lines.append('I found several possible measurement bindings, but I cannot verify which one you intend.')
    else:
        lines.append('I could not establish a reliable relation between the quantities in your question.')
        alternatives=out.get('calculation_hypotheses',{}).get('candidates',[])
        if alternatives:lines.append('I explored '+str(len(alternatives))+' alternative calculations, but none has a verified interpretation.')
    if out.get('missing_external_relation'):
        q=b['frame']['qualifiers'];lines.append('I still need a justified relation'+(' between the '+ ' and '.join(q)+' measurement frames' if q else ' that addresses the unresolved part of the question')+'.')
        if 'searches' in out:lines.append('I made '+str(len(out['searches']))+' searches and retrieved '+str(len(out.get('documents',[])))+' documents.')
        rels=out.get('comparison_hypotheses',[])
        if rels:lines.append('I found '+str(len(rels))+' possible quantitative comparisons, but I have not verified that they apply to your question.')
        elif out.get('offline'):lines.append('Online investigation is disabled in this session.')
        elif out.get('investigation_error'):lines.append('My investigation was interrupted; the technical details are in the trace.')
        else:lines.append('I have not found a usable comparison.')
        plans=[p for p in out.get('composed_hypotheses',{}).get('candidates',[]) if p.get('status')=='CONDITIONAL_ONLY']
        if plans:
            lines.append('I have '+str(len(plans))+' conditional calculations, not certified answers. For example, if the retrieved comparison applies, the first candidate is '+str(plans[0]['value'])+' '+str(plans[0]['unit'])+'. I cannot certify the measurement frame or its applicability.')
    lines.append('This is a conditional interpretation, not a fully verified answer.' if partial else 'I am not ready to give a final answer.')
    return ' '.join(lines)

# Development fixtures deliberately use unrelated measurement questions.
# The renderer and grammar are deterministic; this is not a neural holdout.
def self_test():
    class S:
        memory={}
        def tokenize(self,t):return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*|[^\w\s]",t.lower())
        def rank(self,q,items):return [(k,0.0) for k in range(len(items))]
    sem=S();checks=[]
    def ck(name,v):checks.append((name,bool(v)))
    positive=[
        ('The tank held 18 liters. The tank holds 42 liters now. How many liters more?', [42,18]),
        ('I had 9 dollars. I have 23 dollars. What is the difference in dollars?', [23,9]),
        ('The cable measured 12 meters. The cable measures 19 meters now. How many meters longer?', [19,12]),
        ('She was 7 years. She is 21 years now. How many years elapsed?', [21,7]),
        ('We were 5. We are 11 now. How many years elapsed?', [11,5]),
        ('I am 28. I was 11 before. How many years elapsed?', [28,11]),
        ('I was twelve. I am twenty-five now. How many years elapsed?', [25,12]),
        ('The box weighed 4 grams. The box weighs 4 grams. What is the difference in grams?', [4,4]),
    ]
    negative=[
        'The tank held 18 liters. The barrel holds 42 liters. How many liters more?',
        'The tank held 18 liters. The tank holds 42 gallons. How many liters more?',
        'The tank held 18 liters. The tank held 42 liters. How many liters more?',
        'I had 9 dollars. I have 23 dollars. What is the total in dollars?',
        'I had 9 dollars. I have 23 dollars. What is the ratio?',
        'I was 12. I am 30. What is the product?',
        'I was 12. She is 30. How many years elapsed?',
        'I was 12. I am 30. What is the difference?',
        'I had 23 dollars. I have 9 dollars. What is the decrease in dollars?',
        'The tank held 18 liters. The tank holds 42 liters. How many meters longer?',
        'The tank held 18 liters. The tank holds 42 liters. What is the average?',
        'A quiet forest. What is its history?',
        'I had 9 apples. I have 23 apples. How many years elapsed?',
        'I had 9 dollars. I am 23 dollars. What is the difference?',
        'I had 9. I have 23. How many years elapsed?',
    ]
    for k,(q,args) in enumerate(positive):
        z=bindings(q,sem);ck('positive_'+str(k),z['unique'] and z['candidates'][0]['arguments']==args)
    for k,q in enumerate(negative):ck('negative_'+str(k),not bindings(q,sem)['candidates'])
    q='I had 9 dollars. I have 23 dollars. I have 28 dollars. What is the difference in dollars?';ck('ambiguity',len(bindings(q,sem)['candidates'])==2 and not bindings(q,sem)['unique'])
    fake={'sub':{'params':['n','m'],'source_sha256':'test'}};nt={'-':'sub'};calls=[]
    def run(name,args):calls.append((name,args));return dict(answer=max(0,args[0]-args[1]),steps=1)
    q=positive[0][0];z=grounded_calculations(q,sem,fake,nt,run);ck('execution',z['calculations'][0]['answer']==24 and calls==[('sub',[42,18])]);ck('source_hash',z['calculations'][0]['source_sha256']=='test');ck('missing_procedure',grounded_calculations(q,sem,{},nt,run)['calculations'][0]['answer'] is None)
    out=dict(grounding=z,partial_answer=dict(value=24,unit='liter'),missing_external_relation=False);ck('render', '24 liters (42 minus 18)' in realize(out) and 'conditional' in realize(out))
    q='The cable measured 12 meters. The cable measures 19 meters now. How many more meters in both metric and imperial meters?';z=bindings(q,sem);qs=goal_queries(q,sem,z);ck('frame_modifiers',z['frame']['qualifiers']==['metric','imperial']);ck('goal_queries',any('metric imperial length'==v for v,_ in qs));ck('no_literal_leak',all('12' not in v.split() and '19' not in v.split() for v,_ in qs))
    # Mock provider deliberately offers irrelevant material first. No fact is
    # certified just because a ratio-shaped span exists.
    class Net:
        def search(self,h,q):return [dict(host=h,pageid=1,title='Television drama',snippet='An actor and a cable.',query=q),dict(host=h,pageid=2,title='Length measurement',snippet='Three meters equal 300 centimeters.',query=q)]
        def fetch(self,e):return dict(e,source_url='fixture:'+str(e['pageid']),raw_sha256=e['host']+str(e['pageid']),text='Three meters equal 300 centimeters.' if e['pageid']==2 else 'An actor appeared on television.')
    observed=[]
    def policy(keys,scope,mem,fetch,budget):
        for k in keys[:budget]:observed.append((k,fetch(k)))
        return {'fixture':True}
    zz=investigate_grounded(q,sem,Net(),policy,None,z,4,2)
    ck('retrieval',len(zz['documents'])==2 and all(d['pageid']==2 for d in zz['documents']));ck('unknown_not_certified',all(t[1][0] is None for t in observed));ck('comparison_candidates',len(zz['comparison_hypotheses'])==2);ck('provider_budget',len(zz['searches'])==4)
    ck('renderer_no_fake_final', 'cannot answer' in realize({'status':'ABSTAIN','reason':'Unavailable'}))
    failed=[n for n,ok in checks if not ok];CHECK(not failed,'JR1 self-test failures: '+str(failed));print('JR1 SELF-TEST',len(checks),'PASS',flush=True);return len(checks)

def integrated_smoke(x,sem,a):
    """Generated operand holdout, not a held-out grammar/domain benchmark.
    Score the integrated adapter and actual acquired execution; compare original
    semantic-first ranking on the same small cases. Grader is never consulted
    by either candidate generator.
    """
    import random
    rng=random.Random(15101);rows=[]
    stems=[('The tank held {p} liters. The tank holds {n} liters. How many liters more?', 'liter'),('I had {p} dollars. I have {n} dollars. What is the difference in dollars?', 'dollar'),('The cable measured {p} meters. The cable measures {n} meters. How many meters longer?', 'meter'),('I was {p}. I am {n} now. How many years elapsed?', 'year')]
    execute=lambda name,args:ir3.i.call(name,args,x.mem,x.select,min(a.steps,1000000),min(a.seconds_per_item,4))
    for k in range(8):
        p=rng.randint(2,12);n=p+rng.randint(2,15);template,u=stems[k%len(stems)];q=template.format(p=p,n=n)
        z=grounded_calculations(q,sem,x.mem,x.nt,execute);b=j.candidate_calculations(q,sem,x.mem,x.nt,execute);first=b['candidates'][0] if b['candidates'] else {};candidate=z['calculations'][0] if z['unique'] and z['calculations'] else {}
        expected=dict(procedure=x.nt.get('-'),arguments=[n,p],answer=n-p,unit=u)
        def correct(v):return all(v.get(key)==expected[key] for key in ('procedure','arguments','answer'))
        rows.append(dict(input=q,expected=expected,grounded=candidate,baseline_top=first,grounded_correct=correct(candidate),baseline_top_correct=correct(first)))
    return dict(cases=len(rows),grounded_correct=sum(r['grounded_correct'] for r in rows),baseline_top_correct=sum(r['baseline_top_correct'] for r in rows),details=rows,note='Generated operands on development grammar templates; baseline top is an unverified hypothesis, not a committed answer. Not independent natural language generalization.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015JR1-SEMANTIC-GROUNDING'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION'));p.add_argument('--global-run',type=Path,default=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--query-limit',type=int,default=12);p.add_argument('--doc-limit',type=int,default=8);p.add_argument('--self-test',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--diagnostic-baseline',action='store_true');a=p.parse_args();n=self_test()
    if a.self_test:return
    CHECK(2<=a.query_limit<=16 and 2<=a.doc_limit<=12,'invalid web budget');a.run.mkdir(parents=True,exist_ok=False);r=dict(stage='NEXUS-015JR1',status='ERROR',self_tests=n,weight_updates=0,new_parameters=0,turns=[]);net=j.Network(a.run/'documents',a.query_limit+a.doc_limit);t=time.monotonic()
    try:
        x=ir3.ready(a,r);sr=c.read(a.global_run/'summary.json');CHECK(sr['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and sr['protected_unchanged'] and all(sr['gates'].values()),'IR3 not validated');journal=a.global_run/'epistemic_memory.jsonl';CHECK(journal.is_file() and c.sha(journal)==sr['snapshot_reuse']['journal_sha256'],'missing or changed global journal');r['protected_before'].update({str(journal):c.sha(journal),str(a.global_run/'summary.json'):c.sha(a.global_run/'summary.json'),str(Path(j.__file__)):c.sha(Path(j.__file__))});mem=ir3.EvidenceMemory.restore(x.mod,journal);sem=j.Semantic(a,x,r);pubs,choose,post=ir3.policies(a,x)
        def policy(keys,scope,mem,fetch,budget):return ir3.adaptive(keys,scope,mem,pubs,choose,post,fetch,budget,exhaustive=True)
        r['integrated_smoke']=integrated_smoke(x,sem,a);print('GROUNDING SMOKE',r['integrated_smoke']['grounded_correct'],'/',r['integrated_smoke']['cases'],'baseline top',r['integrated_smoke']['baseline_top_correct'],flush=True)
        print('TRIL / English. Typed measurement hypotheses; derived search terms sent to Wikimedia unless --offline. Conditional results are not verified answers. quit to exit.',flush=True)
        for turn in range(100):
            try:q=input('You > ').strip()
            except (EOFError,KeyboardInterrupt):break
            if q.lower() in ('quit','exit'):break
            if not q:continue
            try:
                CHECK(len(q)<=2000,'input too long');net.budget=net.calls+a.query_limit+a.doc_limit
                if q.startswith('graph '):out=ir3.graph_command(q[6:],x,a)
                elif q.startswith('english '):out=ir3.english_command(q[8:],x,a)
                else:
                    out=ir3.command(q,x.mem,x.nt,x.select,a.steps,a.seconds_per_item)
                    if out['status'] in ('CLARIFY','UNKNOWN'):
                        prior=out;out=solve(q,sem,net,policy,mem,x,a);out['initial_interface_result']=prior
            except Exception as exc:out=dict(status='ABSTAIN',reason=str(exc),traceback=traceback.format_exc())
            spoken=realize(out);r['turns'].append(dict(input=q,output=out,english_realization=spoken));print('TRIL > '+spoken,flush=True);c.write(a.run/'human_session.json',r['turns']);mem.save(a.run/'epistemic_memory.jsonl')
        r['status']='HUMAN_SESSION_COMPLETE'
    except Exception as exc:r.update(error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['network']=net.trace;r['seconds']=time.monotonic()-t
        if 'protected_before' in r:
            r['protected_after']={q:c.sha(q) if Path(q).is_file() else None for q in r['protected_before']};r['protected_unchanged']=r['protected_after']==r['protected_before'];
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for path in a.run.rglob('*'):
                if path.is_file():z.write(path,path.relative_to(a.run))
            z.write(Path(__file__),'source/'+Path(__file__).name);z.write(Path(j.__file__),'source/'+Path(j.__file__).name)
        print(r['status'],'REPORT',out,flush=True)
    if r['status']!='HUMAN_SESSION_COMPLETE':raise SystemExit(1)
if __name__=='__main__':main()
