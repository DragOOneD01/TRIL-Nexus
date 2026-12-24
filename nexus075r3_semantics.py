"""Frozen semantic proposals and source obligations. All indices are local to the turn."""
from copy import deepcopy
import operator
import re
import torch
import nexus008 as v8
import nexus019r1 as geometry
import nexus071r3_world as world
import nexus071r4r14_engine as eng
import nexus073a_world as layers
import nexus075r2_binding_verifier as old
import nexus055_data_binder as parts

def require(ok, message):
    if not ok:
        raise ValueError(message)

def words(text):
    return layers.r4.gr71r3.tokenize_words(text)

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text.strip()) if s.strip()]

@torch.inference_mode()
def ground(gr, text):
    ss = sentences(text)
    if gr is None:
        return None
    require(len(ss) <= 32 and all(len(words(s)) <= 100 for s in ss), 'document budget')
    # Capture actual contextual vectors, including repeated tokens in different clauses.
    hidden = []
    hook = gr.model.norm2.register_forward_hook(lambda m, args, out: hidden.append(out[0].cpu()))
    try:
        doc = eng.ground_long_document(gr, ss)
    finally:
        hook.remove()
    doc.context = torch.nn.functional.normalize(hidden[0], dim=-1) if len(hidden)==1 else None
    return doc

def canon(name):
    return name.strip().casefold()

def read_scope(mem):
    states = {}
    for item in getattr(mem, 'history', []):
        for key, value in item['final'].items():
            states[key] = dict(item['slots'][key], value=value, turn=item['turn'],
                               first=states.get(key, {}).get('first', item['initial'][key]),
                               first_turn=states.get(key, {}).get('first_turn',item['turn']))
    return states

def literal(sent, names, previous=()):
    # Reuse R2 unchanged on an isolated sentence, preserving original spelling by position.
    m = old.ScopedCognitiveMemory075R2('source')
    b = old.extract_typed_quantitative_binding(sent, m)
    toks = words(sent)
    if not b.initial_values and toks:
        normalized = ' '.join([toks[0].capitalize(), *[t.lower() for t in toks[1:]]])
        b.initial_values.update(old.extract_typed_quantitative_binding(normalized,m).initial_values)
    def resolve(label):
        matches = [n for n in names if canon(label)==canon(n) or canon(label).endswith(' '+canon(n))]
        if matches:
            return max(matches,key=len)
        if canon(label) in ('it','she','he') and len(names)==1:
            return names[0]
        if toks and canon(toks[0])==canon(label):
            return toks[0]
        return label
    facts = [(resolve(k),'=',v) for k,v in b.initial_values.items()]
    if len(b.transitions)==2 and len(names)==2:
        # Reuse R2 native transfer pronoun resolution with the actual prior entity order.
        prefix=' '.join(r['span'] for r in previous if r['op']=='=')
        b.transitions = old.extract_typed_quantitative_binding(prefix+' '+sent,m).transitions
    return facts+[(resolve(t.entity),t.sign,t.amount) for t in b.transitions], b

