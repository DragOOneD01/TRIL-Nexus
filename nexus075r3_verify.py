"""Independent source accounting, native relation verification and VM replay."""
import torch
import nexus075r3_semantics as s
from nexus075r3_semantics import require, canon, words, key_of, vm
import nexus075r2_binding_verifier as parent

@torch.inference_mode()
def links(rt,ref,plan):
    # Source event -> slot is functional. Never encode arithmetic as graph distance.
    rows=[]
    for r in ref['rows']:
        if r['entity']:
            rows.append(r)
        elif r['op'] in ('+','-'):
            compatible=[v for v in ref['slots'].values() if v['property']==r['property']]
            if len(compatible)==1:
                rows.append(dict(r,entity=compatible[0]['entity']))
    got={r['id']:r for r in plan['rows']}
    keys=list(dict.fromkeys(key_of(r) for r in rows+plan['rows']))
    if not rows or len(rows)+len(keys)>16:
        return []
    syms=s.geometry.SYMS
    edges=tuple((syms[i],syms[len(rows)+keys.index(key_of(r))]) for i,r in enumerate(rows))
    jobs=[s.geometry.native(edges,a,'forward',1) for a,b in edges]
    scores=s.v8.score(rt.models['verifier'],jobs,rt.d).cpu()
    pairs=[(a,syms[len(rows)+keys.index(key_of(got[r['id']]))]) if r['id'] in got else (a,b)
           for (a,b),r in zip(edges,rows)]
    # Factorial reconstruction of the relation pair in the native 005R6 coordinate system.
    donors={p:tuple(x for x in syms if x not in p)[:2] for p in pairs}
    bank=s.geometry.encode(rt.r6,sorted(set(edges)|{q for (a,b),(u,v) in donors.items()
        for q in ((a,v),(u,b),(u,v))}),rt.d,8)['last']
    rect=s.geometry.rectangles(bank,pairs,donors)
    return [dict(id=r['id'],edge=p,source=e,logit008=float(scores[i,s.v8.IDX[p[1]]]),
        cosine019=float(torch.cosine_similarity(rect[p],bank[e],dim=0)))
        for i,(r,p,e) in enumerate(zip(rows,pairs,edges)) if r['id'] in got]

def audit_source(text,ref,plan,doc):
    """Count occurrences independently, including duplicate amounts and threshold operands."""
    raw=s.sentences(text)
    require(set(range(len(raw)))=={r['sentence'] for r in plan['rows']}|{i for i,_ in plan['requests']},'missing sentence')
    for i,span in enumerate(raw):
        ts=words(span)
        low=[t.lower() for t in ts]
        numbers=[int(t) if t.isdigit() else int(s.world.NUMBER_WORDS[t]) for t in low
                 if t.isdigit() or t in s.world.NUMBER_WORDS]
        rows=[r for r in plan['rows'] if r['sentence']==i]
        if not rows:
            require(numbers==([plan['horizon']] if i==plan.get('horizon_source') else []),'question quantity')
            continue
        r=rows[0]
        expected=([r['guard'][2]] if r['guard'] else [])
        if r['mult']!=1 or len(numbers)==len(expected)+2:
            expected.append(r['mult'])
        expected.append(r['amount'])
        require(numbers==expected and r['span']==span,'quantity coverage')
        if len(rows)>1:
            require(len(rows)==2 and rows[0]['op']=='-' and rows[1]['op']=='+' and
                    rows[0]['amount']==rows[1]['amount'] and key_of(rows[0])!=key_of(rows[1]),'transfer identity')
        require(not (set(low)&s.layers.COND_CUES) or r['guard'],'unbound condition')
        require(r['unit']==low[r['index']+1] and plan['slots'][key_of(r)]['property']==r['property'],'unit/property conflict')
        if r['op']=='=':
            require(r['property'] in low[r['index']+1:],'missing property provenance')
        require(not r['period'] or r['period']==plan['period'],'period/horizon mismatch')
        require(not (set(low)&{'and','but','or'}),'uncovered compound premise')
        if 'coreference' in r:
            a,b,_=r['coreference']
            candidates=[k for k,v in ref['slots'].items() if v['property']==r['property']]
            require(candidates==[key_of(r)] and doc.sent_ids[b]<doc.sent_ids[a] and
                    canon(doc.tokens[b]) in canon(r['entity']).split(),'ambiguous antecedent')
        elif not ref['rows'][plan['rows'].index(r)]['entity']:
            # No lexical witness: require explicit typed relation and a source anchor.
            m=r.get('semantic',{})
            require(doc is not None and m.get('owner') is not None and m.get('role')=='VALUE'
                and m['units'] and canon(r['entity']) in low and
                ((r['op']=='=' and any(e.rel=='HAS_VALUE' and e.head_idx==m['owner'] and e.dep_idx==m['value'] for e in doc.edges))
                or (m['links'] and any(e.rel=='ARG_OF' and e.head_idx==m['owner'] and e.dep_idx==m['predicate'] for e in doc.edges))),
                'unconfirmed neural-only relation')
    require(not plan['period'] or any(r['period'] for r in plan['rows']),'horizon without recurrence')

