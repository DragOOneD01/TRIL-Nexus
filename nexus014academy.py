"""Academy A1: source-backed learning with frozen 011/012R6 and R2.
The English adapter is explicit: semantic ranking + HLR reachability over
training-only lexical / grammatical evidence. Not an open-language HLR parser.
No answer key enters graph construction or final decision. Local materials only.
"""
import argparse, collections as C, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus014br2a as audit
import nexus014br3 as br3
import nexus014dr1 as dr

SEED=141801
LESSONS=('vocabulary','expressions','verb_forms','grammar')
SPLITS=('train','dev','exam','transfer')
ROLES=('third_person','past_simple','past_participle','ing_form')
STOP=set('a an the i you he she it we they me him her us them my your his our their is am are be was were been being to of in on at for from with and or but as by this that these those not do does did have has had can could will would should blank'.split())

def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def norm(x):return audit.norm(x)
def key(x):return int(hashlib.sha256(str(x).encode()).hexdigest()[:14],16)
def words(x):return re.findall(r"[a-z]+(?:'[a-z]+)?",norm(x))
def content(x):return {w for w in words(x) if w not in STOP and len(w)>1}
def ngrams(x):
    w=words(x);return {' '.join(w[i:i+n]) for n in (2,3,4) for i in range(len(w)-n+1)}