def source(text, mem):
    """Independent literal observations. Do not silently drop unrepresented sentences."""
    ss = sentences(text)
    require(0<len(ss)<=32 and len(text)<=5000, 'document budget')
    prior = read_scope(mem)
    plan = dict(slots={},rows=[],horizon=1,period=None,requests=[],prior={},turn=len(mem.turns)+1)
    names = []
    mentioned = [v['entity'] for v in prior.values() if ' '+canon(v['entity'])+' ' in ' '+' '.join(words(canon(text)))+' ']
    for name in dict.fromkeys(mentioned or ([next(iter(prior.values()))['entity']] if len(prior)==1 else [])):
        names.append(name)
    for i,s in enumerate(ss):
        ts = words(s)
        lo = [t.lower() for t in ts]
        require(ts and len(ts)<=100,'unsupported sentence')
        nums = [j for j,t in enumerate(ts) if t.isdigit() or t.lower() in world.NUMBER_WORDS]
        def num(j):
            return int(ts[j]) if ts[j].isdigit() else int(world.NUMBER_WORDS[lo[j]])
        require(all(num(j)<=100000 for j in nums),'numeric budget')
        require(not any(x in s for x in ('%','-')) and not re.search(r'\d\.\d',s),'unsupported numeric representation')
        facts,b = literal(s,names,plan['rows'])
        require(not b.observed_values,'reported and actual layers require adjudication')
        if s.endswith('?'):
            if nums:
                require(len(nums)==1 and set(lo[:nums[0]]) & world.HORIZON_CUES and not plan['period'],'uncovered question quantity')
                j=nums[0]
                require(j+1<len(ts) and 1<=num(j)<=64,'invalid horizon')
                plan.update(horizon=num(j),period=lo[j+1].rstrip('s'),horizon_source=i)
            plan['requests'].append((i,s))
            continue
        guard=None
        if set(lo)&layers.COND_CUES:
            op=world._detect_cmp_op(ts)
            require(op and len(nums)==2 and ',' in ts and nums[0]<ts.index(',')<nums[1] and lo[0] in ('if','when','whenever'),'unsupported conditional consequence')
            targets=[k for k,v in plan['slots'].items() if canon(v['entity']) in lo[:nums[0]]]
            require(len(targets)==1,'ambiguous condition subject')
            j=nums.pop(0)
            require(j+1==ts.index(',') or lo[j+1]==plan['slots'][targets[0]]['unit'],'condition unit mismatch')
            guard=(targets[0],op,num(j))
            facts,_=literal(' '.join(ts[ts.index(',')+1:]),names)
        require(nums,'missing quantitative premise')
        multiple = len(nums)==2 and ('each' in lo or 'of' in lo[nums[0]:nums[1]])
        require(not multiple or nums[1]>nums[0]+1,'unconfirmed multiplicity')
        require(len(nums)==1 or multiple,'uncovered quantities')
        j=nums[-1]
        unit=lo[j+1] if j+1<len(ts) else ''
        require(unit and unit.isalpha() and unit not in world.PERIODIC_CUES,'missing property/unit')
        prop=unit
        if j+3<len(lo) and lo[j+2]=='of':
            prop=lo[j+3]
            require(prop.isalpha() and (j+4>=len(lo) or lo[j+4] in world.PERIODIC_CUES or lo[j+4] in ('.','!')),'unbound property')
        else:
            require(j+2>=len(lo) or lo[j+2] in world.PERIODIC_CUES or lo[j+2] in ('to','.','!'),'unbound property or modifier')
        factor=num(nums[0]) if multiple else 1
        require(factor>0,'invalid cardinality')
        period=None
        for pos,t in enumerate(lo):
            if t in world.PERIODIC_CUES and not (multiple and t=='each'):
                require(pos+1<len(lo) and not period,'unsupported recurrence')
                period=lo[pos+1].rstrip('s')
        require(not set(lo)&{'half','quarter','double','twice','triple','none','not','never'},'unbound modifier')
        require(len(facts)<=2 and (len(facts)<2 or [x[1] for x in facts]==['-','+']),'ambiguous transition')
        if not facts:
            # Leave a structural obligation for neural-only proposals.
            facts=[(None,None,num(j))]
        for n,(name,op,value) in enumerate(facts):
            require(value==num(nums[0]),'source quantity conflict')
            if name and op!='=' and canon(name).split()[-1] in ('it','she','he') and name not in names:
                name=None
            if name and name not in names:
                names.append(name)
            if name and op!='=' and prop==unit:
                compatible={v['property'] for v in [*prior.values(),*plan['slots'].values()]
                            if canon(v['entity'])==canon(name) and v['unit']==unit}
                require(len(compatible)<=1,'ambiguous property')
                if compatible:
                    prop=next(iter(compatible))
            row=dict(id=f'{i}.{n}',sentence=i,span=s,entity=name,op=op,amount=num(j),
                     unit=unit,property=prop,mult=factor,period=period,guard=guard,
                     index=j,turn=plan['turn'])
            plan['rows'].append(row)
            if name:
                key=key_of(row)
                if op=='=':
                    require(key not in plan['slots'] and not guard and not period,'conflicting initial state')
                    plan['slots'][key]=dict(entity=name,unit=unit,property=prop)
                elif key in prior and key not in plan['slots']:
                    plan['prior'][key]=prior[key]
                    plan['slots'][key]={k:prior[key][k] for k in ('entity','unit','property')}
    if not plan['rows']:
        for k,v in prior.items():
            if v['entity'] in names:
                plan['prior'][k]=v
                plan['slots'][k]={f:v[f] for f in ('entity','unit','property')}
    return plan

