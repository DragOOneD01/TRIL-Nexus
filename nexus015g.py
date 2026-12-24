"""015G: bounded, source-grounded procedural acquisition from live formal text.
No external teacher or arithmetic-answer shortlist. Generic interpreter for a
small functional match language; HLR validates branch selection from public
pattern evidence. This is system-level tool use, not autonomous prose reading.
Run from TRIL-Nexus; no existing artifacts modified.
"""
import argparse, collections, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus015c as c
import nexus015f as f

SEED=150701
CHECK=c.require
# Trusted source policy, not a curriculum. The function bodies are not shipped.
CATALOG={'formal-naturals':('/coq/coq/V8.18.0/theories/Init/Nat.v','Coq 8.18 Nat.v (LGPL-2.1)', 'natural number operations')}
PRIMS={'S':1,'fst':1,'snd':1,'@pair':2}
OPS={'+':(20,'left'),'-':(20,'left'),'*':(30,'left'),'/':(30,'left'),'mod':(30,'left'),'^':(40,'right')}
class Blocked(Exception): pass
class Missing(Blocked):
    def __init__(self,name): self.name=name;super().__init__('missing definition '+name)

def strip_comments(s):
    out=[];depth=0;i=0
    while i<len(s):
        if s[i:i+2]=='(*': depth+=1;i+=2
        elif s[i:i+2]=='*)' and depth: depth-=1;i+=2
        else:
            if not depth:out.append(s[i])
            i+=1
    if depth:raise Blocked('unclosed source comment')
    return ''.join(out)

# Only simple untyped positional declarations are indexed. No eval/exec/import
# of downloaded code. The actual program bodies are parsed into inert ASTs.
DECL=re.compile(r'(?m)^\s*(?:Fixpoint|Definition)\s+([A-Za-z][\w\']*)\s*([^\n]*?)\s*:=')
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_']*\Z")
TOKEN=re.compile(r"\s*([A-Za-z_][A-Za-z0-9_']*|[0-9]+|=>|[(),|+*/^\-])")
def source_index(raw):
    s=strip_comments(raw);decls={};notations={};arities=dict(PRIMS)
    # Coq sentence end: dot followed by whitespace or end, not qualified names.
    for match in DECL.finditer(s):
        name,params=match.groups();args=params.split()
        if not args or len(args)>6 or any(not NAME.fullmatch(x) for x in args) or len(set(args))!=len(args):continue
        end=re.search(r'\.(?=\s|$)',s[match.end():])
        if end is None:continue
        body=s[match.end():match.end()+end.start()].strip()
        body,_,suffix=body.partition('\nwhere ')
        if not suffix:
            spl=re.split(r'\s+where\s+',body,maxsplit=1);body=spl[0];suffix=spl[1] if len(spl)>1 else ''
        # Notation is read from the source; only syntax/precedence is built in.
        nm=re.search(r'"\w+\s+([^\s"]+)\s+\w+"\s*:=\s*\(\s*'+re.escape(name)+r'\b',suffix)
        if nm and nm[1] in OPS:notations[nm[1]]=name
        if name in decls:raise Blocked('duplicate declaration '+name)
        decls[name]={'params':args,'body':body.strip()};arities[name]=len(args)
    for nm in re.finditer(r'Infix\s+"([^"\n]+)"\s*:=\s*([A-Za-z][\w\']*)',s):
        if nm[1] in OPS and nm[2] in arities:notations[nm[1]]=nm[2]
    return decls,notations,arities

def tokenize(s):
    tokens=[];i=0
    while i<len(s):
        if not s[i:].strip():break
        m=TOKEN.match(s,i)
        if not m:raise Blocked('unsupported token near '+repr(s[i:i+30]))
        tokens.append(m[1]);i=m.end()
    return tokens

