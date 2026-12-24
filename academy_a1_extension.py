"""Data-driven exercise extension for Academy Learn. No neural or decision changes.
Source recall and reviewed-rule paraphrase tests are deliberately NOT independent A1 exams.
"""
import collections as C, copy, random
import nexus_academy_rules as rc
import nexus_academy_compose as comp
import nexus_academy_learn as learn

SPLITS=('train','dev_candidate','exam_candidate')
def require(ok,msg):
    if not ok: raise ValueError(msg)

def text(v): return str(v).replace('_',' ')
def order_options(opts,key):
    out=sorted(set(opts)); random.Random(141970+int(key[:12],16)).shuffle(out);return out

def graph(key,opts,conditions,branches):
    """All independent evidence branches, no reference answer input.
    branches = (candidate set, condition mapping, provenance)."""
    graphs=[]
    for i,(values,when,sources) in enumerate(branches):
        if not values:continue
        tokens=sorted({(k,rc.digest(v)) for k,v in conditions.items()}|{(k,rc.digest(v)) for k,v in when.items()})
        used=len(opts)+2+len(tokens);require(used<=16,'graph capacity')
        syms=list('ABCDEFGHIJKLMNOP');random.Random(int(key[12:24],16)+i).shuffle(syms)
        cs=syms[:len(opts)];root,branch=syms[len(opts):len(opts)+2];nodes=dict(zip(tokens,syms[len(opts)+2:]));size=next(n for n in (6,8,12,16) if n>=used)
        edges={(root,x) for x in syms[:size] if x!=root};edges.update((c,branch) for c,v in zip(cs,opts) if v in values)
        for k,v in conditions.items():edges.add((branch,nodes[k,rc.digest(when.get(k,v))]))
        goals=[nodes[k,rc.digest(v)] for k,v in sorted(conditions.items())]
        graphs.append(dict(edges=tuple(sorted(edges)),candidates=cs,goals=goals,meaning={root:'candidate set',branch:{'source_ids':sorted(set(sources))},**{c:{'value':v} for c,v in zip(cs,opts)}}))
    return graphs

def make_item(public,opts,branches,query,descriptions=None):
    key=rc.digest(public);opts=order_options(opts,key);require(2<=len(opts)<=5,'candidate count')
    gs=graph(key,opts,public['bindings'],branches)
    if not gs:return None
    return dict(graphs=gs,options=opts,query=query,texts=[(descriptions or {}).get(v,text(v)) for v in opts])

def rule_item(public,rule,opts,query):
    # The actual decision receives ALL branches, including nonmatching ones.
    refs=[r['source_id'] for r in rule['source_refs']]
    branches=[({str(b['then'])},b['when'],refs) for b in rule['branches']]
    return make_item(public,opts,branches,query)

def fact_item(public,index,opts,query):
    # Index contains only studied source claims. Every candidate is evaluated.
    branches=[]
    for v in opts:
        refs=index.get(v,[])
        if refs:branches.append(({v},public['bindings'],refs))
    return make_item(public,opts,branches,query)

