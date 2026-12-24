"""Frozen Academy baseline: public OpenStax CNXML -> source claims -> existing DR2/Academy inference.
No arithmetic calculator, neural training, or exam-key access in inference.
Run from TRIL-Nexus. Only the new run directory is written.
"""
import argparse, collections as C, hashlib, itertools, json, random, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import xml.etree.ElementTree as ET

SEED=150001
BASE='/openstax/osbooks-prealgebra-bundle/main/'
COLLECTION=BASE+'collections/prealgebra-2e.collection.xml'
OPS={'+':'+','−':'-','-':'-','×':'*','·':'*','⋅':'*','*':'*','÷':'/','/':'/'}

def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x): Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True),encoding='utf-8')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x): return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def tag(e): return e.tag.rsplit('}',1)[-1]
def children(e,t): return [v for v in e if tag(v)==t]
def descendants(e,t): return [v for v in e.iter() if tag(v)==t]
def text(e): return ''.join(e.itertext()).strip()
def cls(e,c): return c in e.get('class','').split()
def xml(data):
    require(b'<!DOCTYPE' not in data.upper() and b'<!ENTITY' not in data.upper(),'DTD/entity disallowed')
    return ET.fromstring(data)
def numeric(s):
    s=s.strip()
    if not re.fullmatch(r'(?:\d{1,12}|\d{1,3}(?:,\d{3}){1,3})',s):return None
    return str(int(s.replace(',','')))

def tokens(e):
    t=tag(e)
    if t in ('math','mrow'):
        out=[]
        for c in e:
            v=tokens(c)
            if v is None:return None
            out+=v
        return out
    if t=='mfrac':
        if len(e)!=2:return None
        a,b=map(tokens,e)
        return a+['/']+b if a and b and len(a)==len(b)==1 else None
    if t=='mn':
        raw=text(e);v=numeric(raw);return [raw.replace(',','')] if v is not None else None
    if t=='mi':
        v=text(e);return [v] if re.fullmatch('[a-z]',v) else None
    if t=='mo':
        v=text(e)
        if v==',':return [',']
        if v in OPS:return [OPS[v]]
        if v in ('=','.'):return [v]
    return None

def normalized(t):
    if t is None:return []
    out=[];i=0
    while i<len(t):
        if i+2<len(t) and t[i].isdigit() and t[i+1]==',' and t[i+2].isdigit():
            # MathML sometimes splits thousands separators into individual nodes.
            if len(t[i+2])!=3:return []
            out.append(t[i]+t[i+2]);i+=3
            while i+1<len(t) and t[i]==',' and t[i+1].isdigit() and len(t[i+1])==3:
                out[-1]+=t[i+1];i+=2
        else:out.append(t[i]);i+=1
    if out and out[-1]=='.':out.pop()
    return [str(int(x)) if x.isdigit() else x for x in out]

def expr(t,variables=False):
    if len(t)!=3 or t[1] not in '+-*/':return None
    def atom(s):return s.isdigit() or (variables and re.fullmatch('[a-z]',s))
    return tuple(t) if atom(t[0]) and atom(t[2]) and not (t[1]=='/' and t[2]=='0') else None

def math_expr(e):return expr(normalized(tokens(e)))
def bare_answer(e):
    mm=descendants(e,'math')
    if len(mm)==1:
        t=normalized(tokens(mm[0]));return t[0] if len(t)==1 and t[0].isdigit() else None
    if not mm:
        return numeric(re.sub(r'[ⓐ-ⓩ]','',text(e)))
    return None

def parts(e):
    ll=children(e,'list')
    if not ll and len(children(e,'para'))==1:ll=children(children(e,'para')[0],'list')
    if len(ll)==1:return children(ll[0],'item')
    return [e]