class Parser:
    def __init__(self,body,arities,notations):self.t=tokenize(body);self.i=0;self.ar=arities;self.notations=notations
    def peek(self):return self.t[self.i] if self.i<len(self.t) else None
    def pop(self,want=None):
        x=self.peek()
        if x is None or want is not None and x!=want:raise Blocked('expected '+str(want)+' got '+str(x))
        self.i+=1;return x
    def seq(self,fn):
        out=[fn()]
        while self.peek()==',':self.pop();out.append(fn())
        return out
    def pattern(self):
        x=self.pop()
        if x=='(':v=self.pattern();self.pop(')');return v
        if x=='S':return ('succ',self.pattern())
        if x=='O' or x.isdigit():return ('num',0 if x=='O' else int(x))
        if NAME.fullmatch(x):return ('bind',x)
        raise Blocked('unsupported pattern '+x)
    def atom(self):
        x=self.pop()
        if x=='(':
            v=self.expr()
            if self.peek()==',':self.pop();v=('call','@pair',[v,self.expr()])
            self.pop(')');return v
        if x=='match':
            vals=self.seq(self.expr);self.pop('with');branches=[]
            while self.peek()=='|':
                self.pop();ps=self.seq(self.pattern);self.pop('=>');body=self.expr()
                if len(ps)!=len(vals):raise Blocked('branch arity')
                branches.append((ps,body))
            self.pop('end')
            if not branches or len(branches)>4 or len(vals)>4:raise Blocked('match bounds')
            return ('match',vals,branches)
        if x=='O' or x.isdigit():return ('num',0 if x=='O' else int(x))
        if not NAME.fullmatch(x):raise Blocked('unsupported expression '+x)
        if x in self.ar:return ('call',x,[self.atom() for _ in range(self.ar[x])])
        return ('var',x)
    def expr(self,minimum=0):
        v=self.atom()
        while self.peek() in self.notations:
            op=self.peek();prec,assoc=OPS[op]
            if prec<minimum:break
            self.pop();rhs=self.expr(prec+(assoc=='left'));v=('call',self.notations[op],[v,rhs])
        return v
    def parse(self):
        x=self.expr()
        if self.peek() is not None:raise Blocked('unconsumed input '+str(self.peek()))
        return x

def dependencies(ast):
    kind=ast[0]
    if kind=='call':return {ast[1]}|set().union(*(dependencies(v) for v in ast[2]))
    if kind=='match':return set().union(*(dependencies(v) for v in ast[1]),*(dependencies(v[1]) for v in ast[2]))
    return set()

def bind(p,v,env):
    if p[0]=='num':return type(v) is int and v==p[1]
    if p[0]=='succ':return type(v) is int and v>0 and bind(p[1],v-1,env)
    if p[0]=='bind':
        if p[1]=='_':return True
        if p[1] in env:return env[p[1]]==v
        env[p[1]]=v;return True
    raise Blocked('unknown pattern')

def evidence(branches,vals):
    masks=[];bindings=[]
    for patterns,_ in branches:
        env={};mask=tuple(bind(p,v,env) for p,v in zip(patterns,vals));masks.append(mask);bindings.append(env)
    return tuple(masks),bindings

def graph_for_mask(mask,seed):
    # As in Academy Learn: each candidate has a private evidence branch.
    # Shared query goals encode argument-pattern compatibility, not exam keys.
    n=len(mask);w=len(mask[0]);used=2*n+w+1
    if used>16:raise Blocked('HLR graph capacity')
    size=next(v for v in (6,8,12,16) if v>=used);syms=list('ABCDEFGHIJKLMNOP');random.Random(seed).shuffle(syms)
    candidates=syms[:n];branches=syms[n:2*n];goals=syms[2*n:2*n+w];root=syms[2*n+w]
    ed={(root,v) for v in syms[:size] if v!=root}
    for i,br in enumerate(branches):
        ed.add((candidates[i],br));ed.update((br,g) for g,ok in zip(goals,mask[i]) if ok)
    return tuple(sorted(ed)),candidates,goals,size