def key_of(row):
    return '|'.join((canon(row['entity'] or ''),row['property'],row['unit']))

@torch.inference_mode()
def propose(ref,doc):
    plan=deepcopy(ref)
    if doc is None:
        return plan
    for row in plan['rows']:
        si=row['sentence']
        ids=[j for j,x in enumerate(doc.sent_ids) if x==si and doc.tokens[j]!='[SEP]']
        if [doc.tokens[j] for j in ids]!=words(row['span']):
            continue
        val=ids[row['index']]
        role=doc.token_roles
        edges=[e for e in doc.edges if e.head_sent==si and e.dep_sent==si]
        def affinity(j):
            return float(doc.context[val]@doc.context[j]) if doc.context is not None else 0.
        preds=[j for j in ids if j<val and role[j] in ('PRED_ADD','PRED_SUB','PRED_SET')]
        links=[e.dep_idx for e in edges if e.head_idx==val and e.rel=='ARG_OF' and e.dep_idx in preds]
        owners=[e.head_idx for e in edges if e.dep_idx==val and e.rel=='HAS_VALUE']
        units=[e.dep_idx for e in edges if e.head_idx==val and e.rel=='HAS_UNIT']
        p=max(links or preds,key=affinity,default=None)
        if p is not None:
            owners.extend(e.head_idx for e in edges if e.dep_idx==p and e.rel=='ARG_OF' and role[e.head_idx]=='ENTITY')
        if not owners:
            owners=[j for j in ids if j<val and role[j]=='ENTITY']
        # A transfer has two different directional arguments. Do not flatten into one.
        if sum(x['sentence']==si for x in plan['rows'])>1:
            continue
        if role[val]!='VALUE' and not links and not owners:
            continue
        entity=max(owners,key=affinity,default=None)
        corefs=[e for e in doc.edges if e.rel=='COREF_OF' and e.head_sent==si and
                e.dep_sent<si and e.head_idx<val and canon(e.head_tok) in ('it','she','he')]
        if corefs:
            link=max(corefs,key=lambda e:e.conf)
            candidates=[v['entity'] for v in plan['slots'].values() if canon(link.dep_tok) in canon(v['entity']).split()]
            if len(set(candidates))==1:
                row['entity']=candidates[0]
                row['coreference']=(link.head_idx,link.dep_idx,link.conf)
        if entity is not None and 'coreference' not in row:
            token=doc.tokens[entity]
            aliases=[v['entity'] for v in plan['slots'].values() if canon(token) in canon(v['entity']).split()]
            if len(set(aliases))==1:
                row['entity']=aliases[0]
            elif row['entity'] is None or any(e.head_idx==entity and e.rel in ('ARG_OF','HAS_VALUE') for e in edges):
                row['entity']=token
        if units:
            row['unit']=canon(doc.tokens[max(units,key=affinity)])
        props=[e.dep_idx for e in edges if e.head_idx==entity and e.rel=='HAS_PROPERTY']
        if props:
            row['property']=canon(doc.tokens[max(props,key=affinity)])
        if p is not None:
            row['op']={'PRED_SET':'=','PRED_ADD':'+','PRED_SUB':'-'}[role[p]]
        elif doc.sent_roles[si]=='FACT_INITIAL':
            row['op']='='
        arguments=[e.head_idx for e in edges if e.dep_idx==p and e.rel=='ARG_OF'
                   and role[e.head_idx]=='VALUE' and doc.tokens[e.head_idx].isdigit()]
        if arguments:
            val=max(arguments,key=lambda j:float(doc.context[p]@doc.context[j]) if doc.context is not None else -abs(j-p))
        if doc.tokens[val].isdigit() and role[val]=='VALUE':
            row['amount']=int(doc.tokens[val])
        quant=[e.head_idx for e in edges if e.rel=='QUANTIFIES' and e.dep_idx==entity
               and e.head_idx!=val and doc.tokens[e.head_idx].isdigit()]
        if quant:
            row['mult']=int(doc.tokens[max(quant,key=affinity)])
        temporal=[e for e in edges if e.rel=='MODIFIES_TEMP' and e.dep_idx==p]
        if temporal and plan['period'] and any(canon(e.head_tok).rstrip('s')==plan['period'] for e in temporal):
            row['period']=plan['period']
        row['semantic']=dict(value=val,owner=entity,predicate=p,role=role[val],
            affinity=affinity(p) if p is not None else None,links=links,units=units,
            sentence_role=doc.sent_roles[si],quantifiers=quant,properties=props)
        if row['entity'] and row['op']=='=' and key_of(row) not in plan['slots']:
            plan['slots'][key_of(row)]={k:row[k] for k in ('entity','unit','property')}
    for e in doc.edges:
        if (e.rel=='MODIFIES_TEMP' and e.dep_sent==plan.get('horizon_source')
                and doc.token_roles[e.dep_idx]=='VALUE' and e.dep_tok.isdigit()
                and 1<=int(e.dep_tok)<=64):
            plan['horizon']=int(e.dep_tok)
            break
    return plan