def exercise_pairs(e):
    pp=children(e,'problem');ss=children(e,'solution')
    if len(pp)!=1 or len(ss)!=1:return []
    p,s=parts(pp[0]),parts(ss[0]);out=[]
    if len(p)!=len(s):return []
    for i,(q,a) in enumerate(zip(p,s)):
        mm=descendants(q,'math')
        if len(mm)!=1 or descendants(q,'media') or descendants(a,'media'):continue
        x=math_expr(mm[0]);y=bare_answer(a)
        if x and y is not None:out.append((x,y,i))
    return out

def eqs(e):
    for mm in descendants(e,'math'):
        t=normalized(tokens(mm))
        if t.count('=')!=1:continue
        j=t.index('=');l,r=t[:j],t[j+1:]
        if l and r:yield tuple(l),tuple(r)

def source_material(root,module):
    """Use worked solutions and explicit textbook properties; exclude final exercise subtree."""
    facts=[];rules=[];exam=[];stats=C.Counter();study_notes=[]
    def add(x,y,loc):
        if expr(list(x)) and y.isdigit():facts.append(dict(expr=list(x),value=y,source=module+':'+loc))
    def visit(e,final=False,worked=False,property_context=False,skip=False,loc='document'):
        loc=e.get('id',loc);t=tag(e);final=final or cls(e,'section-exercises');worked=worked or t=='example' or (t=='note' and cls(e,'try'))
        skip=skip or (t=='note' and cls(e,'be-prepared'))
        title=' '.join(text(v) for v in children(e,'title'))
        property_context=property_context or (t in ('section','note','list','item') and ('property' in title.lower() or cls(e,'key-concepts')))
        if skip:return
        if final and t=='exercise':
            stats['final_exercises']+=1
            pairs=exercise_pairs(e)
            if not pairs:stats['final_exercises_not_machine_gradeable']+=1
            for x,y,i in pairs:
                exam.append(dict(expr=list(x),answer=y,source=module+':'+e.get('id','unknown')+':'+str(i)))
            return
        if not final and t=='exercise' and worked:
            stats['worked_exercises']+=1
            for x,y,i in exercise_pairs(e):add(x,y,e.get('id','unknown')+':'+str(i))
            for sol in children(e,'solution'):
                for l,r in eqs(sol):
                    if len(r)==1 and r[0].isdigit():add(l,r[0],sol.get('id','unknown'))
                    if len(l)==1 and l[0].isdigit():add(r,l[0],sol.get('id','unknown'))
            return
        if not final and t=='math' and property_context:
            for l,r in eqs(e):
                x=expr(list(l),True)
                if not x:continue
                vs={v for v in l if re.fullmatch('[a-z]',v)}
                if not vs:continue
                if len(r)==1 and (r[0].isdigit() or r[0] in vs):rules.append(dict(lhs=list(l),rhs=list(r),source=module+':'+loc))
                elif expr(list(r),True) and r[1]==l[1] and r[0]==l[2] and r[2]==l[0] and set(v for v in r if re.fullmatch('[a-z]',v))==vs:
                    rules.append(dict(lhs=list(l),rhs=list(r),source=module+':'+loc))
        if not final and t=='para' and len(text(e))>0:study_notes.append(text(e))
        for c in e:visit(c,final,worked,property_context,skip,loc)
    visit(root)
    # No numeric arithmetic oracle. Conflicting claims remain separate.
    return facts,rules,exam,dict(stats),study_notes

def unique(rows,keys):
    d={}
    for r in rows:d.setdefault(tuple(json.dumps(r[k],sort_keys=True) for k in keys),r)
    return list(d.values())

def vars_of(r):return sorted({s for s in r['lhs'] if re.fullmatch('[a-z]',s)})
def substitute(xs,env):return [env.get(x,x) for x in xs]

