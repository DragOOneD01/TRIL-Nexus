"""NEXUS-017 — Academy semantic learning, bounded directed-relational transfer.
Uses native Academy 96D representation, original HRL/Frontier, replay, and
014CR1 evidence-based recovery. No new neural parameters, no 016 head.
Public roster, relation domain and sentence boundaries are supplied. This is
not general English parsing or a full 8-lesson Academy certification.
"""
import argparse, copy, hashlib, itertools, json, random, re, time, traceback, zipfile
from pathlib import Path
from collections import Counter
from types import SimpleNamespace

SEED = 171701
SYMBOLS = 'ABCDEF'
DOMAINS = ('road','containment')
# Educational renderers only. Never called by the inference path.
FACT = {
 'road': {
  'train': ('A road goes from {a} to {b}.','A road leads to {b} from {a}.','{a} connects to {b} by a one-way road.','{b} is reached by a road starting at {a}.'),
  'dev': ('Starting at {a}, the road ends at {b}.','The road arriving at {b} starts in {a}.'),
  'exam': ('{a} is the departure point of a route ending at {b}.','The endpoint of the road out of {a} is {b}.','A route into {b} originates at {a}.','{b} lies at the far end of a one-way road out of {a}.')},
 'containment': {
  'train': ('{a} is inside {b}.','{b} contains {a}.','{a} is directly enclosed by {b}.','{b} holds {a} directly.'),
  'dev': ('Inside {b} there is {a}.','{a} is kept directly within {b}.'),
  'exam': ('{b} is the immediate container of {a}.','{a} occupies the interior of {b}.','The object housed directly by {b} is {a}.','Around {a} is the enclosing object {b}.')}
}
QUERY = {
 'road': {
  'train': ('How many road links lead from {a} to {b}?','How many road links to {b} starting at {a}?','Starting at {a}, how many links to reach {b}?'),
  'dev': ('What is the road distance in links from {a} to {b}?','To arrive at {b} from {a}, how many links?'),
  'exam': ('Find the shortest directed route in links beginning at {a} and ending at {b}.','To get to {b}, count the shortest route starting in {a}.','What is the minimum number of links for a trip out of {a} into {b}?')},
 'containment': {
  'train': ('How many nesting links go from {a} to {b}?','How many enclosing layers up to {b} starting at {a}?','Starting with {a}, how many container links reach {b}?'),
  'dev': ('What is the nesting distance from {a} to {b}?','How many layers to {b} when beginning inside at {a}?'),
  'exam': ('Count the minimum number of enclosing steps beginning with {a} and ending with {b}.','To get outward to {b}, count the nesting steps starting with {a}.','Find the shortest chain of containers leading out of {a} into {b}.')}
}
NAMES = {
 'train': ('Arlo','Bela','Cora','Davin','Elin','Faro','Galen','Hira','Ivo','Jora','Kian','Luma'),
 'dev': ('Maren','Nilo','Orin','Pava','Quin','Riva','Soren','Tala','Ulan','Vira','Wren','Xara'),
 'exam': ('Yara','Zeno','Aster','Bram','Cleo','Dara','Enzo','Freya','Gita','Hugo','Isla','Juno')}


def require(ok, msg):
    if not ok: raise RuntimeError(msg)


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def write(p, obj):
    Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def distance(edges, start, goal):
    """Environment/scorer ONLY; not the model's answer implementation."""
    todo=[(start,0)]; seen=set()
    for node,k in todo:
        if node==goal: return k
        if node in seen: continue
        seen.add(node);todo.extend((b,k+1) for a,b in edges if a==node and b not in seen)
    return 16


def public_case(world):
    return {k:world[k] for k in ('id','domain','roster','statements','questions')}


def make_world(split,domain,i,rng):
    roster=rng.sample(NAMES[split],6)
    # Randomly labeled graph with two disconnected components. Train uses
    # 3+3 or 4+2 chains; independent exam adds a branching tree and 5+1
    # is intentionally avoided (all six entities must appear in facts).
    nodes=list(SYMBOLS);rng.shuffle(nodes)
    a,b,c,d,e,f=nodes
    shape=i%3
    if shape==0: edges=[(a,b),(b,c),(c,d),(e,f)]; target=(a,d); disputed=(b,c)
    elif shape==1: edges=[(a,b),(b,c),(d,e),(e,f)]; target=(a,c); disputed=(a,b)
    else:
        # Branch orientation held out as a composition structure.
        if split=='exam': edges=[(a,b),(c,b),(b,d),(e,f)];target=(a,d);disputed=(a,b)
        else: edges=[(a,b),(b,c),(c,d),(f,e)];target=(a,d);disputed=(b,c)
    rng.shuffle(edges); ix=edges.index(disputed)
    fmt=[rng.choice(FACT[domain][split]) for _ in edges]
    def render(t,pair):return t.format(a=roster[SYMBOLS.index(pair[0])],b=roster[SYMBOLS.index(pair[1])])
    texts=[render(t,pair) for t,pair in zip(fmt,edges)]
    queries=[target,target[::-1],(a,f)]
    qs=[render(rng.choice(QUERY[domain][split]),pair) for pair in queries]
    reversed_edges=list(edges);reversed_edges[ix]=disputed[::-1]
    reversed_texts=list(texts);reversed_texts[ix]=render(fmt[ix],disputed[::-1])
    return dict(id=f'{split}:{domain}:{i}',domain=domain,roster=roster,statements=texts,questions=qs,
                gold_edges=edges,gold_queries=queries,gold_distances=[distance(edges,*q) for q in queries],
                disputed=ix,counterfactual_statements=reversed_texts,counterfactual_edges=reversed_edges,
                counterfactual_distances=[distance(reversed_edges,*q) for q in queries],shape=shape)