class Selector:
    def __init__(self,solver=None):self.solver=solver;self.cache={};self.trace=[];self.calls=0
    def __call__(self,mask):
        self.calls+=1
        if mask not in self.cache:
            if self.solver is None:pred=[tuple(2 if ok else 16 for ok in row) for row in mask]
            else:pred=self.solver(mask)
            if len(pred)!=len(mask) or any(len(x)!=len(mask[0]) for x in pred):raise Blocked('invalid HLR output')
            # Exact source semantics: first matching branch. HLR must assess
            # all competing cases, including wildcard fallback. Unknown => abstain.
            if any(v not in (2,16) for row in pred for v in row):selected=None
            else:selected=next((i for i,row in enumerate(pred) if all(v==2 for v in row)),None)
            expected=next((i for i,row in enumerate(mask) if all(row)),None)
            # Structural safety check: do not execute a branch without binding.
            # No fallback to host answer if HLR failed; log disagreement.
            if selected!=expected:accepted=None
            else:accepted=selected
            self.cache[mask]=accepted;self.trace.append(dict(mask=mask,predictions=pred,selected=selected,accepted=accepted,structural_reference=expected))
        return self.cache[mask]

class VM:
    """Explicit-stack interpreter; only unary constructors and tuple operations
    are built in. All arithmetic functions must be acquired from definitions.
    No Python eval, arithmetic answer oracle, or execution of downloaded code.
    """
    def __init__(self,mem,select,limit=4000000,seconds=15):self.mem=mem;self.select=select;self.limit=limit;self.seconds=seconds
    def run(self,root):
        tasks=[('eval',root,{})];vals=[];steps=0;start=time.monotonic()
        while tasks:
            steps+=1
            if steps>self.limit or (steps%4096==0 and time.monotonic()-start>self.seconds):raise Blocked('execution budget exhausted')
            job=tasks.pop();kind=job[0]
            if kind=='eval':
                _,ast,env=job;t=ast[0]
                if t=='num':vals.append(ast[1])
                elif t=='var':
                    if ast[1] not in env:raise Blocked('unbound variable '+ast[1])
                    vals.append(env[ast[1]])
                elif t=='call':
                    name,args=ast[1:];tasks.append(('apply',name,len(args)));tasks.extend(('eval',x,env) for x in reversed(args))
                elif t=='match':
                    xs,branches=ast[1:];tasks.append(('choose',len(xs),branches,env));tasks.extend(('eval',x,env) for x in reversed(xs))
                else:raise Blocked('bad AST')
            elif kind=='apply':
                _,name,n=job;args=vals[-n:] if n else []
                if n:del vals[-n:]
                if name in PRIMS:
                    if n!=PRIMS[name]:raise Blocked('primitive arity')
                    if name=='S':
                        if type(args[0]) is not int or args[0]<0 or args[0]>=10000000:raise Blocked('constructor limit')
                        vals.append(args[0]+1)
                    elif name=='@pair':vals.append(tuple(args))
                    elif name in ('fst','snd'):
                        if not isinstance(args[0],tuple) or len(args[0])!=2:raise Blocked('not a pair')
                        vals.append(args[0][0 if name=='fst' else 1])
                else:
                    if name not in self.mem:raise Missing(name)
                    d=self.mem[name]
                    if len(d['params'])!=n:raise Blocked('function arity')
                    tasks.append(('eval',d['ast'],dict(zip(d['params'],args))))
            else:
                _,n,branches,env=job;args=vals[-n:];del vals[-n:];mask,bindings=evidence(branches,args);i=self.select(mask)
                if i is None:raise Blocked('HLR branch unresolved')
                tasks.append(('eval',branches[i][1],env|bindings[i]))
            if len(tasks)>1500000 or len(vals)>1500000:raise Blocked('stack bound')
        if len(vals)!=1:raise Blocked('invalid evaluation stack')
        return vals[0],steps