def study_claims(facts,rules,q):
    """Generic grounding, not arithmetic: source facts, variable substitution and sourced symmetric rewrites."""
    out=list(facts)
    for r in rules:
        if len(r['rhs'])==1:
            values=sorted({q[0],q[2]})
            for binding in itertools.product(values,repeat=len(vars_of(r))):
                env=dict(zip(vars_of(r),binding));x=substitute(r['lhs'],env);v=substitute(r['rhs'],env)[0]
                if expr(x) and v.isdigit():out.append(dict(expr=x,value=v,source=r['source'],derived='source_rule_grounding'))
        else:
            # Reverse only the exact commutative form explicitly stated by the source.
            for f in facts:
                x=f['expr']
                if x[1]!=r['lhs'][1]:continue
                env={};ok=True
                for pattern,value in zip(r['rhs'],x):
                    if re.fullmatch('[a-z]',pattern):
                        if pattern in env and env[pattern]!=value:ok=False
                        env[pattern]=value
                    elif pattern!=value:ok=False
                if ok:out.append(dict(expr=substitute(r['lhs'],env),value=f['value'],source=r['source']+'|'+f['source'],derived='source_rule_rewrite'))
    return unique(out,['expr','value'])

def graph(q,claim,options,seed):
    # Same candidate -> branch -> observed binding structure as Academy Learn.
    wanted=[(i,x) for i,x in enumerate(q)];observed=[(i,x) for i,x in enumerate(claim['expr'])];keys=sorted(set(wanted+observed))
    syms=list('ABCDEFGHIJKLMNOP');random.Random(seed).shuffle(syms);n=len(options);cs=syms[:n];root,branch=syms[n:n+2];nodes=dict(zip(keys,syms[n+2:]));used=n+2+len(keys);require(used<=16,'graph capacity');size=next(k for k in (6,8,12,16) if k>=used)
    edges={(root,v) for v in syms[:size] if v!=root};edges.add((cs[options.index(claim['value'])],branch));edges.update((branch,nodes[v]) for v in observed)
    return dict(edges=tuple(sorted(edges)),candidates=cs,goals=[nodes[k] for k in wanted],meaning={branch:claim['source']})

def build(public,facts,rules):
    """Only public expression + study facts. No grader keys, no arithmetic answer calculation."""
    require(set(public)=={'id','expr'},'nonpublic fields')
    q=public['expr'];claims=study_claims(facts,rules,q)
    def rank(f):
        x=f['expr'];return (-sum(a==b for a,b in zip(x,q)), -int(x[1]==q[1]), sum(abs(len(a)-len(b)) for a,b in zip(x,q)),digest(f))
    claims.sort(key=rank)
    # bounded shortlist, independent of exam key; retain every exact conflicting value if within capacity
    exact=[f for f in claims if f['expr']==q];exvals={f['value'] for f in exact}
    if len(exvals)>5 or not claims:return None
    selected=[];vals=[]
    for f in exact+claims:
        if f['value'] in vals:continue
        vals.append(f['value']);selected.append(f)
        if len(vals)==5:break
    if len(vals)<2:return None
    options=sorted(vals);random.Random(SEED+int(digest(public)[:12],16)).shuffle(options)
    graphs=[graph(q,f,options,SEED+int(digest(public)[:12],16)+i) for i,f in enumerate(selected)]
    query='calculate '+' '.join(q);texts=[v for v in options]
    return dict(graphs=graphs,options=options,query=query,texts=texts,retrieval=selected[0]['value'],source_claims=selected,exact_evidence_values=sorted(exvals))