def revise(plan,diagnostics):
    candidate=deepcopy(plan)
    for d in diagnostics:
        if 'field' in d:
            row=next(x for x in candidate['rows'] if x['id']==d['id'])
            row[d['field']]=d['expected']
        elif d['type']=='MISSING_TRANSITION':
            candidate['rows'].insert(d['position'],d['expected'])
        elif d['type']=='INCOMPLETE_TEMPORAL_HORIZON':
            candidate['horizon']=d['expected']
    used={key_of(r) for r in candidate['rows']}|set(candidate['prior'])
    candidate['slots']={k:v for k,v in candidate['slots'].items() if k in used}
    require(candidate!=plan,'no supported revision')
    return candidate

def vm(rt,expr):
    return old.eval_formal_vm_015g(rt,expr)[0]

CMP={'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}

def compile_event(row):
    """Lower into native 071R3/073A objects before emitting VM instructions."""
    if row['op']=='=':
        return world.BoundSlot(entity=row['entity'],prop=row['property'],unit=row['unit'],
            value=row['amount'],cardinality=row['mult'],layer='ACTUAL',origin='INITIAL')
    require(row['op'] in ('+','-'),'unsupported transition')
    key,op,threshold=row['guard'] or (None,None,None)
    return world.GuardedTransition(entity=row['entity'],prop=row['property'],unit=row['unit'],
        op='ADD' if row['op']=='+' else 'SUB',amount=row['amount'],is_fraction=False,
        periodic=bool(row['period']),negated=False,source_sentence=row['span'],
        condition_entity=key,condition_op=op,condition_threshold=threshold)

def execute(rt,plan):
    values={k:v['value'] for k,v in plan['prior'].items()}
    out=dict(plan=plan,initial=dict(values),trace=[],final=values,engine='015G')
    try:
        for tick in range(1,plan['horizon']+1):
            for r in plan['rows']:
                event=compile_event(r)
                initial=isinstance(event,world.BoundSlot)
                if tick>1 and (initial or not event.periodic):
                    continue
                k='|'.join((canon(event.entity or ''),event.prop,event.unit))
                require(k in plan['slots'],'missing initial state for '+k)
                op='=' if initial else {'ADD':'+','SUB':'-'}[event.op]
                before=values.get(k)
                require((op=='=' and before is None) or (op in ('+','-') and before is not None),'invalid state transition')
                active=True
                if not initial and event.condition_op:
                    active=CMP[event.condition_op](values[event.condition_entity],event.condition_threshold)
                count=event.cardinality if initial else r['mult']
                quantity=event.value if initial else event.amount
                amount=f"({count}*{quantity})" if count!=1 else str(quantity)
                expr=amount if op=='=' else f'{before}{op}{amount}' if active else str(before)
                if active and op=='-':
                    require(before>=vm(rt,amount),'underflow')
                values[k]=vm(rt,expr)
                if op=='=':
                    out['initial'][k]=values[k]
                out['trace'].append(dict(id=r['id'],key=k,tick=tick,before=before,active=active,expr=expr,result=values[k]))
    except (ValueError,RuntimeError,KeyError,ArithmeticError,AssertionError) as exc:
        out['error']=str(exc)
    return out