class Library:
    def __init__(self,run,fixture=None):self.run=run;self.fixture=fixture;self.index=None;self.events=[];self.source_hash=None
    def open(self,reason):
        if self.index is not None:return
        if self.fixture is not None:raw=self.fixture.encode();meta={'mode':'fixture'}
        else:
            import nexus013a as acq
            key=next(iter(CATALOG));path,label,_=CATALOG[key];old=acq.CATALOG.copy()
            CHECK(getattr(acq,'HOST','')=='raw.githubusercontent.com','unexpected 013A host')
            acq.CATALOG[key]=(path,label,'text')
            try:raw,meta=acq.fetch(key)
            finally:acq.CATALOG.clear();acq.CATALOG.update(old)
            (self.run/'source.snapshot').write_bytes(raw);c.write(self.run/'source_provenance.json',meta)
        self.source_hash=hashlib.sha256(raw).hexdigest();self.index=source_index(raw.decode('utf-8-sig'));self.events.append(dict(event='ACQUIRE_SOURCE',reason=reason,sha256=self.source_hash,metadata=meta,indexed=len(self.index[0])))
    def import_def(self,name,mem,active=()):
        if name in PRIMS or name in mem:return
        if name in active:return # structural recursion; evaluator is bounded
        if len(active)>16:raise Blocked('dependency depth')
        self.open(name);decls,notations,arities=self.index
        if name not in decls:raise Missing(name)
        src=decls[name];ast=Parser(src['body'],arities,notations).parse();deps=sorted(dependencies(ast)-{name}-set(PRIMS))
        self.events.append(dict(event='DISCOVER_PREREQUISITES',goal=name,dependencies=deps,already_known=[x for x in deps if x in mem]))
        for dep in deps:self.import_def(dep,mem,active+(name,))
        mem[name]=dict(params=src['params'],ast=ast,dependencies=deps,source_sha256=self.source_hash,definition_sha256=c.digest(src));self.events.append(dict(event='STORE_PROCEDURE',name=name,dependencies=deps))

# Objective notation (not a program or answer). It is resolved against the
# notation declarations of the acquired document, never a hidden exam key.
def objective(row,lib=None,notations=None):
    x,op,y=row
    nt=notations if notations is not None else (lib.index[1] if lib and lib.index else {})
    if op not in nt:raise Missing('notation:'+op)
    if op=='/' and int(y)==0:raise Blocked('division by zero outside objective')
    return ('call',nt[op],[('num',int(x)),('num',int(y))])

def attempt(expr,mem,select,notations,limit,seconds):
    try:
        v,steps=VM(mem,select,limit,seconds).run(objective(expr,notations=notations));return {'answer':str(v) if type(v) is int else None,'steps':steps}
    except Blocked as exc:return {'answer':None,'reason':str(exc)}

def study(lib,mem,select,diagnostics,limit,seconds):
    log=[]
    for expr in diagnostics:
        old=attempt(expr,mem,select,lib.index[1] if lib.index else {},limit,seconds)
        if old['answer'] is not None:log.append(dict(expr=expr,before=old,after=old,acquired=[]));continue
        n=len(lib.events)
        try:
            lib.open('unresolved objective '+expr[1]);ast=objective(expr,lib);lib.import_def(ast[1],mem)
            after=attempt(expr,mem,select,lib.index[1],limit,seconds)
        except Blocked as exc:after={'answer':None,'reason':str(exc)}
        log.append(dict(expr=expr,before=old,after=after,acquired=[x['name'] for x in lib.events[n:] if x['event']=='STORE_PROCEDURE']))
    return log