def replay(rt,out):
    p=out['plan']
    states={k:v['value'] for k,v in p['prior'].items()}
    initial=dict(states)
    steps=iter(out['trace'])
    for tick in range(1,p['horizon']+1):
        for r in p['rows']:
            if tick!=1 and not r['period']:
                continue
            tr=next(steps,None)
            k=key_of(r)
            require(tr and (tr['id'],tr['key'],tr['tick'],tr['before'])==(r['id'],k,tick,states.get(k)),'step identity')
            amount=vm(rt,f"{r['amount']}*{r['mult']}") if r['mult']!=1 else r['amount']
            active=True
            if r['guard']:
                subject,op,n=r['guard']
                active=s.CMP[op](states[subject],n)
            if r['op']=='=':
                require(k not in states,'duplicate initial')
                initial[k]=amount
                value=amount
            else:
                require(k in states and r['op'] in ('+','-'),'missing premise')
                value=vm(rt,f"{states[k]}{r['op']}{amount}") if active else states[k]
            require(tr['active']==active and value==tr['result']==vm(rt,tr['expr']),'computation mismatch')
            states[k]=value
    require(next(steps,None) is None and initial==out['initial'] and states==out['final'] and states,'incomplete execution')

def answer(out):
    p=out['plan']
    require(len(p['requests'])<=1,'multiple outputs require separate grounding')
    q=p['requests'][0][1] if p['requests'] else ''
    tokens=[canon(t) for t in words(q)]
    initial='initial' in tokens or 'initially' in tokens
    slots=p['slots']
    if q:
        require(not set(tokens)&{'and','or','why','difference','total','compare','average','more','less'} and
                ('many' in tokens or 'inventory' in tokens or 'initial' in tokens or 'current' in tokens),'unsupported requested output')
        if 'many' in tokens:
            j=tokens.index('many')+1
            require(j<len(tokens) and tokens[j] in {v['unit'] for v in slots.values()},'unknown requested property')
        require(not (initial and 'now' in tokens),'conflicting time reference')
    named=[k for k,v in slots.items() if ' '+canon(v['entity'])+' ' in ' '+' '.join(tokens)+' ']
    wanted=[k for k in named or slots if 'many' not in tokens or slots[k]['unit']==tokens[tokens.index('many')+1]]
    if 'of' in tokens:
        j=tokens.index('of')+1
        require(j<len(tokens),'missing requested property')
        wanted=[k for k in wanted if slots[k]['property']==tokens[j]]
    require(wanted and (not q or len(wanted)==1 or 'each' in tokens),'ambiguous output')
    if q and not named:
        require(not any(t.istitle() and canon(t) not in tokens[:1] and canon(t) not in {v['unit'] for v in slots.values()}
                        for t in words(q)[1:]),'unknown requested entity')
    shown={}
    for k in wanted:
        v=slots[k]
        amount=p['prior'][k]['first'] if initial and k in p['prior'] else out['initial'][k] if initial else out['final'][k]
        label=v['unit'] if v['unit']==v['property'] else v['unit']+' of '+v['property']
        shown[v['entity']+' ('+label+')']=amount
    out['requested_values']=shown
    out['time']='initial' if initial else 'current'
    out['final_values']={v['entity'] if sum(a['entity']==v['entity'] for a in slots.values())==1 else k:
                         out['final'][k] for k,v in slots.items()}
    out['answer']='. '.join(f"{slots[k]['entity']} {'initially had' if initial else 'has'} {value} {slots[k]['unit']}"+
                           (' of '+slots[k]['property'] if slots[k]['property']!=slots[k]['unit'] else '')
                           for k,value in zip(wanted,shown.values()))+'.'