def acquire(a,report):
    import nexus013a as acq
    cache=a.run/'acquired';cache.mkdir();report['acquisition']=[]
    def get(label,path):
        require(path.startswith(BASE) and (path==COLLECTION or re.fullmatch(re.escape(BASE)+r'modules/m\d+/index\.cnxml',path)),'unauthorized path')
        # Reuse actual 013A HTTPS transport, with a temporary catalog entry only.
        old=acq.CATALOG.copy();acq.CATALOG[label]=(path,'OpenStax Prealgebra 2e','xml')
        try:data,meta=acq.fetch(label)
        finally:acq.CATALOG.clear();acq.CATALOG.update(old)
        (cache/(label+'.snapshot')).write_bytes(data);write(cache/(label+'.provenance.json'),meta);report['acquisition'].append(meta)
        return xml(data)
    collection=get('collection',COLLECTION);chapters=[]
    for c in descendants(collection,'subcollection'):
        titles=children(c,'title')
        if titles and text(titles[0])=='Whole Numbers':chapters.append(c)
    require(len(chapters)==1,'chapter not found or ambiguous')
    modules=[e.get('document') for e in descendants(chapters[0],'module')];require(1<=len(modules)<=10 and len(set(modules))==len(modules) and all(re.fullmatch(r'm\d+',v or '') for v in modules),'invalid module catalog')
    facts=[];rules=[];exam=[];notes=[];report['modules']=[]
    for v in modules:
        root=get(v,BASE+'modules/'+v+'/index.cnxml');f,r,e,s,n=source_material(root,v);facts+=f;rules+=r;exam+=e;notes+=n
        title=children(root,'title');report['modules'].append(dict(id=v,title=text(title[0]) if title else v,facts=len(f),rules=len(r),gradeable_items=len(e),**s));print('ACQUIRED',v,report['modules'][-1],flush=True)
    facts=unique(facts,['expr','value']);rules=unique(rules,['lhs','rhs']);exam=unique(exam,['expr','answer']);require(facts and exam,'no machine-readable study facts or exam items')
    # Quarantine contradictory keys rather than choosing an answer. Never feed them to inference.
    keys=C.defaultdict(set)
    for e in exam:keys[tuple(e['expr'])].add(e['answer'])
    known={tuple(f['expr']) for f in facts};held=[e for e in exam if len(keys[tuple(e['expr'])])==1 and tuple(e['expr']) not in known]
    report['source_counts']=dict(study_claims=len(facts),source_rules=len(rules),study_paragraphs=len(notes),eligible_exam=len(exam),exact_study_overlap=sum(tuple(e['expr']) in known for e in exam),conflicting_exam_items=sum(len(keys[tuple(e['expr'])])>1 for e in exam),heldout_before_sampling=len(held))
    write(a.run/'study_claims.json',dict(facts=facts,rules=rules));write(a.run/'study_notes.json',notes)
    rng=random.Random(SEED);sample=[];control=[]
    for op in '+-*/':
        pool=[e for e in held if e['expr'][1]==op];rng.shuffle(pool);sample+=pool[:a.per_op]
        pool=[f for f in facts if f['expr'][1]==op];rng.shuffle(pool)
        control += [dict(expr=f['expr'],answer=f['value'],source=f['source']) for f in pool[:a.controls_per_op]]
    report['exam_sample_counts']={op:sum(e['expr'][1]==op for e in sample) for op in '+-*/'};report['exam_missing_operations']=[op for op,n in report['exam_sample_counts'].items() if n==0]
    require(sample,'empty heldout exam');return facts,rules,sample,control

def score(rows,assessment,dec):
    details=[];by=C.defaultdict(C.Counter)
    for r,z in zip(rows,assessment['details']):
        x=r['item'];expected=r['expected'][0];out=dict(z,expr=r['expr'],source=r['source'],expected=expected,options=x['options'] if x else [],retrieval=x['retrieval'] if x else None,exact_evidence_values=x['exact_evidence_values'] if x else [],source_claims=x['source_claims'] if x else [])
        # All rows count, including no evidence and answer absent from shortlist.
        out['candidate_contains_answer']=expected in out['options'];out['retrieval_correct']=out['retrieval']==expected;details.append(out)
        c=by[r['expr'][1]];c['total']+=1
        for k in ('correct','semantic_correct','hlr_correct','candidate_contains_answer','retrieval_correct'):c[k]+=int(out[k])
        c['hlr_decisive']+=int(out['hlr'] is not None);c['hlr_wrong']+=int(out['hlr'] is not None and not out['hlr_correct']);c['abstain']+=int(out['final'] is None);c['exact_evidence']+=int(bool(out['exact_evidence_values']))
    return dict(total=len(details),by_operation={k:dict(v) for k,v in by.items()},**{k:sum(v[k] for v in by.values()) for k in ('correct','semantic_correct','hlr_correct','candidate_contains_answer','retrieval_correct','hlr_decisive','hlr_wrong','abstain','exact_evidence')},details=details)

