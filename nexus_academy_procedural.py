"""NEXUS-015B: bounded symbolic procedure induction, with frozen TRIL HLR verification.
No arithmetic implementation, no exam-key access in inference, no neural changes.
Run from TRIL-Nexus alongside nexus_academy_organize.py and math_baseline.py.
The external hypothesis generator and executor are not neural learning. Unsupported
procedures remain unresolved. The source adapter accepts only explicit equations.
"""
import argparse, collections as C, itertools, json, random, re, time, traceback, zipfile
from pathlib import Path
import nexus_academy_math_baseline as b
import nexus_academy_organize as o

SEED=150201
require,read,write,sha,digest=b.require,b.read,b.write,b.sha,b.digest

def var(t): return isinstance(t,str) and t.startswith('?')
def term_size(t): return 1+sum(term_size(x) for x in t[1:]) if isinstance(t,tuple) else 1
def variables(t):
    if var(t): return {t}
    return set().union(*(variables(x) for x in t[1:])) if isinstance(t,tuple) else set()
def key(t): return json.dumps(t,ensure_ascii=False,separators=(',',':'))
def render(t): return t if isinstance(t,str) else t[0]+'('+','.join(map(render,t[1:]))+')'
def freeze(t): return tuple(freeze(v) for v in t) if isinstance(t,list) else t

def match(p,t,env):
    if var(p):
        if p in env:return env[p]==t
        env[p]=t;return True
    if isinstance(p,tuple):return isinstance(t,tuple) and len(p)==len(t) and p[0]==t[0] and all(match(x,y,env) for x,y in zip(p[1:],t[1:]))
    return p==t

def subst(t,env):
    if var(t):return env[t]
    return (t[0],*(subst(x,env) for x in t[1:])) if isinstance(t,tuple) else t

def generalize(a,b):
    """Least general generalization; shared differences retain shared variables."""
    dif={}
    def walk(x,y):
        if x==y:return x
        if isinstance(x,tuple) and isinstance(y,tuple) and len(x)==len(y) and x[0]==y[0]:return (x[0],*(walk(i,j) for i,j in zip(x[1:],y[1:])))
        k=(x,y)
        if k not in dif:dif[k]='?v'+str(len(dif))
        return dif[k]
    l=walk(a[0],b[0]);r=walk(a[1],b[1]);return l,r

def rule_ok(l,r): return isinstance(l,tuple) and l!=r and variables(r)<=variables(l) and term_size(l)+term_size(r)<=40

def rule(l,r,src,kind):
    return {'lhs':l,'rhs':r,'sources':sorted(set(src)),'kind':kind,'id':digest([l,r])[:24]}

def unique_rules(rows):
    out={}
    for r in rows:
        if r['id'] not in out:out[r['id']]=dict(r)
        else:out[r['id']]['sources']=sorted(set(out[r['id']]['sources']+r['sources']))
    return sorted(out.values(),key=lambda x:x['id'])

def induce(rows,cap=160):
    """Generic induction from observed, ground transformation pairs only."""
    groups=C.defaultdict(list);out=[]
    for r in rows:
        l,rr=r['lhs'],r['rhs']
        if isinstance(l,tuple) and not variables(l) and not variables(rr):groups[l[0]].append(r)
    for g in groups.values():
        for a,b0 in itertools.combinations(g,2):
            if a['lhs']==b0['lhs'] or not set(a['sources']).isdisjoint(b0['sources']):continue
            l,r=generalize((a['lhs'],a['rhs']),(b0['lhs'],b0['rhs']))
            if rule_ok(l,r) and variables(l):out.append(rule(l,r,a['sources']+b0['sources'],'induced'))
    out=unique_rules(out)
    return sorted(out,key=lambda r:(-len(r['sources']),term_size(r['lhs'])+term_size(r['rhs']),r['id']))[:cap]

def one_step(t,rules):
    for r in rules:
        env={}
        if match(r['lhs'],t,env):
            x=subst(r['rhs'],env)
            if x!=t:yield x,r['id'],()
    if isinstance(t,tuple):
        for i,v in enumerate(t[1:],1):
            for x,r,p in one_step(v,rules):yield t[:i]+(x,)+t[i+1:],r,(i,)+p

