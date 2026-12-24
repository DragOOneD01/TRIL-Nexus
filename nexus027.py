"""NEXUS-027. Bidirectional grounding by demonstrated consequences.
Uses the actual post-math IR3 runtime, 015E acquisition and 010 journal.
Controlled command clauses, supplied clause boundaries; no neural training.
"""
import argparse, hashlib, json, os, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015ir3 as ir
import nexus015e as school
from nexus015c import tensor_hash
ROOT=Path(__file__).resolve().parent
NAME='NEXUS-027-COGNITIVE-TRANSLATOR'
IR2=Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION')
IR3=Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION')
SEED=270027
# Teacher material exclusively. Runtime receives only wording and observations.
LESSONS={
 'double':('double the value','make it twice as large','multiply the value by two'),
 'div2':('halve the value, rounding down','take the lower integer half','divide by two and discard the fraction'),
 'pred':('subtract one','take the preceding natural number','decrease it by one'),
 'square':('square the value','multiply the number by itself','raise the value to the second power'),
 'sqrt':('take the integer square root','find the largest integer whose square is no greater','round the square root down'),
 'log2':('take the integer base-two logarithm','find the greatest exponent of two that fits','round the base-two logarithm down'),
}

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def sha(p):return ir.c.sha(p)
def write(p,v):ir.c.write(p,v)

def normalize(text):
    # No semantic rules. Exact identity after normalization of case/whitespace.
    return ' '.join(text.casefold().split())

class Lexicon:
    def __init__(self,mod,journal=None):
        self.mod=mod
        self.j=journal if journal is not None else mod.Journal()
    def identity(self,phrase):
        s=normalize(phrase)
        return ir.ident('027-language-v1',s)
    def lookup(self,phrase):
        rid=self.identity(phrase)
        rows=self.j.active()
        key=ir.bipolar(rid)
        row=self.mod.Index(rows).exact_get(key) if len(rows)>=2 else next((r for r in rows if r.key==key),None)
        if row is None:return None
        require(row.id==rid and row.graph==(('wording',normalize(phrase)),),'lexical identity collision')
        return row.typed[0][1] if row.typed[0][0]=='verified' else None
    def record(self,phrase,procedure,trace_id):
        rid=self.identity(phrase)
        prev=self.j.latest.get(rid)
        data=(('verified',procedure),('evidence',trace_id)) if procedure else (('unresolved','?'),('evidence',trace_id))
        self.j.append(self.mod.Record(rid,1 if prev is None else prev.revision+1,ir.bipolar(rid),data,(('wording',normalize(phrase)),)))
    def forward(self,clauses):
        result=[self.lookup(p) for p in clauses]
        return tuple(result) if result and all(result) else None
    def forward_text(self,text):
        # Segment using only previously acquired lexical entries. Multiple
        # segmentations that disagree on native meaning are unresolved.
        words=normalize(text).split()
        if not words or len(words)>120:return None
        lex={}
        for row in self.j.active():
            if row.typed[0][0]=='verified':
                lex[tuple(row.graph[0][1].split())]=row.typed[0][1]
        paths={0:{()}}
        for i in range(len(words)):
            if i not in paths:continue
            for tokens,op in lex.items():
                j=i+len(tokens)
                if tuple(words[i:j])!=tokens:continue
                dst=paths.setdefault(j,set())
                for q in paths[i]:
                    if len(q)<16:dst.add(q+(op,))
                    if len(dst)>64:return None
        out=paths.get(len(words),set())
        return next(iter(out)) if len(out)==1 else None
    def reverse(self,program):
        result=[]
        for op in program:
            choices=sorted({r.graph[0][1] for r in self.j.active() if r.typed[0]==('verified',op)},
                           key=lambda t:(len(t),t))
            if not choices:return None
            result.append(choices[0])
        return result or None