def run(a,report):
    import torch, nexus011 as lang, nexus012r6 as m, nexus014a as academy, nexus014dr2 as dr
    import nexus014academy_dr2r1a as prev_impl, nexus_academy_learn as learn
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    br3=prev_impl.base.br3;d=device_for(a.device);setup(SEED,d,threads=2)
    prev=read(a.dr2/'summary.json');cp=a.dr2/'selected.pt';parent=read(a.parent/'summary.json');sp=a.parent/'selected_available_a1.pt'
    require(prev['stage']=='NEXUS-014DR2' and prev['global_promotion'] and all(prev['gates'].values()) and prev['protected_unchanged'],'DR2 not promoted');require(parent['stage']=='NEXUS-014-ACADEMY-A1' and parent['status']=='AVAILABLE_CURRICULUM_PASS' and parent['protected_unchanged'],'A1 parent invalid');require(sha(cp)==prev['candidate_sha256'] and sha(sp)==parent['selected_sha256'],'parent hash mismatch')
    protected={**prev['protected_after'],**parent['protected_after'],str(cp):sha(cp),str(sp):sha(sp),str(a.parent/'summary.json'):sha(a.parent/'summary.json')};report['protected_before']=protected;require(all(Path(p).is_file() and sha(p)==h for p,h in protected.items()),'protected state mismatch')
    parser=dr.load_candidate(cp,d);parser.eval().requires_grad_(False);models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    r2=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);protected.update(r2.inputs);require(all(Path(p).is_file() and sha(p)==h for p,h in protected.items()),'R2 provenance mismatch');mem=r2.obj('anchor_labels.json')['words'];model=academy.cart.encode_model(r2.checkpoint('direct_candidate.pt')['state'],d);state=load(sp);require(state['parser_parent_sha256']==sha(cp),'parser parent mismatch');model.load_state_dict(state['model'],strict=True);model.eval().requires_grad_(False)
    # Re-run the exact DR2 historical exam before math acquisition.
    old_train,old_dev,old_exam=dr.c.old_rows(lang);control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=learn.compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24);report['dr2_regression']={'correct':sum(v['correct'] for v in controlled.values()),'documents':doc['hybrid_exact']};require(all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact'],'DR2 regression');print('DR2 REGRESSION',report['dr2_regression'],flush=True)
    facts,rules,exam,recall=acquire(a,report);print('MATERIAL',report['source_counts'],flush=True)
    def evaluate(items,label):
        # Build representations from public input only. Expected labels attached after graph construction.
        public=[dict(id=digest([label,i,e['expr'],e['source']]),expr=e['expr']) for i,e in enumerate(items)]
        packed=[build(p,facts,rules) for p in public]
        rows=[dict(id=p['id'],recipe=e['expr'][1],group=p['id'],item=x,expected=[e['answer']],expr=e['expr'],source=e['source']) for p,x,e in zip(public,packed,items)]
        with torch.no_grad():
            dec=learn.infer(rows,lang,parser,m,models,d,a.eval_batch,dr.cr1.neural_solve,prev_impl.parse_graphs)
            ans=learn.assess(model,academy.r1,rows,dec,d,torch,mem,br3,a.batch)
        # HLR ablation: same candidates and semantic prediction, remove HLR decision.
        result=score(rows,ans,dec);report[label]=result;print(label,{k:v for k,v in result.items() if k!='details'},flush=True)
    evaluate(recall,'studied_recall');evaluate(exam,'heldout_exam');report['status']='BASELINE_COMPLETE'

def self_test():
    raw=b'''<document xmlns:m="http://www.w3.org/1998/Math/MathML"><section class="key-concepts"><note><title>Identity Property</title><m:math><m:mi>a</m:mi><m:mo>+</m:mo><m:mn>0</m:mn><m:mo>=</m:mo><m:mi>a</m:mi></m:math></note></section><example><exercise id="s"><problem><m:math><m:mn>2</m:mn><m:mo>+</m:mo><m:mn>3</m:mn></m:math></problem><solution><m:math><m:mn>5</m:mn></m:math></solution></exercise></example><example><exercise id="s2"><problem><m:math><m:mn>3</m:mn><m:mo>+</m:mo><m:mn>4</m:mn></m:math></problem><solution>7</solution></exercise></example><section class="section-exercises"><exercise id="x"><problem><m:math><m:mn>9</m:mn><m:mo>+</m:mo><m:mn>0</m:mn></m:math></problem><solution>9</solution></exercise></section></document>'''
    f,r,e,_,_=source_material(xml(raw),'fixture');assert len(f)==2 and len(r)==1 and len(e)==1 and e[0]['answer']=='9';assert not any(x['value']=='9' for x in f)
    p=dict(id='q',expr=['9','+','0']);a=build(p,f,r);assert a and a['exact_evidence_values']==['9'] and '9' in a['options'];assert build(p,f,r)==build(p,f,r)
    # Source-key counterfactual cannot change evidence.
    e[0]['answer']='999';assert build(p,f,r)==a
    q=dict(id='novel',expr=['8','+','6']);b=build(q,f,r);assert b and not b['exact_evidence_values'] and '14' not in b['options']
    def reach(edges,start,goal):
        frontier=[start];seen=set()
        for v in frontier:
            if v==goal:return True
            if v in seen:continue
            seen.add(v);frontier.extend(y for x,y in edges if x==v and y not in seen)
        return False
    winners={i for g in a['graphs'] for i,c in enumerate(g['candidates']) if all(reach(g['edges'],c,t) for t in g['goals'])};assert {a['options'][i] for i in winners}=={'9'}
    assert not any(all(reach(g['edges'],c,t) for t in g['goals']) for g in b['graphs'] for c in g['candidates'])
    try:build(dict(p,answer='9'),f,r);raise AssertionError('answer admitted')
    except ValueError:pass
    assert normalized(['1',',','234','+','2'])==['1234','+','2'];assert normalized(['1',',','006'])==['1006'];assert numeric('1,2') is None;assert expr(['1','+','2','+','3']) is None;assert expr(['0','/','0']) is None
    print('SELF-TEST PASS: XML isolation, source grounding, unknown expression, key counterfactual, graph reachability, deterministic construction, public-field guard, numeric normalization',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015-MATH-BASELINE'));p.add_argument('--dr2',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--parent',type=Path,default=Path('runs/NEXUS-014-ACADEMY-A1'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--per-op',type=int,default=25);p.add_argument('--controls-per-op',type=int,default=5);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--self-test',action='store_true');a=p.parse_args();self_test()
    if a.self_test:return
    require(1<=a.per_op<=50 and 1<=a.controls_per_op<=10 and 1<=a.batch<=32 and 1<=a.eval_batch<=64,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-015-MATH-BASELINE',status='BLOCKED',new_parameters=0,weight_updates=0,source='OpenStax Prealgebra 2e, Whole Numbers, CC BY-NC-SA 4.0 as declared in collection metadata',limits=['Fixed chapter selected by human; no autonomous source selection or curriculum planning claim.','Source-specific CNXML adapter extracts supported numeric facts and a narrow class of explicit symbolic properties; no arbitrary prose interpretation or arithmetic solver.','Heldout source exercises with explicit numeric keys only, no exact worked-example overlap; not a full mathematics exam.','Five candidates shortlisted from studied evidence, not from answer key; correct answer can be absent, counted wrong. Retrieval-only, semantic-only, HLR and integrated scores reported.','Source-grounding and deterministic graph construction contribute to success; HLR validates reachability, not arbitrary numerical computation. No neural learning.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);zpath=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',zpath,flush=True)
    if report['status']!='BASELINE_COMPLETE':raise SystemExit(1)
if __name__=='__main__':main()