class Verifier(parent.CognitiveVerifier075R2):
    def verify(self,obj,text,goal,out,mem):
        if goal=='epistemic_verdict':
            return dict(verified=out['verdict'] in ('POSITIVE','NEGATIVE','UNKNOWN'),reason='015IR3 evidence aggregation')
        if goal=='witness_answer':
            ok=out['prediction']!=s12_abstain()
            return dict(verified=ok,reason='012R6 hybrid witness consensus' if ok else '012R6 abstained')
        if goal=='world_state_answer':
            return dict(verified=False,reason='073A steps alone cannot establish source coverage')
        if goal!='formal_world_answer':
            rep=super().verify(obj,text,goal,out,mem)
            rep.pop('native_008_012r6_applicable',None)
            return rep
        if 'part_whole' in out:
            return check_parts(self.rt,text,out)
        p=out['plan']
        ref=self.reference
        diagnostics=[]
        evidence=links(self.rt,ref,p)
        by_id={r['id']:r for r in p['rows']}
        for i,row in enumerate(ref['rows']):
            if row['id'] not in by_id:
                diagnostics.append(dict(type='MISSING_TRANSITION',position=i,expected=row))
                continue
            got=by_id[row['id']]
            for field,value in row.items():
                if field in ('entity','op') and value is None:
                    continue
                if got[field]!=value:
                    diagnostics.append(dict(type={'entity':'ENTITY_BINDING_MISMATCH','amount':'QUANTITY_MISMATCH',
                        'op':'TRANSITION_IDENTITY'}.get(field,'SOURCE_MISMATCH'),id=row['id'],field=field,
                        expected=value,actual=got[field]))
        if p['horizon']!=ref['horizon']:
            diagnostics.append(dict(type='INCOMPLETE_TEMPORAL_HORIZON',expected=ref['horizon']))
        rep=dict(verified=False,diagnostic_errors=diagnostics,relations=evidence)
        try:
            require(not diagnostics,'source conflicts')
            require([r['id'] for r in p['rows']]==[r['id'] for r in ref['rows']] and
                    all(p.get(k)==ref.get(k) for k in ('prior','requests','period','horizon_source','turn')),
                    'event order, scope or objective mismatch')
            require(not out.get('error'),out.get('error'))
            require(all(x['logit008']>=self.rt.vth for x in evidence),'native relation disagreement')
            audit_source(text,ref,p,self.doc)
            replay(self.rt,out)
            answer(out)
            rep.update(verified=True,reason='source ledger, relation identities, VM replay and requested outputs verified')
        except (ValueError,KeyError,IndexError,RuntimeError,AssertionError) as exc:
            rep['reason']=str(exc)
        return rep

def s12_abstain():
    import nexus012r6
    return nexus012r6.ABSTAIN

def check_parts(rt,text,out):
    """Independent 015G recomputation of 055's bounded subset/fraction contract."""
    b=s.parts
    try:
        ss=s.sentences(text)
        require(len(ss)==3 and b.REMAIN_Q_RE.search(ss[-1]) and len(b.REMOVE_VERB_RE.findall(ss[1]))==1
                and 'and' not in words(canon(ss[-1])) and ss[-1].endswith('?'),'unsupported part-whole objectives')
        total,item=b.TOTAL_DECL_RE.search(ss[0]).groups()
        subsets=b.SUBSET_RE.findall(ss[0])
        rest=b.REST_SUBSET_RE.search(ss[0])
        require(rest and subsets and item.lower() in ss[-1].lower() and
                [t for t in words(text) if t.isdigit()]==[total]+[v for v,_ in subsets],'subset coverage')
        remaining=int(total)
        unallocated=int(total)
        trace=[]
        for count,label in subsets:
            require(unallocated>=int(count),'invalid partition')
            unallocated=vm(rt,f'{unallocated}-{count}')
            tokens=[canon(t) for t in words(ss[1])]
            idx=tokens.index(canon(label))
            terms=set(tokens[max(0,idx-3):idx])&{'half','quarter'}
            require(len(terms)==1 and tokens.count(canon(label))==1,'unsupported removal')
            divisor=2 if 'half' in terms else 4
            removed=vm(rt,f'{count}/{divisor}')
            require(vm(rt,f'{removed}*{divisor}')==int(count),'nonintegral subset')
            remaining=vm(rt,f'{remaining}-{removed}')
            trace.append((label,count,divisor,removed,remaining))
        require(tokens.count('none')==1 and canon(rest.group(1)) in tokens and
                'none' in tokens[max(0,tokens.index(canon(rest.group(1)))-3):tokens.index(canon(rest.group(1)))] and
                tokens.count('half')+tokens.count('quarter')==len(subsets)
                and remaining==out['part_whole']['remaining'],'subset mismatch')
        out.update(answer=f'{remaining} {item} remain.',trace=trace,engine='055 + 015G')
        return dict(verified=True,reason='partition and removals replayed')
    except (ValueError,RuntimeError,IndexError,AttributeError,AssertionError) as exc:
        return dict(verified=False,reason=str(exc))