def expand(plan,pack,config,valid):
    out={s:[] for s in SPLITS};excluded=C.Counter();scope=C.Counter();covered_rules=set();covered_units=set()
    stages={u['id']:u['stage'] for u in plan['units']};rules={r['id']:r for r in pack['rules']}
    compiled=rc.compile_pack(pack,plan)
    def add(split,public,item,expected,recipe,group,category,unit_ids):
        if item is None or any(not valid(t) for t in [item['query'],*item['texts']]):excluded[category+':encoder_limit_or_no_evidence']+=1;return
        require(set(expected)<=set(item['options']),'expected candidate missing')
        out[split].append(dict(id=rc.digest(public),recipe=recipe,group=group,expected=list(expected),item=item,category=category));scope[category]+=1
        covered_units.update(unit_ids)
    # Study facts, kept separate from independent generalization. Forward and
    # inverse questions share a studied source; evaluation is recall only.
    facts=C.defaultdict(lambda:C.defaultdict(list));reverse=C.defaultdict(lambda:C.defaultdict(list));pools=C.defaultdict(set);rpools=C.defaultdict(set);unitmap=C.defaultdict(set)
    for u in plan['units']:
        for rec in u['study']:
            for f in rec['facts']:
                if f['status']!='SOURCE_CLAIM':continue
                require(f['source_id']==rec['source_id'] and f['unit_id']==u['id'],'bad provenance')
                rel=f['relation'];kind=f['kind'];sub=' | '.join(f['subject']);obj=str(f['object']);k=(u['stage'],kind,rel);sid=f['source_id']
                if not sub or not obj:continue
                facts[k,sub][obj].append(sid);reverse[k,obj][sub].append(sid);pools[k].add(obj);rpools[k].add(sub);unitmap[k,sub].add(u['id'])
    for direction,table,pool in [('forward',facts,pools),('inverse',reverse,rpools)]:
        for (k,term),index in sorted(table.items()):
            stage,kind,rel=k
            if rel not in config['fact_relations']:excluded['unconfigured_fact_relation']+=1;continue
            if len(index)!=1:excluded['ambiguous_fact:'+direction]+=1;continue
            target=next(iter(index));others=sorted(v for v in pool[k] if v!=target and valid(text(v)))
            if not others:excluded['no_distractor:'+direction]+=1;continue
            base={'operation':'studied_fact_'+direction,'kind':kind,'relation':rel,'term':term,'bindings':{'relation':rel}}
            key=rc.digest(base);opts=[target,*random.Random(int(key[:12],16)).sample(others,min(3,len(others)))];recipe='facts_'+stage
            units=unitmap[k,term] if direction=='forward' else unitmap[k,target]
            for split,template in zip(SPLITS,config['fact_templates'][direction]):
                public={**base,'prompt_variant':split};query=template.format(term=term,relation=config['fact_relations'][rel]);item=fact_item(public,index,opts,query)
                add(split,public,item,[target],recipe,key,'studied_fact_recall',units)
    # Direct reviewed rules: paraphrases of SAME explicit binding, not claims
    # of independent linguistic transfer. Full condition table is available.
    for cr in compiled:
        rule=rules[cr['id']];require(cr['conflicts']==0,'contradictory reviewed rule')
        cases=[r for split in SPLITS for r in cr[split]];opts=sorted({str(b['then']) for b in rule['branches']}|set(config['rule_alternatives'].get(rule['id'],[])))
        if not (2<=len(opts)<=5):excluded['rule_no_bounded_alternatives']+=1;continue
        for case in cases:
            bindings=case['public']['bindings'];key=case['id'];target=str(case['expected']);cue=', '.join(text(k)+' = '+text(v) for k,v in sorted(bindings.items()))
            for split,template in zip(SPLITS,config['rule_templates']):
                public={**case['public'],'prompt_variant':split};query=template.format(rule=text(rule['question_relation']),bindings=cue);item=rule_item(public,rule,opts,query)
                add(split,public,item,[target],'rules_'+str(config['rule_groups'].get(rule['id'],'other')),key,'reviewed_rule_recall',rule.get('prerequisite_units',[]))
                if out[split] and out[split][-1]['id']==rc.digest(public):covered_rules.add(rule['id'])
    # Source contrasts are studied witnesses, not unseen exam text.
    for u in plan['units']:
        for rec in u['study']:
            for pos in rec['channels'].get('positive',[]):
                for neg in rec['channels'].get('negative',[]):
                    a,b=pos['text'],neg['text'];
                    if a==b:continue
                    base={'operation':'studied_source_contrast','source':rec['source_id'],'alternatives':sorted([a,b]),'bindings':{'criterion':'source positive example'}};key=rc.digest(base)
                    for split,query in zip(SPLITS,config['contrast_templates']):
                        p={**base,'prompt_variant':split};item=fact_item(p,{a:[rec['source_id']]},[a,b],query)
                        add(split,p,item,[a],'source_contrasts',key,'studied_source_contrast',[u['id']])
    ids=[r['id'] for rr in out.values() for r in rr];require(len(ids)==len(set(ids)),'duplicate extension exercise')
    return out,dict(excluded=excluded,counts=scope,rules_exercised=len(covered_rules),rules_total=len(rules),units_exercised=len(covered_units),units_total=len(plan['units']))


def new_compositions(plan,pack,basecfg,config,valid):
    cfg=copy.deepcopy(basecfg);cfg['recipes']+=config['extra_recipes'];data,rejects=comp.compose(plan,pack,cfg);ev=learn.Evidence(plan,pack,cfg);old_ids={r['id'] for r in basecfg['recipes']};extra={r['id'] for r in config['extra_recipes']};cues={rc.digest({'rule_id':t['rule_id'],'bindings':t['bindings']}):t for t in config['extra_cues']};out={s:[] for s in SPLITS};dropped=C.Counter()
    for split,rr in data.items():
        for r in rr:
            if r['recipe_id'] not in extra:continue
            x=learn.prepare([r],ev,cues,split)[0];x['category']='new_composition';
            if x['item'] is None or any(not valid(t) for t in [x['item']['query'],*x['item']['texts']]):dropped[split]+=1;continue
            out[split].append(x)
    return out,dict(rejected=rejects,encoder_dropped=dropped)