def execute(x,program,value,a):
    # The existing VM executes the actual acquired formal definitions. No
    # Python arithmetic or teacher outcomes enter this function.
    if value is None or not program or any(op not in x.mem or len(x.mem[op]['params'])!=1 for op in program):
        return None
    ast=('num',value)
    for op in program:ast=('call',op,[ast])
    try:
        ans,_=ir.g.VM(x.mem,x.select,a.steps,a.seconds_per_item).run(ast)
        return ans if type(ans) is int else None
    except ir.g.Blocked:return None

def interact(x,lex,clauses,value,a,native=None):
    p=lex.forward_text(clauses) if isinstance(clauses,str) else lex.forward(clauses)
    # Native evidence independent of text always reaches the VM.
    if native is not None:
        q=tuple(native)
        return dict(status='INDEPENDENT_NATIVE',proposal=p,program=q,answer=execute(x,q,value,a),wording=lex.reverse(q))
    if p is None:return dict(status='CLARIFY',program=None,answer=None,wording=None)
    if value is None:return dict(status='MISSING_VALUE',program=p,answer=None,wording=lex.reverse(p))
    ans=execute(x,p,value,a)
    return dict(status='ANSWER' if ans is not None else 'UNRESOLVED',program=p,answer=ans,wording=lex.reverse(p))

def prepare(x,a):
    # Arity discovered from acquired definitions. No fixed procedure list in
    # learner. Build actual HLR-backed counterfactual predictions once.
    names=sorted(k for k,v in x.mem.items() if len(v['params'])==1)
    require(len(names)>=2,'insufficient acquired unary procedures')
    candidates={(k,):() for k in names}
    ps=[];tabs=[]
    for i in range(1,17):
        ps.append(SimpleNamespace(id='observation-'+str(i),query=i,nodes=range(0,1000000)))
        tabs.append({(k,i):execute(x,(k,),i,a) for k in names})
    return candidates,ps,tabs

def lesson(lex,wording,bank,observe,budget,prior=None):
    candidates,ps,tabs=bank
    calls=[]
    def witness(i):
        result=observe(ps[i].query)
        calls.append(dict(world=ps[i].id,input=ps[i].query,observed=result))
        return result
    entry,log=school.study(candidates,ps,tabs,witness,budget)
    selected=entry.get('program') if entry['status']=='VERIFIED' else None
    # 015E uses the joined program string. Candidates here are singleton native
    # procedure names, so this is unambiguous. No phrase-to-op table is supplied.
    require(selected is None or (selected,) in candidates,'invalid acquired program')
    evidence_id=ir.c.digest([normalize(wording),calls,log])
    prior_verified=lex.lookup(wording)
    conflict=prior_verified is not None and prior_verified!=selected
    if conflict:selected=None
    lex.record(wording,selected,evidence_id)
    eliminated=prior is not None and any(t.get('survivors') is not None and prior not in t['survivors'] for t in log['observations'])
    return dict(wording=wording,prior=prior,acquired=selected,verified=selected is not None,
                recovered=prior is not None and selected is not None and prior!=selected and eliminated,
                prior_eliminated=eliminated,conflict=conflict,
                observations=calls,trace=log,evidence_id=evidence_id)

# Independent synthetic teacher. Only used by callback for chosen demonstrations
# and by the grader AFTER inference. Not imported by the learner functions.
def teacher(op,v):
    import math
    ops={'double':lambda:2*v,'div2':lambda:v//2,'pred':lambda:max(0,v-1),'square':lambda:v*v,
         'sqrt':lambda:math.isqrt(v),'log2':lambda:max(0,v.bit_length()-1)}
    return ops[op]()

def grade(oplist,v):
    for op in oplist:v=teacher(op,v)
    return v