def assign(groups,transfer=True,seed=SEED):
    g=sorted(set(groups));random.Random(seed).shuffle(g)
    if len(g)<4:return {v:'train' for v in g}
    k=max(1,len(g)//7);return {v:('transfer' if transfer and i<k else 'exam' if i<(2*k if transfer else k) else 'dev' if i<(3*k if transfer else 2*k) else 'train') for i,v in enumerate(g)}
def qmake(r,lesson,skill,query,options,target,group,split,suffix,**meta):
    opts=list(dict.fromkeys(map(norm,options)));target=norm(target)
    require(len(opts)>=2 and target in opts,'bad options');qid=r['id']+':'+suffix
    random.Random(SEED+key(qid)).shuffle(opts)
    return dict(id=qid,source_id=r['id'],lesson=lesson,skill=skill,query=query,options=opts,label=opts.index(target),group=group,split=split,**meta)
def public(q):return {k:q[k] for k in ('id','source_id','lesson','skill','query','options','group') if k in q}

def curriculum(records,valid,protected=()):
    """Use actual source fields. Studied definitions may precede held-out usage;
    exact held-out sentences are never used as training evidence. Transfer words
    are not deliberately studied. Profiles remain scope inventory, not lessons."""
    data={l:{s:[] for s in SPLITS} for l in LESSONS};skip=C.Counter();inventory=C.Counter();lex=[];gram=[];verbs=[];seen=set();protected=set(protected)
    for rs in records.values():
        for r in rs:
            if r['level']!='A1':continue
            k=r['kind'];d=r['data'];inventory[k]+=1
            if k in ('vocabulary','confused','collocations','phrasal','idioms'):
                head=norm(d.get({'collocations':'collocation','phrasal':'phrasal_verb','idioms':'idiom'}.get(k,'word'),''));meaning=d.get('meaning','').strip();example=d.get('example','').strip()
                if not head or not meaning or not all(valid(t) for t in (head,meaning)) or norm(meaning) in protected:skip[k+':invalid_definition']+=1;continue
                family='expressions' if k in ('collocations','phrasal','idioms') or len(words(head))>1 else 'vocabulary'
                pos=audit.pos_family(d.get('part_of_speech',k if family=='expressions' else ''))
                matches=list(re.finditer(r"(?<![\w'])"+re.escape(head)+r"(?![\w'])",norm(example))) if example else []
                mask=None
                if len(matches)==1:
                    m=matches[0];mask=(norm(example)[:m.start()]+' [blank] '+norm(example)[m.end():]).strip()
                    if not valid(mask) or norm(example) in protected or norm(mask) in protected:mask=None
                if mask is None:skip[k+':no_usable_exact_cloze']+=1
                signature=(family,head,norm(meaning),norm(example))
                if signature in seen:skip[k+':duplicate']+=1;continue
                seen.add(signature);lex.append(dict(r=r,head=head,meaning=meaning,example=example,mask=mask,family=family,pos=pos))
            elif k=='grammar':
                right=d.get('right','').strip();wrong=d.get('wrong','').strip();why=d.get('why','').strip();group=norm(d.get('topic',''))+'|'+norm(d.get('lesson',''))
                signature=('grammar',*sorted((norm(right),norm(wrong))))
                if not right or not wrong or norm(right)==norm(wrong) or not all(valid(t) for t in (right,wrong)) or any(norm(t) in protected for t in (right,wrong,why)) or signature in seen:skip['grammar:invalid_or_duplicate']+=1;continue
                seen.add(signature);gram.append(dict(r=r,right=right,wrong=wrong,why=why,group=group))
            elif k=='verbs':verbs.append(r)
            else:skip[k+':profile_only']+=1
    # Group by actual lexical identity. Never put a transfer headword in study options.
    for li,l in enumerate(('vocabulary','expressions')):
        rr=[v for v in lex if v['family']==l];split=assign([v['head'] for v in rr if v['mask']],True,SEED+li)
        for v in rr:split.setdefault(v['head'],'train')
        for v in rr:
            r=v['r'];h=v['head'];sp=split[h];pool=sorted({x['head'] for x in rr if x['head']!=h and split[x['head']]==sp and x['pos']==v['pos']})
            if len(pool)<3:pool=sorted({x['head'] for x in rr if x['head']!=h and split[x['head']]==sp})
            if not pool:skip[l+':no_distractors']+=1;continue
            opts=[h,*random.Random(SEED+key(r['id'])).sample(pool,min(3,len(pool)))]
            if v['mask']:
                data[l][sp].append(qmake(r,l,'cloze',v['mask'],opts,h,h,sp,'cloze',source_sentence=v['example']))
            if sp!='transfer':
                # Explicit study definitions, including words whose USE is examined.
                data[l]['train'].append(qmake(r,l,'definition',v['meaning'],opts,h,h,'train','definition'))
    gs=assign([v['group'] for v in gram],False,SEED+2)
    for v in gram:
        r=v['r'];sp=gs[v['group']];opts=[v['right'],v['wrong']]
        data['grammar'][sp].append(qmake(r,'grammar','grammar','Choose the correct sentence.',opts,v['right'],v['group'],sp,'grammar'))
        if sp=='train' and v['why'] and valid(v['why']):data['grammar']['train'].append(qmake(r,'grammar','grammar_explanation',v['why'],opts,v['right'],v['group'],sp,'explanation'))
    vs=assign([norm(r['data']['verb']) for r in verbs],False,SEED+3)
    for r in verbs:
        d=r['data'];h=norm(d['verb']);sp=vs[h]
        forms={k:norm(d.get(k,'')) for k in ROLES};pool=sorted({h,*forms.values()}-{''})
        for role,target in forms.items():
            if not target or '/' in target or not valid(target):skip['verbs:ambiguous_form']+=1;continue
            opts=[v for v in pool if '/' not in v and valid(v)]
            if len(opts)<2:skip['verbs:no_distractors']+=1;continue
            query=f'{h} {role.replace("_"," ")}'
            if valid(query):data['verb_forms'][sp].append(qmake(r,'verb_forms','verb_form',query,opts,target,h,sp,role,role=role))
    # Holdout text exclusions across all lessons. Words / inflections and study
    # definitions intentionally may recur, but held-out usage sentences cannot.
    def texts(q):
        if q['skill']=='cloze':return [norm(q['query']),norm(q['source_sentence'])]
        if q['skill'].startswith('grammar'):return list(map(norm,q['options']))
        return []
    ownership=C.defaultdict(set)
    for l in LESSONS:
        for s in SPLITS[1:]:
            for q in data[l][s]:
                for t in texts(q):ownership[t].add(s)
    for l in LESSONS:
        for s in SPLITS[1:]:
            rr=data[l][s];data[l][s]=[q for q in rr if all(len(ownership[t])==1 for t in texts(q))];skip['eval_text_overlap']+=len(rr)-len(data[l][s])
    held={t for l in LESSONS for s in SPLITS[1:] for q in data[l][s] for t in texts(q)}
    for l in LESSONS:
        rr=data[l]['train'];data[l]['train']=[q for q in rr if not held.intersection({norm(q['query']),*map(norm,q['options']),*texts(q)})];skip['train_heldout_overlap']+=len(rr)-len(data[l]['train'])
        for s in SPLITS:
            groups=C.defaultdict(list)
            for q in data[l][s]:groups[(q['skill'],norm(q['query']),tuple(sorted(q['options'])))].append(q)
            out=[]
            for vals in groups.values():
                if len({q['options'][q['label']] for q in vals})>1:skip['contradictory_key']+=len(vals);continue
                out.append(vals[0]);skip['duplicate_question']+=len(vals)-1
            data[l][s]=out
    require(all(data[l]['train'] and data[l]['dev'] and data[l]['exam'] for l in ('vocabulary','grammar')),'source curriculum lacks eligible core train/dev/exam')
    return data,dict(skip),dict(inventory)

class Evidence:
    """Training sources only, with source-row exclusion for every question.
    No test answer or held-out source sentence is accepted by build()."""
    def __init__(self,train):
        self.lex=C.defaultdict(list);self.grammar=[];self.forms=C.defaultdict(list)
        for q in train:
            require(q['split']=='train','nontraining evidence');target=q['options'][q['label']];rid=q['source_id'];skill=q['skill']
            if skill in ('definition','cloze'):
                self.lex[target].append((rid,q['query'],content(q['query'])-content(target),skill))
            elif skill=='grammar':
                wrong=q['options'][1-q['label']];p=ngrams(target);n=ngrams(wrong)
                self.grammar.append((rid,target,wrong,p-n,n-p))
            elif skill=='verb_form':self.forms[target].append((rid,q['group'],q['role']))
    def build(self,p):
        require('label' not in p and 'source_sentence' not in p,'private exam data in decision')
        rid=p['source_id'];opts=p['options'];skill=p['skill'];n=len(opts);require(2<=n<=5,'option bound')
        refs=[];links=C.defaultdict(set);polarity=C.defaultdict(set);provenance=C.defaultdict(set)
        if skill in ('definition','cloze'):
            context=content(p['query'])
            for i,o in enumerate(opts):
                entries=[x for x in self.lex.get(o,()) if norm(x[1])!=norm(p['query']) and (x[0]!=rid or (skill=='cloze' and x[3]=='definition'))]
                entries.sort(key=lambda x:(-len(context & x[2]),x[0],x[1]))
                refs.append(entries[0][1] if entries else o)
                for sid,_,ts,_ in entries:
                    for t in ts & context:links[i].add(t);polarity[t].add(0);provenance[t].add(sid)
        elif skill.startswith('grammar'):
            ts=[ngrams(o) for o in opts];joint=set().union(*ts);distinct=[t-set.intersection(*ts) for t in ts]
            eligible=[x for x in self.grammar if x[0]!=rid]
            eligible.sort(key=lambda x:(-len(joint & (x[3]|x[4])),-len(content(' '.join(opts)) & content(x[1]+' '+x[2])),x[0]))
            refs=list(eligible[0][1:3]) if eligible else []
            for sid,_,_,pos,neg in eligible:
                for i,tokens in enumerate(distinct):
                    for t in tokens & (pos|neg):
                        links[i].add(t);provenance[t].add(sid)
                        if t in pos:polarity[t].add(0)
                        if t in neg:polarity[t].add(1)
        else:
            # Inflection memory only from other studied source rows; no same-
            # paradigm answer is retrieved from the question's own source.
            base=p['group'];role=p['query'][len(base):].strip().replace(' ','_');refs=opts[:]
            for i,o in enumerate(opts):
                for sid,w,r in self.forms.get(o,()):
                    if sid!=rid and w==base and r==role:
                        t=w+'|'+r;links[i].add(t);polarity[t].add(0);provenance[t].add(sid)
        # Shared evidence features, with explicit semantic identity mapping.
        # Candidate order / labels never determine which links are created.
        features=sorted(polarity,key=lambda t:(len(polarity[t])>1,-len(provenance[t]),-len(t.split()),t))[:16-n-3]
        if not features:return dict(refs=refs,graph=None,provenance=[])
        syms=list('ABCDEFGHIJKLMNOP');random.Random(SEED+key(p['id'])).shuffle(syms)
        candidates=syms[:n];root,pos,neg=syms[n:n+3];fm=dict(zip(features,syms[n+3:]));edges={(root,x) for x in [*candidates,pos,neg]}
        edges|={(candidates[i],fm[t]) for i,ls in links.items() for t in ls if t in fm}
        edges|={(fm[t],(pos,neg)[pol]) for t in features for pol in polarity[t]}
        return dict(refs=refs,graph=dict(edges=tuple(sorted(edges)),candidates=candidates,goals=[pos,neg],features=features,meaning={**dict(zip(candidates,opts)),**{v:k for k,v in fm.items()},root:'candidate_set',pos:'support',neg:'contradiction'}),provenance=sorted(set().union(*(provenance[t] for t in features))))

def neural_evidence(m,models,rows,evidence,d,bs,solve=None):
    """Invoke the actual frozen HLR/Frontier/Controller. Cache results only
    for immutable questions + immutable study memory, never from old reports."""
    solve=solve or dr.cr1.neural_solve;out={};calls=0
    for i in range(0,len(rows),16):
        jobs=[];meta=[]
        for q in rows[i:i+16]:
            p=public(q);v=evidence.build(p);g=v['graph'];out[q['id']]=dict(refs=v['refs'],bias=[0.]*len(p['options']),route='semantic_only_no_relational_evidence',graph=g,provenance=v['provenance'])
            if not g:continue
            start=len(jobs);size=len({x for e in g['edges'] for x in e})
            for x in g['candidates']:
                for y in g['goals']:jobs.append(m.r.r7.Input(p['id'],g['edges'],x,y,'epistemic',size,'base'))
            meta.append((q['id'],start,len(p['options'])))
        if not jobs:continue
        pp=solve(m,models,jobs,d,bs);calls+=len(jobs);require(len(pp)==len(jobs),'HLR prediction count')
        for qid,start,n in meta:
            pairs=[list(pp[start+2*j:start+2*j+2]) for j in range(n)]
            # A path is positive evidence only, not a proof of linguistic truth.
            # Unknown (-1) and lack of path are not negative evidence.
            bias=[1.5*(int(a==2 and b==16)-int(b==2 and a==16)) for a,b in pairs]
            out[qid].update(neural_distances=pairs,bias=bias,route='HLR+Frontier+Controller+semantic' if len(set(bias))>1 else 'semantic_no_discriminating_HLR_evidence')
    return out,calls

def batches(rows,n,rng=None):
    by=C.defaultdict(list)
    for q in rows:by[(q['skill'],len(q['options']))].append(q)
    out=[]
    for rr in by.values():
        rr=list(rr)
        if rng:rng.shuffle(rr)
        out.extend(rr[i:i+n] for i in range(0,len(rr),n))
    if rng:rng.shuffle(out)
    return out

def score(model,r1,rows,ev,d,torch,memory):
    """Existing encoder, trainable lexical layers. Grammar contrasts actual
    positive/negative study examples, NOT similarity to a generic instruction."""
    F=torch.nn.functional;kind=rows[0]['skill'];n=len(rows[0]['options']);texts=[]
    for q in rows:
        refs=ev[q['id']]['refs'];opts=q['options']
        if kind.startswith('grammar'):
            # Missing reference is explicitly unsupported; two identical
            # anchors give equal evidence (no made-up grammatical rule).
            anchors=refs if len(refs)==2 else ['sentence','sentence']
            texts+=anchors+opts
        else:
            # Candidate-specific independent gloss/context plus actual word.
            texts+=[q['query']]+opts+(refs if len(refs)==n else opts)
    _,v=br3.vectors(model,br3.pack(r1,texts,d,memory));v=F.normalize(v,dim=-1)
    if kind.startswith('grammar'):
        v=v.reshape(len(rows),2+n,-1);sem=(v[:,2:]*(v[:,0:1]-v[:,1:2])).sum(-1)*5
    else:
        v=v.reshape(len(rows),1+2*n,-1);sem=((v[:,0:1]*v[:,1:n+1]).sum(-1)+(v[:,0:1]*v[:,n+1:]).sum(-1))*5
    bias=torch.tensor([ev[q['id']]['bias'] for q in rows],device=d,dtype=sem.dtype)
    return sem,sem+bias

def evaluate(model,r1,rows,ev,d,torch,memory):
    model.eval();details=[]
    with torch.no_grad():
        for chunk in batches(rows,16):
            a,b=score(model,r1,chunk,ev,d,torch,memory)
            for q,x,y,sv in zip(chunk,a.argmax(-1).cpu().tolist(),b.argmax(-1).cpu().tolist(),b.cpu().tolist()):
                # Ties are honest abstentions, not an arbitrary answer index.
                top=sorted(sv,reverse=True);pred=None if abs(top[0]-top[1])<1e-7 else y
                details.append(dict(id=q['id'],skill=q['skill'],expected=q['label'],semantic=x,predicted=pred,correct=pred==q['label'],route=ev[q['id']]['route'],hlr_changed=pred is not None and x!=pred))
    return dict(total=len(details),correct=sum(x['correct'] for x in details),semantic_correct=sum(x['semantic']==x['expected'] for x in details),hlr_active=sum(x['route']=='HLR+Frontier+Controller+semantic' for x in details),hlr_changed=sum(x['hlr_changed'] for x in details),hlr_gained=sum(x['hlr_changed'] and x['correct'] for x in details),hlr_lost=sum(x['hlr_changed'] and x['semantic']==x['expected'] and not x['correct'] for x in details),abstentions=sum(x['predicted'] is None for x in details),details=details)
def accuracy(s):return s['correct']/s['total'] if s['total'] else 0.
def compact(s):return {k:v for k,v in s.items() if k!='details'}
def checkpoint(path,model,lesson,mastered,parent,updates):
    import torch,os
    tmp=path.with_suffix('.tmp');torch.save(dict(state=br3.snapshot(model),stage='NEXUS-014-ACADEMY',lesson=lesson,mastered=mastered,parent_sha256=parent,updates=updates),tmp);os.replace(tmp,path);return audit.digest(path)

def run(a,report):
    import torch
    import nexus014a as academy
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    F=torch.nn.functional;d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1
    hashes={str(a.baseline/n):audit.digest(a.baseline/n) for n in audit.EXPECTED};require(all(hashes[str(a.baseline/n)]==h for n,h in audit.EXPECTED.items()),'BR1 snapshot mismatch')
    prev=read(a.previous/'summary.json');require(prev['stage']=='NEXUS-014DR1' and prev['protected_unchanged'] and prev['core_updates']==0,'DR1 provenance mismatch')
    require(prev['gates']['system_exam'] and prev['gates']['document_exam'],'DR1 integrated baseline not validated')
    protected={**prev['protected_after'],**hashes};require(all(Path(p).is_file() and audit.digest(Path(p))==h for p,h in protected.items()),'protected 011/012/BR1 file changed')
    report['dr1_parent_status']=prev['status'];report['protected_before']=protected
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    # Restore exactly the parser configuration returned by DR1 rollback.
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';st=load(cp);require(st['vocab']==lang.VOC and tuple(st['labels'])==lang.LABELS,'011 parser schema')
    parser0=lang.make_parser('factorized').to(d);parser0.load_state_dict(st['model']);parser0.eval().requires_grad_(False)
    old_train,old_dev,old_exam=dr.c.old_rows(lang)
    if prev['status']=='PASS':
        parser=dr.load_candidate(a.previous/'selected.pt',d)
    else:parser,_,_=dr.expand(lang,parser0,d)
    parser.eval().requires_grad_(False)
    parser_digest=dr.c.snapshot(parser)
    # Load original validated semantic teacher and replay curricula.
    r1src=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);r2src=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report)
    f=r1src.obj('curriculum.json');natural=r2src.obj('curriculum.json');mem=r2src.obj('anchor_labels.json')['words']
    teacher=academy.cart.encode_model(r2src.checkpoint('direct_candidate.pt')['state'],d);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher)
    parent=hashlib.sha256(b''.join(t.detach().cpu().contiguous().numpy().tobytes() for t in teacher.state_dict().values())).hexdigest()
    history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
    history['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    hist_protected={norm(r['gloss']) for sp in ('dev','exam') for rows,_ in history[sp].values() for r in rows}
    data,skips,inventory=curriculum(read(a.baseline/'teaching_records.json'),lambda t:0<len(r1.tokenize(t))<=r1.TOKENS,hist_protected)
    report['inventory_A1']=inventory;report['exclusions']=skips;report['curriculum']={l:{s:len(q) for s,q in ss.items()} for l,ss in data.items()}
    print('SOURCE CURRICULUM',report['curriculum'],flush=True)
    write(a.run/'curriculum_local.json',data)
    held={norm(t) for l in LESSONS for sp in SPLITS[1:] for q in data[l][sp] for t in ([q['query'],q['source_sentence']] if q['skill']=='cloze' else q['options'] if q['skill'].startswith('grammar') else [])}
    blocked=hist_protected|held;replay={k:([r for r in rows if norm(r['gloss']) not in blocked],mm) for k,(rows,mm) in history['train'].items()};require(all(rr for rr,_ in replay.values()),'history replay empty')
    devbase=br3.history_eval(teacher,r1,history['dev'],d);exbase=br3.history_eval(teacher,r1,history['exam'],d)
    # Current study memory is frozen per lesson, contains no validation/exam rows.
    # Previously introduced independent material remains available thereafter.
    study=[];completed=[];attempted=[];updates=0;report['lessons']=[];report['hlr_calls']=C.Counter();rng=random.Random(SEED);state_path=None;best_prior={}
    # Full existing encoder is trainable; no extra parameters. Historical
    # classification and distillation limit catastrophic forgetting.
    for p in model.parameters():p.requires_grad_(True)
    params=list(model.parameters());report['trainable_parameters']=sum(p.numel() for p in params);report['new_parameters']=0
    for lesson in LESSONS:
        ss=data[lesson];rec=dict(lesson=lesson,status='NOT_ASSESSED',rounds=[]);report['lessons'].append(rec)
        if not all(ss[s] for s in ('train','dev','exam')):rec['reason']='insufficient independent source questions';continue
        study+=ss['train'];memory=Evidence(study);active=[*attempted,lesson];attempted.append(lesson)
        all_dev=[q for l in active for q in data[l]['dev']];ev,n=neural_evidence(m,models,ss['train']+all_dev,memory,d,a.eval_batch);report['hlr_calls']['study_and_dev']+=n
        start=br3.snapshot(model);opt=torch.optim.AdamW(params,lr=a.lr,weight_decay=.001,foreach=False)
        initial={l:evaluate(model,r1,data[l]['dev'],ev,d,torch,mem) for l in active};rec['initial']={l:compact(x) for l,x in initial.items()}
        # Keep previous lesson competence; current source evidence may change
        # as new lessons enter the memory, hence validate all seen lessons.
        floors={l:max(best_prior.get(l,0.)-.01,a.mastery if l in completed else 0.) for l in active if l!=lesson}
        best=start;best_acc=accuracy(initial[lesson]);selected_round=0;streak=0;last=0;mastered=False;best_safe=False
        for epoch in range(a.rounds+1):
            vals={l:evaluate(model,r1,data[l]['dev'],ev,d,torch,mem) for l in active}
            ret=br3.history_compare(history['dev'],devbase,br3.history_eval(model,r1,history['dev'],d));safe=br3.safe_history(ret) and all(accuracy(vals[l])+1e-9>=floor for l,floor in floors.items())
            acc=accuracy(vals[lesson]);qualified=safe and acc>=a.mastery;streak=streak+1 if qualified else 0
            if safe and (not best_safe or acc>best_acc+1e-9):best=br3.snapshot(model);best_acc=acc;selected_round=epoch;last=epoch;best_safe=True
            rec['rounds'].append(dict(round=epoch,updates=updates,system={l:compact(x) for l,x in vals.items()},retention=ret,safe=safe,mastery_streak=streak));print('ACADEMY',lesson,'ROUND',epoch,'SYSTEM',vals[lesson]['correct'],'/',vals[lesson]['total'],'HLR ACTIVE',vals[lesson]['hlr_active'],'RETENTION',safe,'STREAK',streak,flush=True)
            if streak>=2:best=br3.snapshot(model);selected_round=epoch;best_acc=acc;mastered=True;break
            if epoch==a.rounds or (epoch>=a.patience and epoch-last>=a.patience):break
            if not safe:
                model.load_state_dict(best);opt=torch.optim.AdamW(params,lr=a.lr*.5,weight_decay=.001,foreach=False)
            train_eval=evaluate(model,r1,ss['train'],ev,d,torch,mem);wrong={x['id'] for x in train_eval['details'] if not x['correct']};groups=batches(ss['train'],a.batch,rng);groups.sort(key=lambda rr:-sum(q['id'] in wrong for q in rr)/len(rr))
            for chunk in groups:
                model.train();opt.zero_grad(set_to_none=True);sem,integrated=score(model,r1,chunk,ev,d,torch,mem);y=torch.tensor([q['label'] for q in chunk],device=d)
                # System errors drive curriculum ordering, HLR results enter the
                # decision loss. Explicit source keys are educational supervision.
                loss=F.cross_entropy(integrated,y)+.35*F.cross_entropy(sem,y)
                k=list(replay)[updates%len(replay)];rr,mm=replay[k];rt=r1.tensorize(rng.sample(rr,min(2*len(chunk),len(rr))),d,mm)
                with torch.no_grad():tl,tv=br3.vectors(teacher,rt)
                ml,mv=br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+2*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')*4+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
                # Replay earlier Academy skills, not their evaluation labels.
                prior=[q for l in active[:-1] for q in data[l]['train']]
                if prior:
                    sample=rng.sample(prior,min(len(chunk)//2,len(prior)));missing=[q for q in sample if q['id'] not in ev]
                    if missing:
                        e2,n=neural_evidence(m,models,missing,memory,d,a.eval_batch);ev.update(e2);report['hlr_calls']['replay']+=n
                    for sub in batches(sample,a.batch):
                        _,z=score(model,r1,sub,ev,d,torch,mem);loss=loss+.25*len(sub)/len(sample)*F.cross_entropy(z,torch.tensor([q['label'] for q in sub],device=d))
                require(bool(torch.isfinite(loss)),'nonfinite training loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
        model.load_state_dict(best if best_safe else start);rec['selected_round']=selected_round;rec['selected_accuracy']=best_acc;rec['status']='MASTERED' if mastered else 'SAFE_PROGRESS_BELOW_MASTERY' if selected_round else 'NOT_MASTERED_NO_SAFE_GAIN'
        if mastered:completed.append(lesson)
        # Always save independently selected safe progress; failure in another
        # lesson never deletes previous checkpoint. No final global rollback.
        if best_safe:
            state_path=a.run/(lesson+'_selected.pt');rec['checkpoint_sha256']=checkpoint(state_path,model,lesson,mastered,parent,updates);best_prior.update({l:accuracy(evaluate(model,r1,data[l]['dev'],ev,d,torch,mem)) for l in active})
        write(a.run/'progress.json',report['lessons']);print('LESSON END',lesson,rec['status'],flush=True)
    # Independent exam: run after all selection. Fresh HLR inference, no
    # report reuse, evidence still contains only study material.
    evidence=Evidence(study);exam_rows=[q for l in LESSONS for sp in ('exam','transfer') for q in data[l][sp]];ev,n=neural_evidence(m,models,exam_rows,evidence,d,a.eval_batch);report['hlr_calls']['exam']=n
    report['exam']={l:{sp:dict(initial=evaluate(teacher,r1,data[l][sp],ev,d,torch,mem),final=evaluate(model,r1,data[l][sp],ev,d,torch,mem)) for sp in ('exam','transfer') if data[l][sp]} for l in LESSONS}
    # Exam audit contains real predictions and graph provenance, no full source corpus.
    report['exam_evidence']={qid:{k:v for k,v in e.items() if k!='refs'} for qid,e in ev.items() if e['graph'] is not None}
    ret=br3.history_compare(history['exam'],exbase,br3.history_eval(model,r1,history['exam'],d));report['historical_retention']=ret
    # Live controlled system regression with the exact DR1 restored parser.
    control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24);report['controlled_regression']=dict(lessons=controlled,documents={k:v for k,v in doc.items() if k!='records'})
    report['controlled_reference_reproduced']=all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact']
    report['parser_unchanged']=all(torch.equal(t,parser.state_dict()[k].cpu()) for k,t in parser_digest.items())
    protected.update(r1src.inputs);protected.update(r2src.inputs);report['protected_before']=protected
    require(all(audit.digest(Path(p))==h for p,h in protected.items()),'protected state modified')
    require(report['parser_unchanged'],'parser changed');report['protected_unchanged']=True
    report['updates']=updates;report['completed']=completed;report['latest_safe_validation_checkpoint']=str(state_path) if state_path else None
    eligible=[l for l in LESSONS if data[l]['train'] and data[l]['dev'] and data[l]['exam']]
    exam_pass=all(accuracy(report['exam'][l]['exam']['final'])>=a.mastery for l in eligible)
    transfer_pass=all(accuracy(res['transfer']['final'])>=a.mastery for res in report['exam'].values() if 'transfer' in res)
    retention_ok=br3.safe_history(ret);gates=dict(all_eligible_lessons_mastered=set(eligible)==set(completed),all_four_assessed=len(eligible)==4,exam_mastery=exam_pass,transfer_mastery=transfer_pass,retention=retention_ok,controlled_regression=report['controlled_reference_reproduced'],hlr_exam_executed=n>0,hlr_discriminating_evidence=any(e['route']=='HLR+Frontier+Controller+semantic' for e in ev.values()))
    report['gates']=gates;report['status']='INTERNAL_WRITTEN_EXAM_PASS' if all(gates.values()) else 'EXAM_EXECUTED_PARTIAL'
    # Held-out exam never changes checkpoint selection. Unsafe candidates are
    # not promoted; per-lesson validation checkpoints are retained for audit.
    report['promoted']=all(gates.values());
    if report['promoted']:report['selected_sha256']=checkpoint(a.run/'selected.pt',model,'A1_internal_written',True,parent,updates)
    for l,v in report['exam'].items():
        for sp,res in v.items():print('EXAM',l,sp,'SYSTEM',res['final']['correct'],'/',res['final']['total'],'SEMANTIC',res['final']['semantic_correct'],'HLR CHANGED',res['final']['hlr_changed'],flush=True)
    print('GATES',gates,flush=True)

def self_test():
    def q(id,skill,query,opts,label,group='word',split='train'):
        return dict(id=id,source_id=id,lesson='grammar' if skill=='grammar' else 'vocabulary',skill=skill,query=query,options=opts,label=label,group=group,split=split)
    e=Evidence([q('1','definition','a small domestic animal',['cat','car'],0),q('2','definition','a vehicle with wheels',['cat','car'],1),q('3','grammar','choose',['she is happy','she are happy'],0)])
    p=q('exam','cloze','a domestic animal',['cat','car'],0,split='exam');g=e.build(public(p));assert g['graph'] and '1' in g['provenance']
    alt=dict(p,label=1);assert e.build(public(alt))==g
    p2=dict(p,id='x',source_id='1',skill='definition',query='a small domestic animal');assert not e.build(public(p2))['graph']
    z=q('4','grammar','choose',['she is tired','she are tired'],0,split='exam');assert e.build(public(z))['graph']
    try:e.build(p);raise AssertionError('private accepted')
    except ValueError:pass
    try:Evidence([p]);raise AssertionError('exam evidence accepted')
    except ValueError:pass
    def fake(m,models,jobs,d,bs):return [dr.cr1.distance(j.edges,j.start,j.goal) for j in jobs]
    def fakeinput(id,edges,start,goal,family,size,order):return SimpleNamespace(edges=edges,start=start,goal=goal)
    m=SimpleNamespace(r=SimpleNamespace(r7=SimpleNamespace(Input=fakeinput)))
    out,n=neural_evidence(m,{},[p,z],e,'cpu',8,solve=fake);assert n==8 and out[p['id']]['bias']==[1.5,0.] and out[z['id']]['bias']==[1.5,-1.5]
    other,_=neural_evidence(m,{},[alt],e,'cpu',8,solve=fake);assert other[p['id']]==out[p['id']]
    disabled,_=neural_evidence(m,{},[p],e,'cpu',8,solve=lambda *args:[-1]*len(args[2]));assert disabled[p['id']]['bias']==[0.,0.]
    return {'passed':9,'total':9,'HLR_fixture':'simulated graph distances, not real checkpoint inference'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-014DR1'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014-ACADEMY'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--rounds',type=int,default=8);p.add_argument('--patience',type=int,default=3);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.0005);p.add_argument('--mastery',type=float,default=.9);a=p.parse_args()
    tests=self_test();print('SELF TEST',tests,flush=True)
    if a.self_test:return
    require(2<=a.rounds<=24 and 2<=a.patience<=a.rounds and 4<=a.batch<=32 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .8<=a.mastery<=1,'invalid budget')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014-ACADEMY',status='BLOCKED',self_tests=tests,core_updates=0,limitations=['Internal source-alignment written A1 exam, not CEFR certification. No listening, speaking, free writing or comprehensive reading.','HLR adapter checks actual reachability over deterministic lexical overlaps and grammar contrast patterns derived from study data. Not general syntactic parsing; coverage and decision changes are reported. Missing evidence is not a negative fact.','Semantic encoder and existing associative anchor memory remain active. 011 parser is frozen and evaluated on its supported relational domain; not forced onto unsupported natural English.','Source-key cloze distractors may admit multiple plausible answers; exact matched forms only. Studied definitions can precede held-out usage; transfer means not deliberately studied in this run.','Full profiles remain inventory, not fabricated lessons. A failed lesson does not erase prior independently selected validation checkpoints. Validation checkpoint is not exam-certified.','The DR1 controlled regression uses its original simulated witnesses; A1 evidence is independent training material, not simulated gold worlds.'])
    try:run(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        report['seconds']=time.perf_counter()-t;write(a.run/'summary.json',report);archive=a.run.parent/f'NEXUS-014-ACADEMY_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/nexus014academy.py')
            if (a.run/'progress.json').exists():z.write(a.run/'progress.json','progress.json')
            for name in ('provenance.json','attribution.json','source_catalog.json'):
                if (a.baseline/name).is_file():z.write(a.baseline/name,'source_manifests/'+name)
        print(report['status'],'REPORT',archive,flush=True)
if __name__=='__main__':main()