def self_test():
    # Unrelated synthetic recursive procedures test the generic interpreter.
    text='''Fixpoint walk a b :=\n match a with | O => b | S k => S (walk k b) end.\nFixpoint repeat a b :=\n match a with | O => O | S k => walk b (repeat k b) end.\nDefinition choose a b :=\n match a,b with | O,_ => b | S k,S l => walk k l | _,_ => a end.\nDefinition nested a b :=\n match a with | O => (a,b) | S k => match b with | O => (k,a) | S l => (k,l) end end.\nDefinition take a b := fst (nested a b).\nInfix "+" := walk : nat_scope.\nInfix "*" := repeat : nat_scope.\n'''
    lib=Library(None,text);mem={};sel=Selector();tests=[]
    def test(name,ok):CHECK(ok,'self-test '+name);tests.append(name)
    test('cold abstention',attempt(['2','*','3'],mem,sel,{},1000,1)['answer'] is None)
    log=study(lib,mem,sel,[['2','*','3']],10000,1)
    test('recursive dependency discovered',log[0]['acquired']==['walk','repeat'])
    test('transfer',attempt(['4','*','5'],mem,sel,lib.index[1],10000,1)['answer']=='20')
    test('reuse',study(lib,mem,sel,[['2','+','9']],10000,1)[0]['acquired']==[])
    lib.import_def('choose',mem);lib.import_def('take',mem)
    vm=VM(mem,sel,10000,1)
    test('multi pattern',vm.run(('call','choose',[('num',3),('num',4)]))[0]==5)
    test('ordered wildcard',vm.run(('call','choose',[('num',0),('num',4)]))[0]==4)
    test('nested match and tuple',vm.run(('call','take',[('num',3),('num',4)]))[0]==2)
    test('persistent serialization',VM(json.loads(json.dumps(mem)),Selector()).run(('call','walk',[('num',4),('num',5)]))[0]==9)
    test('HLR ablation',attempt(['4','*','5'],mem,Selector(lambda m:[tuple(-1 for _ in row) for row in m]),lib.index[1],10000,1)['answer'] is None)
    test('missing prerequisite',attempt(['4','*','5'],{k:v for k,v in mem.items() if k!='walk'},sel,lib.index[1],10000,1)['answer'] is None)
    test('budget',attempt(['4','*','5'],mem,sel,lib.index[1],1,1)['answer'] is None)
    try:Parser('__import__(x)',{},{}).parse();raise AssertionError('unsafe syntax')
    except Blocked:tests.append('unsupported syntax rejected')
    test('graph bounds',graph_for_mask(((True,False),(True,True)),1)[3] in (6,8,12,16))
    notation_fixture='''Fixpoint combine a b :=
 match a with | O => b | S k => S (k + b) end
 where "a + b" := (combine a b) : nat_scope.
Fixpoint scale a b :=
 match a with | O => O | S k => b + k * b end
 where "a * b" := (scale a b) : nat_scope.
'''
    lib2=Library(None,notation_fixture);m2={};ss=Selector();study(lib2,m2,ss,[['3','*','4']],10000,1)
    test('source infix declarations and precedence',attempt(['6','*','7'],m2,ss,lib2.index[1],10000,1)['answer']=='42')
    test('unknown symbol not fabricated',attempt(['3','-','2'],m2,ss,lib2.index[1],10000,1)['answer'] is None)
    test('counterfactual branch output',attempt(['2','*','3'],m2,Selector(lambda mask:[tuple(16 if v else 2 for v in x) for x in mask]),lib2.index[1],10000,1)['answer'] is None)
    test('memory contains procedures not exam answers',all(set(v)=={'params','ast','dependencies','source_sha256','definition_sha256'} for v in m2.values()))
    print('SELF-TEST',len(tests),'PASS (symbolic reference)',flush=True);return tests