def make_data(ntrain,ndev,nexam):
    out={}
    for k,(sp,n) in enumerate((('train',ntrain),('dev',ndev),('exam',nexam))):
        rng=random.Random(SEED+1009*k)
        out[sp]=[make_world(sp,domain,i,rng) for domain in DOMAINS for i in range(n)]
    return out


def lexical_bind(text,roster):
    """Nonsemantic interface: exact public name matches, no order/role rules.
    Normalize known names to roster aliases to test relational transfer rather
    than learning an arbitrary new name embedding. No gold edge is accepted.
    """
    require(len(roster)==6 and len(set(x.casefold() for x in roster))==6,'six unique roster names required')
    require(all(re.fullmatch(r'[A-Za-z]+',x) for x in roster),'single-word roster names only')
    lookup={name.casefold():s for s,name in zip(SYMBOLS,roster)}
    found=[]
    def sub(m):
        key=m.group(0).casefold()
        if key not in lookup:return m.group(0)
        s=lookup[key];found.append(s);return 'entity '+s.lower()
    normalized=re.sub(r'\b[A-Za-z]+\b',sub,text)
    ids=sorted(set(found)); require(len(ids)==2,'expected exactly two distinct public entity mentions')
    return normalized,ids


def item(text,roster,uid):
    normalized,ids=lexical_bind(text,roster)
    opts=[tuple(ids),tuple(ids[::-1])]
    # Candidate order is fixed by unordered identifiers, never mention order.
    desc=[f'origin entity {x.lower()} destination entity {y.lower()}' for x,y in opts]
    return dict(id=uid,item=dict(query=normalized,texts=desc,options=opts))


def rows_of(world):
    return [item(t,world['roster'],world['id']+f':f{i}') for i,t in enumerate(world['statements'])]+[item(t,world['roster'],world['id']+f':q{i}') for i,t in enumerate(world['questions'])]


def supervised(world):
    rows=rows_of(public_case(world));gold=world['gold_edges']+world['gold_queries']
    for r,p in zip(rows,gold):r['target']=r['item']['options'].index(tuple(p))
    return rows


def validate_data(data):
    norm={k:{r['item']['query'].casefold() for w in ww for r in rows_of(public_case(w))} for k,ww in data.items()}
    require(all(not norm[a]&norm[b] for a,b in itertools.combinations(norm,2)),'normalized text overlap')
    require(all(not set(NAMES[a])&set(NAMES[b]) for a,b in itertools.combinations(NAMES,2)),'name leakage')
    for ww in data.values():
        for w in ww:
            require(set(x for p in w['gold_edges'] for x in p)==set(SYMBOLS),'invalid graph roster')
            require(w['gold_distances'][0] in (2,3) and w['gold_distances'][1:]==[16,16],'invalid target')
            require(w['counterfactual_distances'][0]==16,'counterfactual does not change answer')
            supervised(w)
    return dict(counts={k:len(v) for k,v in data.items()},normalized_overlap=0,disjoint_name_pools=True,exam_templates_held_out=True,exam_branch_shape_held_out=True)


def self_test():
    data=make_data(8,4,8);v=validate_data(data)
    w=data['exam'][0];p=public_case(w);require(not any(k.startswith('gold') for k in p),'public leak')
    z=rows_of(p);require(len(z)==7,'row count')
    changed=copy.deepcopy(w);changed['gold_edges']=list(reversed(w['gold_edges']));require(rows_of(public_case(changed))==z,'gold leakage')
    # Lexical adapter never selects a direction.
    a=item('Arlo contains Bela.',['Arlo','Bela','Cora','Davin','Elin','Faro'],'a');b=item('Bela contains Arlo.',['Arlo','Bela','Cora','Davin','Elin','Faro'],'b')
    require(a['item']['options']==b['item']['options'] and a['item']['query']!=b['item']['query'],'order leak')
    print('SELF TEST PASS',v,flush=True)