def solve(t,rules,terminal,depth=12,states=320,limit=8):
    """Open-ended bounded rewriting. No evaluation of arithmetic operators."""
    todo=C.deque([(t,[])]);seen={t};answers={};truncated=False
    while todo:
        x,path=todo.popleft()
        if path and terminal(x):
            answers.setdefault(x,path)
            if len(answers)>=limit:truncated=True;break
            continue
        if len(path)>=depth:
            if next(one_step(x,rules),None) is not None:truncated=True
            continue
        for y,r,p in one_step(x,rules):
            if y in seen:continue
            if term_size(y)>64 or len(seen)>=states:truncated=True;continue
            seen.add(y);todo.append((y,path+[{'rule':r,'position':p,'before':x,'after':y}]))
    return {'answers':answers,'truncated':truncated,'states':len(seen)}

def parse_term(ts,pattern=False):
    """Parse notation only, never evaluate it. The operator names are opaque to the engine."""
    i=0;prec={'+':1,'-':1,'*':2,'/':2}
    def atom():
        nonlocal i
        if i>=len(ts):raise ValueError('missing atom')
        v=ts[i];i+=1
        if v=='(':
            t=expression(0)
            if i>=len(ts) or ts[i]!=')':raise ValueError('unclosed grouping')
            i+=1;return t
        if re.fullmatch(r'\d+',v):return v
        if re.fullmatch(r'[a-z]',v):return '?'+v if pattern else v
        raise ValueError('unsupported atom')
    def expression(p):
        nonlocal i
        t=atom()
        while i<len(ts) and ts[i] in prec and prec[ts[i]]>=p:
            op=ts[i];i+=1;t=(op,t,expression(prec[op]+1))
        return t
    try:
        t=expression(0);return t if i==len(ts) else None
    except (ValueError,RecursionError):return None

def math_tokens(e):
    t=b.tag(e)
    if t in ('math','mrow','mstyle'):
        parts=[math_tokens(x) for x in e]
        if any(v is None for v in parts):return None
        return list(itertools.chain.from_iterable(parts))
    if t=='mfrac' and len(e)==2:
        a,bb=map(math_tokens,e)
        return ['(']+a+[')','/','(']+bb+[')'] if a and bb else None
    if t=='mo' and b.text(e) in ('(',')'):return [b.text(e)]
    return b.tokens(e)

def extract(snapshots,manifest):
    blocks=[];explicit=[];counts=C.Counter();all_facts=[]
    for mod in [v['id'] for v in manifest['modules']]:
        root=o.study_tree(snapshots[mod].read_bytes());f,rr,ee,_,notes=b.source_material(root,mod);require(not ee,'exam survived stripping');all_facts+=f;counts['study_paragraphs']+=len(notes)
        for r in rr:
            l=parse_term(r['lhs'],True);v=parse_term(r['rhs'],True)
            if l is not None and v is not None and rule_ok(l,v):explicit.append(rule(l,v,[r['source']],'explicit_source'))
        # Reserve whole exercises, not isolated equalities from the same solution.
        def visit(e,worked=False,skip=False):
            t=b.tag(e);worked=worked or t=='example' or (t=='note' and b.cls(e,'try'));skip=skip or (t=='note' and b.cls(e,'be-prepared'))
            if skip:return
            if worked and t=='exercise':
                loc=mod+':'+e.get('id','no-id-'+str(len(blocks)));pairs=[];steps=[]
                for x,y,i in b.exercise_pairs(e):
                    l=parse_term(list(x));pairs.append(rule(l,y,[loc],'worked_answer'))
                for sol in b.children(e,'solution'):
                    for mm in b.descendants(sol,'math'):
                        tt=b.normalized(math_tokens(mm));counts['solution_math_elements']+=1
                        if '=' not in tt:continue
                        counts['equation_elements']+=1;groups=[[]]
                        for token in tt:
                            if token=='=':groups.append([])
                            else:groups[-1].append(token)
                        terms=[parse_term(g) for g in groups]
                        if any(v is None for v in terms):counts['unsupported_equations']+=1;continue
                        for l,r in zip(terms,terms[1:]):
                            # Numeric results and symbolic intermediate rewrites, from explicit worked solution only.
                            if l is not None and r is not None and rule_ok(l,r) and not variables(l) and not variables(r):steps.append(rule(l,r,[loc],'worked_step'))
                pairs=unique_rules(pairs);steps=unique_rules(steps)
                if pairs or steps:blocks.append({'id':loc,'pairs':pairs,'steps':steps})
                return
            for child in e:visit(child,worked,skip)
        visit(root)
    require(len({v['id'] for v in blocks})==len(blocks),'duplicate source block')
    return blocks,unique_rules(explicit),dict(counts),b.unique(all_facts,['expr','value'])