def run(a,r):
    import nexus012r6 as m,nexus011 as lang,nexus014dr2 as dr
    from nexus.learning import setup,device_for
    device=device_for(a.device);setup(SEED,device,threads=a.threads)
    prev=c.read(a.previous/'summary.json');pm=a.previous/'adaptive_memory.json';CHECK(prev['status']=='SYSTEM_PREREQUISITE_DISCOVERY_PASS' and all(prev['gates'].values()) and prev['protected_unchanged'],'015F not validated');CHECK(c.sha(pm)==prev['memory_sha256']['adaptive'],'015F memory hash mismatch')
    retained=c.read(pm);protected=dict(prev['protected_after'])
    for p in (a.previous/'summary.json',pm,a.baseline/'summary.json',Path(f.__file__),Path(c.__file__)):
        if str(p) in protected:CHECK(c.sha(p)==protected[str(p)],'protected hash mismatch')
        protected[str(p)]=c.sha(p)
    r['protected_before']=protected;CHECK(all(Path(p).is_file() and c.sha(p)==h for p,h in protected.items()),'protected state changed')
    cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt';dr2=c.read(cp.parent/'summary.json');CHECK(dr2['global_promotion'] and c.sha(cp)==dr2['candidate_sha256'],'DR2 checkpoint not promoted')
    r9=m.r.r9;models,_,_=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),device);core=c.tensor_hash(models['core']);parser=dr.load_candidate(cp,device);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v])
    def history():
        h=c.history_probe(a,m,models,device);return {k:h[k] for k in ('total','matches')}
    r['history_before']=history();r['dr2_before']=c.dr2_probe(a,m,models,parser,lang,dr,control,device);CHECK(r['history_before']['matches']==r['history_before']['total'] and r['dr2_before']['correct']==82 and r['dr2_before']['documents']==23,'historical baseline mismatch')
    def solve(mask):
        ed,cs,gs,size=graph_for_mask(mask,SEED+int(c.digest(mask)[:8],16));jobs=[m.r.r7.Input('formal-branch',ed,x,y,'epistemic',size,'base') for x in cs for y in gs];out=dr.cr1.neural_solve(m,models,jobs,device,a.eval_batch)
        return [tuple(out[i:i+len(gs)]) for i in range(0,len(out),len(gs))]
    # No examination answers are loaded into study. Diagnostic operands are
    # generated independently; study sees only an objective and missing symbols.
    # Multiplication first deliberately leaves addition as a discoverable dependency.
    diagnostic=[['2','*','3'],['5','/','2'],['7','-','3'],['4','+','2']]
    lib=Library(a.run);sel=Selector(solve);mem={};r['study']=study(lib,mem,sel,diagnostic,a.steps,a.seconds_per_item);r['acquisition_trace']=lib.events
    CHECK(lib.index is not None,'source not acquired');nt=lib.index[1];r['source_notations']=nt;r['learned_definitions']=list(mem)
    path=a.run/'formal_memory.json';c.write(path,mem);memory_hash=c.sha(path);mem=c.read(path);r['memory_sha256']=memory_hash
    np=a.run/'notation_map.json';c.write(np,nt);notation_hash=c.sha(np);nt=c.read(np);r['notation_sha256']=notation_hash
    # Freeze acquired memory before opening benchmark. Grading keys stay in
    # this outer harness, never in the VM, selector, or acquisition policy.
    old_exam=c.read(a.baseline/'summary.json')['heldout_exam']['details'];public=[x['expr'] for x in old_exam];CHECK(len(public)==60,'baseline exam changed')
    # New transfer problems are generated AFTER the memory is frozen. Only
    # the grading harness uses native arithmetic, after all outputs exist.
    rng=random.Random(a.exam_seed);seen={tuple(x) for x in public+diagnostic};fresh=[]
    for op in '+-*/':
        n=0
        while n<12:
            x,y=rng.randint(0,49),rng.randint(1,19)
            if op=='-' and x<y:x,y=y,x
            # Division means Euclidean quotient for this new formal test.
            q=[str(x),op,str(y)]
            if tuple(q) in seen:continue
            seen.add(tuple(q));fresh.append(q);n+=1
    r['fresh_exam_seed']=a.exam_seed
    host=Selector();ablate=Selector(lambda mask:[tuple(-1 for _ in row) for row in mask]);t=time.monotonic()
    def evaluate(items,label):
        out=[]
        for i,expr in enumerate(items):
            print('EXAM',label,i+1,len(items),' '.join(expr),flush=True)
            outputs={name:attempt(expr,memory,selector,nt,a.steps,a.seconds_per_item) for name,memory,selector in [('integrated',mem,sel),('symbolic_control',mem,host),('no_hlr',mem,ablate),('before',{},sel)]}
            out.append(dict(expr=expr,**outputs))
        return out
    rows=evaluate(public,'historical');new_rows=evaluate(fresh,'fresh')
    for row,answer in zip(rows,old_exam):row['expected']=answer['expected']
    # GRADER ONLY. This function is not reachable from the VM, study policy,
    # HLR selector, or answer generator. Exact arithmetic is a reference key.
    def reference(expr):
        x,op,y=expr;x,y=int(x),int(y)
        if op=='+':return str(x+y)
        if op=='-':return str(x-y)
        if op=='*':return str(x*y)
        if op=='/':return str(x//y)
        raise ValueError('bad grader operation')
    for row in new_rows:row['expected']=reference(row['expr'])
    r['exam_details']=rows;r['fresh_exam_details']=new_rows
    def grade(key,subset):return dict(total=len(subset),correct=sum(x[key]['answer']==x['expected'] for x in subset),wrong=sum(x[key]['answer'] is not None and x[key]['answer']!=x['expected'] for x in subset),abstain=sum(x[key]['answer'] is None for x in subset))
    arms=('before','integrated','symbolic_control','no_hlr');r['exam']={k:grade(k,rows) for k in arms};r['fresh_exam']={k:grade(k,new_rows) for k in arms};r['by_operation']={op:{k:grade(k,[x for x in rows if x['expr'][1]==op]) for k in arms} for op in '+-*/'}
    r['exam_seconds']=time.monotonic()-t;r['hlr_trace']=sel.trace;r['hlr_branch_calls']=sel.calls;r['hlr_unique_evidence_patterns']=len(sel.cache)
    r['015f_retention']=f.replay(prev['details'],r9,models,device,a.eval_batch,retained,'adaptive')
    for stage,dirname,field in [('015d','NEXUS-015D-PROCEDURAL-ACQUISITION','after'),('015e','NEXUS-015E-HIERARCHICAL-LEARNING','hierarchical')]:
        previous=c.read(a.checkpoints/dirname/'summary.json');r[stage+'_retention']=f.replay(previous['details'],r9,models,device,a.eval_batch,retained,field)
    r['history_after']=history();r['dr2_after']=c.dr2_probe(a,m,models,parser,lang,dr,control,device)
    r['gates']={'source_acquired':bool(lib.source_hash and mem),'persistent_memory':c.sha(path)==memory_hash and c.sha(np)==notation_hash and c.sha(a.run/'source.snapshot')==lib.source_hash,'exam_no_wrong_accept':r['exam']['integrated']['wrong']==r['fresh_exam']['integrated']['wrong']==0,'integrated_gain_over_baseline':r['exam']['integrated']['correct']>sum(x['correct'] for x in old_exam),'mastery_historical':r['exam']['integrated']['correct']>=54,'mastery_fresh':r['fresh_exam']['integrated']['correct']>=44,'retention':r['history_before']==r['history_after'] and r['dr2_before']==r['dr2_after'] and all(r[k]['matches']==r[k]['total'] for k in ('015d_retention','015e_retention','015f_retention')) and c.tensor_hash(models['core'])==core}
    r['status']='SYSTEM_FORMAL_ACQUISITION_PASS' if all(r['gates'].values()) else 'SYSTEM_FORMAL_ACQUISITION_PARTIAL';print('EXAM',r['exam'],'GATES',r['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015G-AUTONOMOUS-ACQUISITION'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-015F-PREREQUISITE-DISCOVERY'));p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-015-MATH-BASELINE'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--threads',type=int,default=4);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--steps',type=int,default=4000000);p.add_argument('--seconds-per-item',type=float,default=15);p.add_argument('--exam-seed',type=int,default=150709);p.add_argument('--self-test',action='store_true');a=p.parse_args();tests=self_test()
    if a.self_test:return
    CHECK(1<=a.threads<=16 and 1<=a.eval_batch<=32 and 1<=a.history_cases<=64 and 1000<=a.steps<=30000000 and 1<=a.seconds_per_item<=60,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();r=dict(stage='NEXUS-015G',status='BLOCKED',new_parameters=0,weight_updates=0,self_tests=tests,limits=['Human-configured allowlist and diagnostic operation goals; not unrestricted autonomous web search.','Human-authored formal source, not natural language; source functions parsed by a restricted deterministic interpreter, never executed as Python or Coq.','Host pattern binding and source order define semantics; HLR validates branch evidence, with symbolic-only control. HLR is not claimed to invent arithmetic algorithms.','015F memory retained and retested, not directly mapped from R/S programs to arithmetic. No parser veto; formal parser is deterministic syntax adapter.','Exam 60 original OpenStax items and 48 independently generated new arithmetic questions. Native arithmetic used only for fresh grading, after all predictions; no keys in study or inference. Budget exhaustion counts as abstention.','No automatic production promotion.'])
    try:run(a,r)
    except Exception as exc:r.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(r['traceback'],flush=True)
    finally:
        if 'protected_before' in r:
            r['protected_after']={p:c.sha(p) if Path(p).is_file() else None for p in r['protected_before']};r['protected_unchanged']=r['protected_before']==r['protected_after']
            if not r['protected_unchanged']:r['status']='INTEGRITY_FAILURE'
        r['seconds']=time.perf_counter()-t;c.write(a.run/'summary.json',r);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for k in ('formal_memory.json','notation_map.json','source_provenance.json'):
                if (a.run/k).is_file():z.write(a.run/k,k)
        print(r['status'],'REPORT',out,flush=True)
    if r['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