class Runtime:
    def __init__(self,a,report):
        import torch
        from nexus.learning import setup,device_for
        from nexus.checkpoint import load,save
        import nexus014a as academy
        import nexus014br3 as br3
        import nexus_academy_learn as learn
        import nexus012r6 as m
        import nexus014cr1 as cr1
        import nexus009 as r9
        import nexus_academy_rules as rc
        import academy_a1_extension as ext
        self.t=torch;self.F=torch.nn.functional;self.r1=academy.r1;self.br3=br3;self.learn=learn;self.m=m;self.cr1=cr1;self.a=a;self.save=save
        self.d=device_for(a.device);setup(SEED,self.d,threads=a.threads)
        self.protected=report.setdefault('protected_before',{})
        def protect(p,expected=None):
            p=Path(p);h=sha(p);require(expected is None or h==expected,'hash mismatch '+str(p));self.protected[str(p)]=h
        self.protect=protect
        for mod in (academy,br3,learn,m,cr1,r9,rc,ext):protect(Path(mod.__file__))
        print('LOADING ACADEMY PARENTS AND HISTORICAL REPLAY',flush=True)
        root=a.checkpoints
        lp=root/'NEXUS-014-ACADEMY-LEARN';ap=root/'NEXUS-014-ACADEMY-A1'
        ls=read(lp/'summary.json');ass=read(ap/'summary.json');lcp=lp/'selected_structured.pt';acp=ap/'selected_available_a1.pt'
        for path in (lp/'summary.json',ap/'summary.json'):protect(path)
        require(ls.get('status')=='STRUCTURED_CURRICULUM_PASS' and ls.get('positive_heldout_delta'),'Learn parent not accepted')
        require(ass.get('selected_sha256') and ass.get('protected_unchanged'),'A1 selected checkpoint lacks integrity evidence')
        protect(lcp,ls['selected_sha256']);protect(acp,ass['selected_sha256'])
        lstate=load(lcp);astate=load(acp);require(astate['semantic_parent_sha256']==sha(lcp),'A1 parent mismatch')
        self.learn_parent=academy.cart.encode_model(lstate['model'],self.d).requires_grad_(False)
        self.teacher=academy.cart.encode_model(astate['model'],self.d).requires_grad_(False)
        self.model=copy.deepcopy(self.teacher).requires_grad_(True)
        self.original_count=sum(p.numel() for p in self.teacher.parameters());require(sum(p.numel() for p in self.model.parameters())==self.original_count,'architecture changed')
        # Native historical semantic curricula, same loader and replay as Academy.
        ar1=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);ar2=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report)
        old=ar1.obj('curriculum.json');natural=ar2.obj('curriculum.json');self.mem=ar2.obj('anchor_labels.json')['words']
        self.original=academy.cart.encode_model(ar2.checkpoint('direct_candidate.pt')['state'],self.d).requires_grad_(False)
        self.protected.update(ar1.inputs);self.protected.update(ar2.inputs)
        self.hist={sp:{l:(old[l][sp],{}) for l in self.r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],self.mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
        self.hist['exam']['r1_wordnet_no_memory']=(old['wordnet']['exam'],{})
        # Replay the actual previously studied Academy rows, not their exams.
        config=SimpleNamespace(curriculum=root/'NEXUS-014-ACADEMY-CURRICULUM',composition=root/'NEXUS-014-ACADEMY-COMPOSITION',rules=a.rules,config=a.config,cues=a.cues)
        olddata,ev=learn.load_inputs(config,report);plan,*_=rc.load_curriculum(config.curriculum);pack=rc.read(a.rules);cfg=rc.read(a.config);ex=rc.read(a.extension)
        self.protected.update(report['curriculum_inputs']);protect(a.extension)
        cues={rc.digest({'rule_id':t['rule_id'],'bindings':t['bindings']}):t for t in rc.read(a.cues)['templates']}
        valid=lambda text:0<len(self.r1.tokenize(text))<=self.r1.TOKENS
        extra,diag=ext.expand(plan,pack,ex,valid);new,diag2=ext.new_compositions(plan,pack,cfg,ex,valid)
        self.old={}
        for sp in ('train','dev_candidate','exam_candidate'):
            rr=learn.prepare(olddata[sp],ev,cues,sp)+extra[sp]+new[sp]
            self.old[sp]=[r for r in rr if r['item'] is not None and all(valid(s) for s in [r['item']['query'],*r['item']['texts']])]
        require(all(self.old.values()),'no Academy replay/evaluation rows')
        report['academy_replay_counts']={k:len(v) for k,v in self.old.items()}
        self.models,hashes,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=root),self.d)
        for k,path in r9.CHECKPOINTS.items():protect(root/path,hashes[k])
        report['architecture']=dict(core='original HRL / 005R7 Frontier / 006 Controller',semantic='native 014 Academy 96D',parent='selected_available_a1.pt',parameters=self.original_count,new_parameters=0,graph_core_frozen=True,parser_016_used=False)
        self.core_hash={k:self.tensor_hash(v) for k,v in self.models.items()}
        print('CHECKING HISTORICAL SEMANTIC RETENTION BASELINE',flush=True)
        self.history_base={sp:br3.history_eval(self.teacher,self.r1,self.hist[sp],self.d) for sp in ('dev','exam')}
        self.history_orig={sp:br3.history_eval(self.original,self.r1,self.hist[sp],self.d) for sp in ('dev','exam')}
        self.old_base={sp:self.old_score(self.teacher,self.old[sp]) for sp in ('dev_candidate','exam_candidate')}
        report['old_academy_before']=self.old_base
        print('PARENTS LOADED / Academy replay',report['academy_replay_counts'],flush=True)

    def tensor_hash(self,model):
        h=hashlib.sha256()
        for k,v in model.state_dict().items():h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
        return h.hexdigest()

    def predict(self,model,rr):
        model.eval();out=[]
        with self.t.no_grad():
            for i in range(0,len(rr),self.a.batch):
                for z in self.learn.logits(model,self.r1,rr[i:i+self.a.batch],self.d,self.t,self.mem,self.br3):
                    vals=z.detach().cpu().tolist();order=sorted(range(len(vals)),key=lambda j:(-vals[j],j));out.append((order[0],vals,vals[order[0]]-vals[order[1]]))
        return out

    def binding(self,model,worlds):
        rr=[r for w in worlds for r in supervised(w)];pp=self.predict(model,rr);correct=sum(p[0]==r['target'] for p,r in zip(pp,rr))
        return dict(correct=correct,total=len(rr),accuracy=correct/len(rr))

    def old_score(self,model,rr):
        pp=self.predict(model,rr);out={}
        for r,p in zip(rr,pp):
            x=out.setdefault(r['recipe'],dict(correct=0,total=0));x['total']+=1;x['correct']+=int(r['item']['options'][p[0]] in r['expected'])
        return out

    def retention(self,model,sp):
        now=self.br3.history_eval(model,self.r1,self.hist[sp],self.d)
        ret=self.br3.history_compare(self.hist[sp],self.history_base[sp],now)
        orig=self.br3.history_compare(self.hist[sp],self.history_orig[sp],now)
        key='dev_candidate' if sp=='dev' else 'exam_candidate';old=self.old_score(model,self.old[key]);base=self.old_base[key]
        # No more than 1 pp aggregate historical semantic degradation, nor
        # more than 1 example / 1 pp per previously studied recipe.
        ok=self.br3.safe_history(ret) and self.br3.safe_history(orig) and all(old[k]['correct']>=v['correct']-max(1,int(.01*v['total'])) for k,v in base.items())
        return dict(pass_=ok,history_parent=ret,history_original=orig,academy=old,academy_before=base)

    def solve(self,requests):
        jobs=[]
        for uid,edges,query in requests:
            es=tuple(sorted(set(tuple(e) for e in edges)));size=len(set(x for e in es for x in e));require(size==6,'graph must contain all six public nodes')
            jobs.append(self.m.r.r7.Input(uid,es,query[0],query[1],'epistemic',size,'base'))
        out=[]
        for i in range(0,len(jobs),64):out.extend(self.cr1.neural_solve(self.m,self.models,jobs[i:i+64],self.d,self.a.eval_batch))
        require(len(out)==len(jobs),'HRL output length');return out

    def train_verified(self,worlds,report):
        # The independent educational world is available ONLY in study.
        req=[];meta=[]
        for w in worlds:
            for i,p in enumerate(w['gold_edges']):
                req.extend([(w['id'],w['gold_edges'],p),(w['id'],w['gold_edges'],p[::-1])]);meta.append((w['id'],i))
        pp=self.solve(req);verified={k for k,p in zip(meta,zip(pp[::2],pp[1::2])) if p==(1,16)}
        report['training_hrl_verified']={'correct':len(verified),'total':len(meta)}
        out=[]
        for w in worlds:
            rr=supervised(w)
            # Question intent is direct educational feedback; not certified by
            # graph reachability (the latter cannot establish user intent).
            out.extend(r for i,r in enumerate(rr[:4]) if (w['id'],i) in verified);out.extend(rr[4:])
        print('HRL STUDY VERIFICATION',report['training_hrl_verified'],flush=True)
        return out

    def evaluate(self,model,worlds,tag):
        # This function first builds and runs PUBLIC-only inference; grading
        # happens after HRL predictions are returned. No gold graph in solver.
        traces=[];requests=[]
        publics=[public_case(w) for w in worlds]
        allrows=[r for p in publics for r in rows_of(p)]
        pred=self.predict(model,allrows)
        for k,p in enumerate(publics):
            rr=allrows[k*7:k*7+7];pp=pred[k*7:k*7+7]
            choices=[r['item']['options'][z[0]] for r,z in zip(rr,pp)]
            edges=choices[:4];qs=choices[4:];trace=dict(id=p['id'],domain=p['domain'],roster=p['roster'],statements=p['statements'],questions=p['questions'],edges=edges,queries=qs,semantic=[dict(options=r['item']['options'],scores=z[1],margin=z[2],chosen=z[0]) for r,z in zip(rr,pp)])
            traces.append(trace);requests.extend((p['id'],edges,q) for q in qs)
        results=self.solve(requests)
        for k,(w,tr) in enumerate(zip(worlds,traces)):
            out=results[k*3:k*3+3];tr['hrl_distances']=out;tr['gold_edges']=w['gold_edges'];tr['gold_queries']=w['gold_queries'];tr['gold_distances']=w['gold_distances'];tr['fact_correct']=sum(tuple(x)==tuple(y) for x,y in zip(tr['edges'],w['gold_edges']));tr['intent_correct']=sum(tuple(x)==tuple(y) for x,y in zip(tr['queries'],w['gold_queries']));tr['answer_correct']=sum(x==y for x,y in zip(out,w['gold_distances']));tr['grounded_correct']=sum(x==y and tuple(q)==tuple(g) and set(map(tuple,tr['edges']))==set(map(tuple,w['gold_edges'])) for x,y,q,g in zip(out,w['gold_distances'],tr['queries'],w['gold_queries']))
        def stats(rr):
            n=len(rr);return dict(worlds=n,target_correct=sum(t['hrl_distances'][0]==t['gold_distances'][0] for t in rr),target_total=n,reverse_correct=sum(t['hrl_distances'][1]==t['gold_distances'][1] for t in rr),disconnected_correct=sum(t['hrl_distances'][2]==t['gold_distances'][2] for t in rr),always_unreachable_correct=sum(x==16 for t in rr for x in t['gold_distances']),fact_correct=sum(t['fact_correct'] for t in rr),fact_total=4*n,intent_correct=sum(t['intent_correct'] for t in rr),intent_total=3*n,answer_correct=sum(t['answer_correct'] for t in rr),answer_total=3*n,grounded_correct=sum(t['grounded_correct'] for t in rr),exact_worlds=sum(t['fact_correct']==4 and t['intent_correct']==3 for t in rr),abstained=sum(x<0 for t in rr for x in t['hrl_distances']))
        summary=stats(traces);summary['domains']={dom:stats([t for t in traces if t['domain']==dom]) for dom in DOMAINS};print(tag,summary,flush=True)
        return summary,traces

    def train(self,rr,dev,report):
        rng=random.Random(SEED);F=self.F;t=self.t;model=self.model;params=list(model.parameters());curves=[];prior=[];idx=0
        # Cumulative 3 lessons: direction, containment, question intent.
        lessons=[('road_relation',[r for r in rr if ':road:' in r['id'] and ':f' in r['id']]),('containment_relation',[r for r in rr if ':containment:' in r['id'] and ':f' in r['id']]),('question_intent',[r for r in rr if ':q' in r['id']])]
        devrows=[r for w in dev for r in supervised(w)]
        def score(rows):
            pp=self.predict(model,rows);return sum(p[0]==r['target'] for p,r in zip(pp,rows))
        for name,rows in lessons:
            require(rows,'empty lesson '+name);target=[r for r in devrows if ((':road:' in r['id'] and ':f' in r['id']) if name=='road_relation' else (':containment:' in r['id'] and ':f' in r['id']) if name=='containment_relation' else ':q' in r['id'])]
            prev_dev=[r for r in devrows if (name=='containment_relation' and ':road:' in r['id'] and ':f' in r['id']) or (name=='question_intent' and ':f' in r['id'])]
            floor=score(prev_dev) if prev_dev else 0;initial=score(target);best=initial;best_state=self.br3.snapshot(model);lr=self.a.lr;accepted=0
            for epoch in range(self.a.epochs):
                rng.shuffle(rows);losses=[];model.train();opt=t.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False)
                for off in range(0,len(rows),self.a.batch):
                    chunk=rows[off:off+self.a.batch];batch=chunk+rng.sample(prior,min(len(prior),max(1,len(chunk)//3)))
                    opt.zero_grad(set_to_none=True);zz=self.learn.logits(model,self.r1,batch,self.d,t,self.mem,self.br3)
                    loss=t.stack([F.cross_entropy(z[None,:],t.tensor([r['target']],device=self.d)) for z,r in zip(zz,batch)]).mean()
                    # Original Academy historical classification + KL + native
                    # semantic-vector replay. Teacher is immutable A1 parent.
                    key=list(self.hist['train'])[idx%len(self.hist['train'])];hh,mm=self.hist['train'][key];rt=self.r1.tensorize(rng.sample(hh,min(len(hh),3*len(chunk))),self.d,mm)
                    with t.no_grad():tl,tv=self.br3.vectors(self.teacher,rt)
                    ml,mv=self.br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
                    # Replay A1/Academy STUDY prompts with parent distributions.
                    replay=rng.sample(self.old['train'],min(len(self.old['train']),max(2,len(chunk)//2)))
                    with t.no_grad():tz=self.learn.logits(self.teacher,self.r1,replay,self.d,t,self.mem,self.br3)
                    mz=self.learn.logits(model,self.r1,replay,self.d,t,self.mem,self.br3)
                    loss=loss+2*t.stack([F.kl_div(F.log_softmax(x,dim=0),F.softmax(y,dim=0),reduction='sum') for x,y in zip(mz,tz)]).mean()
                    require(bool(t.isfinite(loss)),'nonfinite loss');loss.backward();t.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();idx+=1;losses.append(float(loss.detach()))
                current=score(target);previous=score(prev_dev) if prev_dev else 0;ret=self.retention(model,'dev');ok=ret['pass_'] and previous>=floor-max(1,int(.01*len(prev_dev))) and current>best
                rec=dict(lesson=name,epoch=epoch+1,updates=idx,lr=lr,mean_loss=sum(losses)/len(losses),dev_correct=current,dev_total=len(target),previous_dev_correct=previous,previous_floor=floor,retention=ret,accepted=ok);curves.append(rec);write(self.a.run/'learning_curves.json',curves)
                if ok:best_state=self.br3.snapshot(model);best=current;accepted+=1
                else:model.load_state_dict(best_state);lr=max(self.a.lr/16,lr/2)
                print('LESSON',name,'epoch',epoch+1,'dev',current,'/',len(target),'retention',ret['pass_'],'accepted',ok,flush=True)
            model.load_state_dict(best_state);prior.extend(rows);report.setdefault('lessons',[]).append(dict(lesson=name,initial=initial,final=best,total=len(target),accepted_epochs=accepted))
        report['updates_attempted']=idx

    def recovery(self,worlds,traces):
        records=[]
        for w,tr in zip(worlds,traces):
            # Natural arm: dispute lowest-margin learned edge, with the other
            # learned edges intact. Controlled arm: one injected wrong role on
            # independent fixture; this is NOT spontaneous language recovery.
            for mode in ('natural','injected'):
                ix=min(range(4),key=lambda j:tr['semantic'][j]['margin']) if mode=='natural' else w['disputed']
                edges=list(map(tuple,tr['edges'] if mode=='natural' else w['gold_edges']));q=tuple(tr['queries'][0] if mode=='natural' else w['gold_queries'][0]);pair=edges[ix]
                if mode=='injected':pair=pair[::-1]
                base=edges[:ix]+edges[ix+1:];gs=self.cr1.hypothesis_graphs(tuple(base),pair)
                rec=dict(id=w['id'],mode=mode,disputed=ix,initial=pair,query=q,initial_wrong=pair!=tuple(w['gold_edges'][ix]),selected=None,correct=False,revised=False)
                if gs is not None:
                    menu=self.cr1.menu_for(gs,pair,q,8)
                    if menu:
                        ds=self.solve([(w['id']+':witness',g,p) for p in menu for g in gs]);pred=list(zip(ds[::2],ds[1::2]));decision=self.cr1.adjudicate(pred,lambda j:distance(w['gold_edges'],*menu[j]),2,0)
                        rec['evidence_queries']=menu;rec['decision']=decision;rec['selected']=decision['selected'];rec['revised']=decision['revised']
                        if decision['selected'] is not None:
                            chosen=gs[decision['selected']];out=self.solve([(w['id']+':recovered',chosen,q)])[0];rec['answer']=out;rec['correct']=set(chosen)==set(map(tuple,w['gold_edges'])) and q==tuple(w['gold_queries'][0]) and out==w['gold_distances'][0]
                records.append(rec)
        report={}
        for mode in ('natural','injected'):
            rr=[r for r in records if r['mode']==mode];wrong=[r for r in rr if r['initial_wrong']];report[mode]=dict(total=len(rr),initial_wrong=len(wrong),recovered=sum(r['correct'] and r['revised'] for r in wrong),correct=sum(r['correct'] for r in rr),unsupported_selection=sum(r['selected'] is not None and not r['correct'] for r in rr),abstained=sum(r['selected'] is None for r in rr))
        return report,records


def run(a,report):
    data=make_data(a.train_worlds,a.dev_worlds,a.exam_worlds);report['dataset']=validate_data(data);write(a.run/'dataset.json',data);report['dataset_sha256']=sha(a.run/'dataset.json')
    rt=Runtime(a,report)
    report['learn_parent_dev']=rt.binding(rt.learn_parent,data['dev']);report['a1_parent_dev']=rt.binding(rt.teacher,data['dev']);print('DEV BASELINES',report['learn_parent_dev'],report['a1_parent_dev'],flush=True)
    # Parent choice fixed before experiment; A1 preserves latest studied curriculum.
    report['parent_choice']='A1 by validated curriculum lineage; Learn comparator on dev only'
    # Exam is not evaluated until selection is frozen, even baseline exam.
    rr=rt.train_verified(data['train'],report);rt.train(rr,data['dev'],report)
    report['retention']=rt.retention(rt.model,'exam');report['core_unchanged']=all(rt.tensor_hash(v)==rt.core_hash[k] for k,v in rt.models.items());report['weights_changed']=any(not rt.t.equal(v,rt.teacher.state_dict()[k]) for k,v in rt.model.state_dict().items())
    baseline,bt=rt.evaluate(rt.teacher,data['exam'],'BEFORE');after,at=rt.evaluate(rt.model,data['exam'],'AFTER');report['baseline']=baseline;report['after']=after;write(a.run/'exam.json',dict(before=bt,after=at))
    cf=[]
    for w in data['exam']:
        v=copy.deepcopy(w);v['id']+=':counterfactual';v['statements']=v['counterfactual_statements'];v['gold_edges']=v['counterfactual_edges'];v['gold_distances']=v['counterfactual_distances'];cf.append(v)
    cfs,ct=rt.evaluate(rt.model,cf,'COUNTERFACTUAL');report['counterfactual']=cfs;report['counterfactual']['paired_role_correct']=sum(tuple(x['edges'][w['disputed']])==tuple(w['gold_edges'][w['disputed']]) and tuple(y['edges'][w['disputed']])==tuple(w['counterfactual_edges'][w['disputed']]) for w,x,y in zip(data['exam'],at,ct));report['counterfactual']['paired_target_correct']=sum(x['hrl_distances'][0]==x['gold_distances'][0] and y['hrl_distances'][0]==y['gold_distances'][0] for x,y in zip(at,ct));write(a.run/'counterfactual.json',ct)
    # Deterministic fixed subset, not cherry-picked on success.
    n=min(a.recovery_worlds,len(at));inds=list(range(len(at)));random.Random(SEED+991).shuffle(inds);inds=inds[:n];report['recovery'],recs=rt.recovery([data['exam'][i] for i in inds],[at[i] for i in inds]);write(a.run/'recovery.json',recs);print('RECOVERY',report['recovery'],flush=True)
    # Oracle structured control, explicitly separate from learned-language arm.
    requests=[(w['id'],w['gold_edges'],q) for w in data['exam'] for q in w['gold_queries']];pred=rt.solve(requests);gold=[x for w in data['exam'] for x in w['gold_distances']];report['structured_control']=dict(correct=sum(x==y for x,y in zip(pred,gold)),total=len(gold))
    # Historical HRL replay sample from the original validated experiment.
    import nexus015c as prior
    for i in (1,2):rt.protect(a.checkpoints/'NEXUS-012R6'/f'exam_{i}.jsonl')
    report['historical_graph_replay']=prior.history_probe(SimpleNamespace(checkpoints=a.checkpoints,history_cases=8,eval_batch=a.eval_batch),rt.m,rt.models,rt.d)
    acc=lambda x:x['answer_correct']/x['answer_total'];delta=acc(after)-acc(baseline);report['answer_delta']=delta
    inj=report['recovery']['injected'];gates=dict(retention=report['retention']['pass_'],core_unchanged=report['core_unchanged'],structured=report['structured_control']['correct']==report['structured_control']['total'],historical_graph=report['historical_graph_replay']['matches']==report['historical_graph_replay']['total'],fact_binding=after['fact_correct']/after['fact_total']>=.85,intent=after['intent_correct']/after['intent_total']>=.85,end_to_end=acc(after)>=.80,target=after['target_correct']/after['target_total']>=.80,grounded=after['grounded_correct']/after['answer_total']>=.70,delta=delta>=.20,counterfactual=report['counterfactual']['paired_target_correct']/len(at)>=.80 and report['counterfactual']['paired_role_correct']/len(at)>=.80,injected_recovery=inj['recovered']/max(1,inj['initial_wrong'])>=.80)
    report['gates']=gates
    report['status']='RETENTION_FAILURE' if not gates['retention'] or not gates['core_unchanged'] or not gates['historical_graph'] else 'BOUNDED_TRANSFER_PASS' if all(gates.values()) else 'PARTIAL_TRANSFER' if report['weights_changed'] and (delta>0 or after['fact_correct']>baseline['fact_correct'] or after['intent_correct']>baseline['intent_correct']) else 'NO_TRANSFER'
    require(sha(a.run/'dataset.json')==report['dataset_sha256'],'sealed dataset changed')
    rt.save(a.run/'candidate_experimental.pt',dict(model=rt.br3.snapshot(rt.model),parent_sha256=sha(a.checkpoints/'NEXUS-014-ACADEMY-A1'/'selected_available_a1.pt'),status=report['status'],promoted=False))
    report['candidate_sha256']=sha(a.run/'candidate_experimental.pt');print('GATES',gates,flush=True)
    if a.console:
        print('TRIL bounded relational console. Six names separated by spaces, four English facts, one English question. No general NL claim. Enter quit at roster to exit.',flush=True)
        turns=[]
        while True:
            try:
                raw=input('Roster > ').strip()
                if raw.lower() in ('quit','exit'):break
                roster=raw.split();require(len(roster)==6,'six names required');facts=[input(f'Fact {i+1} > ') for i in range(4)];q=input('Question > ')
                rows=[item(s,roster,str(i)) for i,s in enumerate(facts+[q])];pp=rt.predict(rt.model,rows);pairs=[r['item']['options'][p[0]] for r,p in zip(rows,pp)];ans=rt.solve([('interactive',pairs[:4],pairs[4])])[0]
                named=lambda p:[roster[SYMBOLS.index(x)] for x in p]
                rec=dict(roster=roster,facts=facts,question=q,interpreted_edges=[named(p) for p in pairs[:4]],interpreted_query=named(pairs[4]),distance=ans,scores=[p[1] for p in pp]);turns.append(rec);write(a.run/'human_session.json',turns)
                print('TRIL > Conditional on my interpretation:',rec['interpreted_edges'],'query',rec['interpreted_query'],'distance',('unknown' if ans<0 else 'no directed path' if ans==16 else ans),flush=True)
            except (EOFError,KeyboardInterrupt):break
            except Exception as exc:print('TRIL > UNRESOLVED:',exc,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-017-ACADEMY-SEMANTIC'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path)
    for name,file in [('rules','academy_english_a1_rules.json'),('config','academy_english_a1_composition.json'),('cues','academy_english_a1_learning_cues.json'),('extension','academy_english_a1_extension.json')]:p.add_argument('--'+name,type=Path,default=Path(file))
    p.add_argument('--device',choices=('cpu','cuda','auto'),default='auto');p.add_argument('--threads',type=int,default=2);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--epochs',type=int,default=3);p.add_argument('--lr',type=float,default=.0005);p.add_argument('--train-worlds',type=int,default=48);p.add_argument('--dev-worlds',type=int,default=16);p.add_argument('--exam-worlds',type=int,default=48);p.add_argument('--recovery-worlds',type=int,default=24);p.add_argument('--console',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args();self_test()
    if a.self_test:return
    require(4<=a.batch<=32 and 1<=a.eval_batch<=64 and 1<=a.epochs<=10 and 0<a.lr<=.002 and min(a.train_worlds,a.dev_worlds,a.exam_worlds,a.recovery_worlds)>=1,'invalid budgets')
    a.run.mkdir(parents=True,exist_ok=False);start=time.monotonic();report=dict(stage='NEXUS-017-ACADEMY-SEMANTIC',status='ERROR',new_parameters=0,automatic_promotion=False,limitations=['Bounded relational semantics, not full eight-lesson curriculum or general language.','Public six-name roster and sentence boundaries; exact lexical name normalization and two orientation candidates.','Synthetic study/validation/exam with separate template families; not external blind human test.','Native Academy encoder is plastic; original HRL/Frontier is frozen. No separate 016 parser/head.','Recovery uses simulated certified evidence and original 014CR1 two-world adjudication; injected recovery is isolated, not spontaneous.','No trained shuffled-label ablation; no full 016 arithmetic/event exam.','Retention covers historical semantic suites, Academy semantic rows and sampled historical graph replay, not all previous integrated system gates.'])
    try:run(a,report)
    except Exception as exc:report.update(status='ERROR',error=str(exc),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={k:sha(k) if Path(k).is_file() else None for k in report['protected_before']};report['protected_unchanged']=report['protected_after']==report['protected_before'];
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.monotonic()-start;write(a.run/'summary.json',report);out=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in a.run.rglob('*'):
                if f.is_file():z.write(f,f.relative_to(a.run))
            z.write(Path(__file__),'source/nexus017.py')
        print(report['status'],'REPORT',out,flush=True)
    if report['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)

if __name__=='__main__':main()