def split_blocks(blocks):
    # Hold out complete source blocks. Prefer worked exercises that have clear answers.
    grouped=C.defaultdict(list)
    for block in blocks:
        ops={r['lhs'][0] for r in block['pairs'] if isinstance(r['lhs'],tuple)}
        grouped[next(iter(ops)) if len(ops)==1 else 'mixed'].append(block)
    train=[];dev=[];rng=random.Random(SEED)
    for op,g in sorted(grouped.items()):
        g=sorted(g,key=lambda x:x['id']);rng.shuffle(g);eligible=[v for v in g if v['pairs']]
        n=min(len(eligible),max(0,len(g)-1),max(1,len(g)//4)) if len(g)>=3 else 0
        reserved={v['id'] for v in eligible[:n]};dev.extend(v for v in g if v['id'] in reserved);train.extend(v for v in g if v['id'] not in reserved)
    probes=unique_rules([r for v in dev for r in v['pairs']]);keys={r['lhs'] for r in probes}
    # Avoid exact duplicate questions and contradictory formative keys.
    expected=C.defaultdict(set)
    for r in probes:expected[r['lhs']].add(r['rhs'])
    probes=[r for r in probes if len(expected[r['lhs']])==1]
    observed=unique_rules([r for v in train for r in v['pairs']+v['steps'] if r['lhs'] not in keys])
    require(not {v['id'] for v in train}&{v['id'] for v in dev},'source block leakage')
    return observed,probes,[v['id'] for v in train],[v['id'] for v in dev]

def numeric_terminal(t):return isinstance(t,str) and t.isdigit()
def evaluated(probes,rules,terminal=numeric_terminal):
    result=[]
    for p in probes:
        z=solve(p['lhs'],rules,terminal);ans=list(z['answers'])
        result.append({'lhs':p['lhs'],'expected':p['rhs'],'answers':ans,'correct':not z['truncated'] and ans==[p['rhs']],'wrong':any(x!=p['rhs'] for x in ans),'truncated':z['truncated']})
    return result

def verify_hypotheses(base,hypotheses,probes,terminal=numeric_terminal):
    # Numerical answer labels here belong to formative STUDY only, never the final exam.
    ref=evaluated(probes,base,terminal);out=[]
    for h in hypotheses:
        z=evaluated(probes,base+[h],terminal);gains=[i for i,(a,bb) in enumerate(zip(ref,z)) if not a['correct'] and bb['correct']]
        # Require two distinct novel formative answers and no conflicting output.
        # A rule which does not help is not promoted, even if it fits training examples.
        bad=[i for i,(a,bb) in enumerate(zip(ref,z)) if (a['correct'] and not bb['correct']) or (bb['wrong'] and not a['wrong']) or (bb['truncated'] and not a['truncated'])]
        out.append({'id':h['id'],'gains':gains,'conflicts':bad,'eligible':len(gains)>=2 and not bad,'result':z})
    return out,ref

def hlr_hypothesis(runtime,h,ev,seed):
    # The symbolic executor provides study validation observations. HLR checks
    # their conjunction; this is NOT a learned arithmetic or synthesis operation.
    q=['enough_support','consistent','bounded'];opts=['accept','defer'];obs=['enough_support' if len(ev['gains'])>=2 else 'insufficient_support','consistent' if not ev['conflicts'] else 'conflict','bounded' if not any(z['truncated'] for z in ev['result']) else 'truncated']
    # b.graph uses 3 positions and independent claims, not exam keys.
    gs=[b.graph(q,{'expr':obs,'value':'accept','source':h['id']},opts,seed),b.graph(q,{'expr':['defer','unresolved','review'],'value':'defer','source':'control'},opts,seed+1)]
    row={'id':digest(['hypothesis',h['id']]),'recipe':'procedure_validation','item':{'graphs':gs,'options':opts,'query':'verify study procedure','texts':opts}}
    decision=runtime.infer([row])[row['id']]
    # No parser gate. No fallback on an unsupported hypothesis.
    accepted=decision['winner']==0 and ev['eligible'] and obs[2]=='bounded'
    return accepted,decision,obs

def procedural_control(runtime):
    # Separate opaque-symbol control, not mathematics or an Academy exam result.
    observations=[rule(('F',('S',x)),('T',('F',x)),['demonstration:'+x],'worked_step') for x in ('a','b')]
    base=observations+[rule(('F','z'),'q',['base'],'worked_step')]
    candidates=induce(observations);require(len(candidates)==1,'control induction')
    terminal=lambda t:'F(' not in render(t)
    def chain(op,atom,n):
        for _ in range(n):atom=(op,atom)
        return atom
    probes=[rule(('F',chain('S','z',n)),chain('T','q',n),['control_formative:'+str(n)],'probe') for n in (1,2)]
    ev,_=verify_hypotheses(base,candidates,probes,terminal);ok,decision,obs=hlr_hypothesis(runtime,candidates[0],ev[0],SEED+550)
    bad=dict(ev[0],gains=[],eligible=False);rejected,bad_dec,_=hlr_hypothesis(runtime,candidates[0],bad,SEED+551)
    test=[rule(('F',chain('S','z',n)),chain('T','q',n),['control_test:'+str(n)],'probe') for n in (3,4,5)]
    before=evaluated(test,base,terminal);after=evaluated(test,base+(candidates if ok else []),terminal)
    return {'accepted':ok,'negative_control_rejected':not rejected and bad_dec['winner'] is None,'neural_validation':decision,'negative_neural_validation':bad_dec,'before':sum(x['correct'] for x in before),'after':sum(x['correct'] for x in after),'total':len(test),'rule':candidates[0],'test_details':after}

def exam_run(runtime,items,rules,label):
    rows=[];proofs=[]
    for i,e in enumerate(items):
        q=parse_term(e['expr']);z=solve(q,rules,numeric_terminal);vals=sorted(z['answers']);seed=SEED+i*31
        item=None
        # All generated answers, including competing results, are carried forward.
        # A unique bounded proof is verified against the observed input; no numeric distractors are fabricated.
        if vals and len(vals)<=5 and not z['truncated']:
            opts=vals if len(vals)>=2 else vals+['UNRESOLVED']
            graphs=[b.graph(e['expr'],{'expr':e['expr'],'value':v,'source':digest(z['answers'][v])},opts,seed+j) for j,v in enumerate(vals)]
            item={'graphs':graphs,'options':opts,'query':'calculate '+' '.join(e['expr']),'texts':opts}
        rows.append({'id':digest([label,i,e['expr'],e['source']]),'recipe':'procedural_exam','item':item});proofs.append(z)
    decisions={}
    for i in range(0,len(rows),16):decisions.update(runtime.infer(rows[i:i+16]))
    details=[]
    for e,row,z in zip(items,rows,proofs):
        d=decisions[row['id']];opts=row['item']['options'] if row['item'] else [];w=d['winner'];prediction=opts[w] if w is not None else None
        if prediction=='UNRESOLVED':prediction=None
        # Fail closed for conflicting proofs even if a neural error selects one.
        if len(z['answers'])!=1 or z['truncated']:prediction=None
        details.append({'expr':e['expr'],'source':e['source'],'expected':e['answer'],'generated':sorted(z['answers']),'proofs':z['answers'],'search_truncated':z['truncated'],'parser_ok':d['parser_ok'],'hlr_decision':d,'final':prediction,'correct':prediction==e['answer']})
    return {'total':len(details),'correct':sum(x['correct'] for x in details),'abstain':sum(x['final'] is None for x in details),'wrong':sum(x['final'] is not None and not x['correct'] for x in details),'answer_generated':sum(x['expected'] in x['generated'] for x in details),'details':details}

def self_test():
    # Opaque symbols: demonstrate induction of a recursive rule without arithmetic.
    a=rule(('F',('S','a')),('T',('F','a')),['demo1'],'step');bb=rule(('F',('S','b')),('T',('F','b')),['demo2'],'step');base=rule(('F','z'),'q',['base'],'step')
    h=induce([a,bb]);require(len(h)==1,'recursive induction');require(h[0]['lhs']==('F',('S','?v0')) and h[0]['rhs']==('T',('F','?v0')),'shared variable')
    q=('F',('S',('S','z')));answer=('T',('T','q'));end=lambda t: 'F(' not in render(t)
    require(solve(q,[a,bb,base],end)['answers']=={},'memorization control');z=solve(q,[a,bb,base]+h,end);require(list(z['answers'])==[answer] and len(z['answers'][answer])==3 and not z['truncated'],'recursive transfer')
    # A variable absent on lhs may not be invented on rhs.
    require(not induce([rule(('X','a'),'k',['d1'],'step'),rule(('X','b'),'l',['d2'],'step')]),'unbound output variable')
    cyc=rule(('G','a'),('G',('S','a')),['s'],'step');require(not solve(('G','a'),[cyc],numeric_terminal,depth=2)['answers'],'bounded search')
    require(parse_term(['2','+','3','*','4'])==('+','2',('*','3','4')),'notation parsing');require(not solve(('+','8','3'),[],numeric_terminal)['answers'],'no arithmetic oracle')
    require(parse_term(['a','+','0'],True)==('+','?a','0'),'pattern parsing')
    r=rule(('Q','?x'),'one',['s'],'rule');r2=rule(('Q','?x'),'two',['t'],'rule');require(len(solve(('Q','a'),[r,r2],lambda x:isinstance(x,str))['answers'])==2,'conflicting hypotheses')
    raw=b'<document xmlns:m="http://www.w3.org/1998/Math/MathML"><example><exercise id="one"><problem><m:math><m:mn>2</m:mn><m:mo>+</m:mo><m:mn>3</m:mn></m:math></problem><solution><m:math><m:mn>5</m:mn></m:math></solution></exercise></example><section class="section-exercises"><exercise><solution>secret</solution></exercise></section></document>'
    require('secret' not in b.text(o.study_tree(raw)),'exam isolation')
    # Validate that a candidate must demonstrate gains on independently reserved study pairs.
    gen=rule(('Q','?x'),'1',['a','b'],'induced');p=[rule(('Q',v),'1',['dev'+v],'probe') for v in ('x','y')];ev,_=verify_hypotheses([], [gen],p);require(ev[0]['eligible'],'formative transfer')
    p.append(rule(('Q','z'),'2',['devz'],'probe'));ev,_=verify_hypotheses([], [gen],p);require(not ev[0]['eligible'],'reject contradictory hypothesis')
    print('SELF-TEST PASS: opaque recursive induction, transfer, no arithmetic oracle, bounded search, conflicting proofs, source isolation, formative acceptance/rejection',flush=True)

def run(a,report):
    snapshots,protected,manifest=o.load_snapshots(a.baseline);report['protected_before']=protected
    blocks,explicit,stats,facts=extract(snapshots,manifest);observed,probes,train_ids,dev_ids=split_blocks(blocks)
    base=unique_rules(explicit+observed);hypotheses=induce(observed,a.max_hypotheses);report['source_inventory']={**stats,'worked_blocks':len(blocks),'explicit_rules':len(explicit),'observed_transformations':len(observed),'formative_probes':len(probes),'induced_hypotheses':len(hypotheses),'train_blocks':len(train_ids),'dev_blocks':len(dev_ids)};print('INVENTORY',report['source_inventory'],flush=True)
    # A missing study set is a genuine blocker, not a reason to synthesize arithmetic rules.
    require(observed and probes,'insufficient separate worked demonstrations')
    write(a.run/'study_split.json',{'train':train_ids,'formative':dev_ids,'probes':probes});runtime=o.Runtime(a,report)
    report['opaque_procedural_control']=procedural_control(runtime);print('OPAQUE CONTROL', {k:v for k,v in report['opaque_procedural_control'].items() if k in ('accepted','negative_control_rejected','before','after','total')},flush=True)
    verified,ref=verify_hypotheses(base,hypotheses,probes);accepted=[];trace=[]
    # Rank by evidence on formative material, NOT by final exam. Recheck jointly
    # after each addition; accepted hypotheses can never decrease formative score.
    hmap={h['id']:h for h in hypotheses};before=sum(v['correct'] for v in ref)
    for ev in sorted(verified,key=lambda z:(-len(z['gains']),len(z['conflicts']),z['id'])):
        h=hmap[ev['id']];current,_=verify_hypotheses(base+accepted,[h],probes);ev=current[0]
        if not ev['eligible']:
            trace.append({'hypothesis':h,'validation':ev,'status':'INSUFFICIENT_OR_CONTRADICTORY_STUDY_EVIDENCE'});continue
        ok,decision,obs=hlr_hypothesis(runtime,h,ev,SEED+len(trace)*2)
        trace.append({'hypothesis':h,'validation':ev,'hlr':decision,'observations':obs,'status':'ACCEPTED' if ok else 'DEFERRED'})
        if ok:accepted.append(h)
    after=sum(v['correct'] for v in evaluated(probes,base+accepted));report['formative']={'before':before,'after':after,'total':len(probes),'accepted':len(accepted)};write(a.run/'hypothesis_trace.json',trace)
    # Restore all observed study examples for final assessment, never its keys.
    all_observed=unique_rules(explicit+[r for v in blocks for r in v['pairs']+v['steps']]+[rule(parse_term(f['expr']),f['value'],[f['source']],'worked_answer') for f in facts]);frozen={'explicit_and_observed':all_observed,'induced':accepted};write(a.run/'procedures.json',frozen);report['procedures_sha256']=sha(a.run/'procedures.json')
    exam=o.final_exam(snapshots,manifest);old=read(a.baseline/'summary.json')['heldout_exam'];require([(e['expr'],e['source'],e['answer']) for e in exam]==[(e['expr'],e['source'],e['expected']) for e in old['details']],'exam mismatch')
    report['historical_baseline']={'correct':old['correct'],'total':old['total']};report['exams']={}
    # Same exam, open answers. Only hypothesis induction differs between arms.
    for name,rules in [('source_only',all_observed),('learned_procedures',all_observed+accepted)]:
        result=exam_run(runtime,exam,rules,name);report['exams'][name]=result;print('EXAM',name,{k:v for k,v in result.items() if k!='details'},flush=True)
    require(sha(a.run/'procedures.json')==report['procedures_sha256'],'procedure memory changed in exam');report['status']='PROCEDURAL_EVALUATED' if accepted else 'INSUFFICIENT_PROCEDURAL_EVIDENCE';print('FORMATIVE',report['formative'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015B-PROCEDURAL'));p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-015-MATH-BASELINE'));p.add_argument('--dr2',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--parent',type=Path,default=Path('runs/NEXUS-014-ACADEMY-A1'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--max-hypotheses',type=int,default=80);p.add_argument('--self-test',action='store_true');a=p.parse_args();self_test()
    if a.self_test:return
    require(1<=a.max_hypotheses<=160 and 1<=a.eval_batch<=64,'invalid budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report={'stage':'NEXUS-015B-PROCEDURAL','status':'BLOCKED','weight_updates':0,'new_parameters':0,'limits':['External generic term-rewriting and hypothesis induction, not neural plasticity or autonomous language interpretation.','Only explicitly parseable worked equations and existing symbolic properties; no prose interpretation or arithmetic primitives.','Formative validation uses complete reserved study blocks, not textbook exam answers.','HLR verifies observed hypothesis evidence and generated proof claims; symbolic engine constructs and executes the proof, not HLR.','Open-ended response, abstention if conflicting, truncated or unsupported.','No claim that sparse source examples suffice to discover arithmetic algorithms.','Opaque-symbol recursive control is separate from the mathematics score.']}
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);zp=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
            for name in ('study_split.json','hypothesis_trace.json','procedures.json'):
                if (a.run/name).is_file():z.write(a.run/name,name)
        print(report['status'],'REPORT',zp,flush=True)
    if report['status'] not in ('PROCEDURAL_EVALUATED','INSUFFICIENT_PROCEDURAL_EVIDENCE'):raise SystemExit(1)
if __name__=='__main__':main()