def restore(a,r):
    h=ir.c.read(IR3/'summary.json')
    require(sha(IR3/'summary.json')=='093ab8ad77a7c5acb7169c4b1f4344fdf7699f22465c61c2407f9029b12d8fe6',
            'IR3 identity mismatch')
    require(sha(IR2/'summary.json')=='d23725f9d2156014c625039b632f7650dcd168df763566fd28ab5f8c978c9e6f',
            'IR2 identity mismatch')
    require(h['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and all(h['gates'].values()),'IR3 not validated')
    x=ir.ready(a,r)
    for p,d in h['protected_after'].items():
        require(sha(p)==d,'IR3 protected artifact changed '+p)
        r['protected_before'][p]=d
    j=IR3/'epistemic_memory.jsonl'
    require(sha(j)==h['snapshot_reuse']['journal_sha256'],'global journal changed')
    x.evidence=ir.EvidenceMemory.restore(x.mod,j)
    r['protected_before'].update({str(j):sha(j),str(IR3/'summary.json'):sha(IR3/'summary.json')})
    r['parent']=dict(stage=h['stage'],definitions=sorted(x.mem),global_records=len(x.evidence.j.active()))
    return x,h

def native_baseline(x,a,h):
    import nexus011 as lang
    voc=lang.VOC;ret={}
    x.select.cache.clear()
    try:ok=ir.retention(a,x,ret)
    finally:lang.VOC=voc
    require(ok and ret['math_retention']['correct']==h['math_retention']['correct'],'historical retention mismatch')
    return {k:{f:v for f,v in ret[k].items() if f!='details'} for k in ('history','dr2','015d','015e','015f','math_retention')}

def semantic_proposal(sem,lex,phrase):
    if sem is None:return None
    known=[row for row in lex.j.active() if row.typed[0][0]=='verified']
    if not known:return None
    try:rank=sem.rank(phrase,[row.graph[0][1] for row in known])
    except Exception as e:return dict(procedure=None,error=str(e))
    if not rank or rank[0][1] is None:return None
    i,score=rank[0]
    return dict(procedure=known[i].typed[0][1],wording=known[i].graph[0][1],score=score)

def experiment(x,a,r,sem=None):
    rng=random.Random(SEED)
    lex=Lexicon(x.mod)
    bank=prepare(x,a)
    r['native_candidates']=[list(k) for k in bank[0]]
    r['native_predictions']=[dict(input=p.query,outputs={k[0]:t[k[0],p.query] for k in bank[0]}) for p,t in zip(bank[1],bank[2])]
    material=[(p,op) for op,phrases in LESSONS.items() for p in phrases[:2]]
    rng.shuffle(material);logs=[]
    for p,op in material:
        z=lesson(lex,p,bank,lambda v:teacher(op,v),a.budget)
        z['grade']=z['acquired']==op
        logs.append(z)
        print(p,'=>',z['acquired'],'observations',len(z['observations']),flush=True)
    file=a.run/'language_memory.jsonl';lex.j.save(file)
    lex=Lexicon(x.mod,x.mod.Journal.restore(file))
    # Composed instructions are held out; half the numeric values are beyond study 1..16.
    tests=[]
    for i in range(a.count):
        ops=rng.sample(list(LESSONS),2)
        clauses=[rng.choice(LESSONS[op][:2]) for op in ops]
        v=rng.randint(17,21) if i%2==0 else rng.randint(2,7)
        # Native math execution budget may limit large composed values. Grade
        # abstentions explicitly rather than drop cases. Combinations are new.
        actual=interact(x,lex,' '.join(clauses),v,a)
        native=interact(x,lex,[],v,a,native=ops)
        expected=grade(ops,v)
        reverse=lex.reverse(ops)
        roundtrip=lex.forward_text(' '.join(reverse)) if reverse is not None else None
        tests.append(dict(clauses=clauses,expected_program=ops,input=v,expected=expected,
                          actual=actual,native=native,reverse=reverse,
                          roundtrip=roundtrip,correct=actual['program']==tuple(ops) and actual['answer']==expected,
                          native_correct=native['answer']==expected,reverse_correct=roundtrip==tuple(ops)))
    # Exact unstudied paraphrases must abstain until they receive evidence.
    unknown=[]
    for op,phrases in LESSONS.items():
        p=phrases[2]
        before=interact(x,lex,[p],19,a)
        independent=interact(x,lex,[p],19,a,native=[op])
        proposal=semantic_proposal(sem,lex,p)
        # Advisory Academy result cannot create a verified memory entry.
        z=lesson(lex,p,bank,lambda v:teacher(op,v),a.budget,proposal['procedure'] if proposal else None)
        # A separate, deliberately incorrect hypothesis measures recovery by
        # selected evidence without poisoning the verified memory.
        wrong=rng.choice([k[0] for k in bank[0] if k[0]!=op])
        control=lesson(Lexicon(x.mod),p,bank,lambda v:teacher(op,v),a.budget,wrong)
        after=interact(x,lex,[p],19,a)
        missing=interact(x,lex,[p],None,a)
        unknown.append(dict(phrase=p,before=before,independent=independent,proposal=proposal,acquisition=z,wrong_proposal_control=control,after=after,missing=missing,
             expected=teacher(op,19),correct=after['program']==(op,) and after['answer']==teacher(op,19),
             independent_correct=independent['answer']==teacher(op,19),
             missing_correct=missing['status']=='MISSING_VALUE' and missing['answer'] is None))
    # Contradictory witnesses cannot establish a unique meaning from a single
    # inconsistent study. The same phrase is quarantined as unresolved.
    bad='a contradictory demonstration'
    z=lesson(lex,bad,bank,lambda v:999999,a.budget)
    contradiction=lex.lookup(bad) is None and not z['verified']
    # Reuse actual evidence revision semantics: a previously verified wording
    # receiving a different demonstrated meaning must become unresolved.
    ctrl=Lexicon(x.mod)
    aop,bop=list(LESSONS)[:2]
    lesson(ctrl,bad,bank,lambda v:teacher(aop,v),a.budget)
    rev=lesson(ctrl,bad,bank,lambda v:teacher(bop,v),a.budget)
    contradiction=contradiction and rev['conflict'] and ctrl.lookup(bad) is None
    lex.j.save(a.run/'language_memory_final.jsonl')
    lex2=Lexicon(x.mod,x.mod.Journal.restore(a.run/'language_memory_final.jsonl'))
    persistent=all(lex2.lookup(p)==lex.lookup(p) for p,_ in material) and all(lex2.lookup(q['phrase'])==lex.lookup(q['phrase']) for q in unknown)
    r.update(study=logs,exam=tests,unseen=unknown,contradiction=z,revision_control=rev,
             counts=dict(learned=sum(z['grade'] for z in logs),study=len(logs),observations=sum(len(z['observations']) for z in logs),
                         correct=sum(z['correct'] for z in tests),native=sum(z['native_correct'] for z in tests),total=len(tests),
                         reverse=sum(z['reverse_correct'] for z in tests),recovered=sum(q['correct'] and q['wrong_proposal_control']['recovered'] for q in unknown),
                         unseen=len(unknown),selector_calls=x.select.calls,branch_masks=len(x.select.cache)))
    r['gates']=dict(lesson=all(z['grade'] for z in logs),translation=all(z['correct'] for z in tests),
         native=all(z['native_correct'] for z in tests),reverse=all(z['reverse_correct'] for z in tests),
         unknown_abstention=all(q['before']['status']=='CLARIFY' for q in unknown),
         independent_native=all(q['independent_correct'] for q in unknown),
         recovered=all(q['correct'] and q['wrong_proposal_control']['recovered'] for q in unknown),
         missing_values=all(q['missing_correct'] for q in unknown),contradiction=contradiction,persistence=persistent,
         hlr_used=x.select.solver is not None and x.select.calls>0)
    print(r['counts'],flush=True)
    return lex,bank

def console(x,lex,bank,a,sem):
    print('TRIL / verified language memory. Enter wording, or quit.',flush=True)
    print('Known wording can be concatenated. Supply a natural-number input separately; blank = missing.')
    while True:
        try:phrase=input('You > ').strip()
        except (EOFError,KeyboardInterrupt):break
        if phrase.casefold()=='quit':break
        if not phrase:continue
        prog=lex.forward_text(phrase)
        if prog is None:
            hint=semantic_proposal(sem,lex,phrase)
            print('CLARIFY. Academy hypothesis (unverified):',hint)
            if input('Teach this wording through observations? [y/N] ').strip().lower()!='y':continue
            def observe(v):
                raw=input('Independent expected result for input '+str(v)+' (? to stop): ').strip()
                if not raw.isdigit():raise ValueError('Observation not supplied')
                return int(raw)
            try:
                z=lesson(lex,phrase,bank,observe,a.budget,hint.get('procedure') if hint else None)
                print(json.dumps(z,ensure_ascii=False))
                lex.j.save(a.run/'language_memory_interactive.jsonl')
            except (ValueError,RuntimeError,EOFError,KeyboardInterrupt):
                print('UNRESOLVED. No unsupported meaning certified.')
                continue
        raw=input('Value (blank if unknown) > ').strip()
        if raw and not raw.isdigit():
            print('A nonnegative integer is needed.');continue
        value=int(raw) if raw else None
        print(json.dumps(interact(x,lex,phrase,value,a),ensure_ascii=False))

def main():
    os.chdir(ROOT)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',default='cuda',choices=('cuda','cpu','auto'))
    p.add_argument('--count',type=int,default=24)
    p.add_argument('--budget',type=int,default=6)
    p.add_argument('--interactive',action='store_true')
    a=p.parse_args()
    require(2<=a.budget<=16 and 1<=a.count<=128,'invalid budgets')
    a.previous=IR2;a.checkpoints=Path('runs');a.threads=4;a.eval_batch=12;a.history_cases=8
    a.steps=4000000;a.seconds_per_item=15.
    a.run=Path('runs')/NAME/str(time.time_ns());a.run.mkdir(parents=True,exist_ok=False)
    r=dict(stage=NAME,status='ERROR',new_parameters=0,weight_updates=0,
           limitations=['Controlled unary math phrases; memory-driven segmentation of concatenated learned wordings, no general grammar.',
                        'Exact memory keys; Academy can propose a meaning for unseen wording, independent demonstrations are needed for certification. Reverse wording retrieved from acquired memory, not free generation.',
                        'Independent synthetic teacher and bounded native candidate inventory.',
                        'No semantic inference about arbitrary unseen English.'])
    try:
        x,h=restore(a,r)
        registry={**x.models,'investigator':x.inv,'premise_verifier':x.ver,'evidence_net':x.ev}
        before={k:tensor_hash(v) for k,v in registry.items()}
        r['retention_before']=native_baseline(x,a,h)
        import nexus015j as bridge
        a.r2_report=None
        sem=bridge.Semantic(a,x,r)
        semantic_before=tensor_hash(sem.model)
        lex,bank=experiment(x,a,r,sem)
        r['gates']['academy_unchanged']=semantic_before==tensor_hash(sem.model)
        r['retention_after']=native_baseline(x,a,h)
        r['gates']['retention']=r['retention_before']==r['retention_after']
        r['gates']['models_unchanged']=before=={k:tensor_hash(v) for k,v in registry.items()}
        r['status']='BOUNDED_PASS' if all(r['gates'].values()) else 'FAIL_OR_PARTIAL'
        if a.interactive:
            try:console(x,lex,bank,a,sem)
            except (EOFError,KeyboardInterrupt):pass
    except Exception as e:
        r.update(error=str(e),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        r['protected_unchanged']=all(Path(p).is_file() and sha(p)==d for p,d in r.get('protected_before',{}).items()) if r.get('protected_before') else None
        if r['protected_unchanged'] is False:r['status']='INTEGRITY_FAILURE'
        write(a.run/'summary.json',r)
        out=a.run.parent.parent/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.iterdir():z.write(f,f.name)
            z.write(__file__,'source/nexus027.py')
        print(r['status'],r.get('gates'),out,flush=True)
    return int(r['status'] in ('ERROR','INTEGRITY_FAILURE'))
if __name__=='__main__':raise SystemExit(main())
