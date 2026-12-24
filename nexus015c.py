"""NEXUS-015C: controlled neural procedural acquisition, not an arithmetic solver.
Uses the existing 007 HLR topology and 008 verifier. No new parameters.
Teacher generates abstract worlds and private grades only. Frozen HLR+verifier
executes candidate programs using public primitive relations and demonstrations;
its verified outputs (not hidden grades) supervise a separate HLR candidate.
No automatic production promotion. Run from TRIL-Nexus.
"""
import argparse, collections, copy, hashlib, itertools, json, math, random, time, traceback, zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from types import SimpleNamespace

SEED=150301
SYMBOLS=tuple('ABCDEFGHIJKLMNOP')
RELATIONS=('R','S')

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x): Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def programs(depth):return tuple(itertools.product(RELATIONS,repeat=depth))

@dataclass(frozen=True)
class Public:
    id:str
    nodes:tuple
    edges:tuple
    demos:tuple
    query:str
    depth:int
@dataclass(frozen=True)
class Grade:
    public:Public
    answer:str
    hidden_program:tuple

# All exact graph execution is confined to the synthetic teacher and tests.
def teacher_map(edges):return {(r,x):y for r,x,y in edges}
def compose(table,prog,x):
    for r in prog:
        if x is None:return None
        x=table.get((r,x))
    return x

def make_case(rng,depth,n,seen,case_id,target_index=None):
    ps=programs(depth)
    for _ in range(10000):
        nodes=tuple(sorted(rng.sample(SYMBOLS,n)))
        perms=[rng.sample(nodes,n) for _ in RELATIONS]
        if any(x==y for p in perms for x,y in zip(nodes,p)):continue
        if perms[0]==perms[1]:continue
        edges=tuple((r,x,y) for r,p in zip(RELATIONS,perms) for x,y in zip(nodes,p))
        key=digest(sorted(edges))
        if key in seen:continue
        table=teacher_map(edges);p=ps[target_index] if target_index is not None else rng.choice(ps)
        q=rng.choice(nodes);inputs=rng.sample([x for x in nodes if x!=q],3)
        demos=tuple((x,compose(table,p,x)) for x in inputs)
        # Avoid underdetermined teacher exercises: at least one observation
        # excludes every alternative in the declared finite hypothesis space.
        valid=[z for z in ps if all(compose(table,z,x)==y for x,y in demos)]
        if valid!=[p]:continue
        # Exclude tasks for which all candidate programs give the same answer
        # even without demonstrations; the demonstrations must matter.
        if len({compose(table,z,q) for z in ps})<2:continue
        shuffled=list(edges);rng.shuffle(shuffled);seen.add(key)
        return Grade(Public(case_id,nodes,tuple(shuffled),demos,q,depth),compose(table,p,q),p)
    raise RuntimeError('teacher generation exhausted')

def dataset(seed,depth,n,count,seen,split):
    rng=random.Random(seed)
    return [make_case(rng,depth,n,seen,f'{split}-{depth}-{n}-{i}',i%len(programs(depth))) for i in range(count)]

def check_public(p):
    require(type(p) is Public,'private grade cannot enter inference')
    require(p.query in p.nodes and p.depth in (2,3),'public task malformed')
    require(len(p.nodes)==len(set(p.nodes)) and all(x in SYMBOLS for x in p.nodes),'bad roster')
    require(all(x!=p.query and x in p.nodes and y in p.nodes for x,y in p.demos),'query appears as a demonstration')
    require(len({x for x,y in p.demos})==len(p.demos),'duplicate demo inputs')

def decide(p,table):
    """Host hypothesis bookkeeping only. table is NEURAL transitions, never
    teacher_map. Unknown transitions cannot silently eliminate hypotheses."""
    check_public(p);survivors=[];rejected=[]
    for prog in programs(p.depth):
        observed=[compose(table,prog,x) for x,_ in p.demos]
        if any(z is not None and z!=y for z,(_,y) in zip(observed,p.demos)):
            rejected.append(''.join(prog));continue
        out=compose(table,prog,p.query)
        survivors.append(dict(program=''.join(prog),observed=observed,output=out,complete=all(z is not None for z in observed) and out is not None))
    if not survivors or not all(z['complete'] for z in survivors):answer=None
    else:
        values={z['output'] for z in survivors};answer=next(iter(values)) if len(values)==1 else None
    return dict(answer=answer,survivors=survivors,rejected=rejected)

def input_for(r7,p,mode='full'):
    check_public(p)
    # T is the unknown demonstrated relation, not the hidden sequence of
    # primitives. Token T is already in the original byte vocabulary.
    edges=p.edges+(tuple(('T',x,y) for x,y in p.demos) if mode=='full' else ())
    return r7.Input(p.id,edges,p.query,'forward','T','base')

def primitive_jobs(r7,ps):
    return [(i,r,x,r7.Input(p.id,p.edges,x,'forward',r,'base')) for i,p in enumerate(ps) for r in RELATIONS for x in p.nodes]

@__import__('torch').no_grad()
def neural_tables(r9,models,ps,d,bs):
    """Real typed binding logits and independent verifier, with top-4 repair.
    No lookup of the target of an edge. Restrict outputs to public roster."""
    import torch
    for p in ps:check_public(p)
    jobs=primitive_jobs(r9.r007,ps);tables=[{} for _ in ps];trace=[[] for _ in ps]
    for off in range(0,len(jobs),bs):
        group=jobs[off:off+bs];rows=[z[3] for z in group]
        raw=r9.r007.typed_logits(models['core'],rows,d)
        require(torch.isfinite(raw).all().item(),'nonfinite HLR logits')
        candidates=[];inputs=[]
        for j,(i,r,x,row) in enumerate(group):
            ids=[ord(t) for t in ps[i].nodes]
            cs=sorted(ids,key=lambda k:(-float(raw[j,k]),k))[:4];candidates.append(cs)
            inputs.append(SimpleNamespace(edges=tuple((a,b) for rel,a,b in row.edges if rel==r),query=x,direction='forward'))
        scores=models['verifier'](*r9.r5.verifier_inputs(inputs,d),torch.tensor(candidates,device=d))
        require(torch.isfinite(scores).all().item(),'nonfinite verifier logits')
        for (i,r,x,row),cs,ss in zip(group,candidates,scores.cpu().tolist()):
            k=max(range(len(cs)),key=lambda j:(ss[j],-cs[j]));chosen=chr(cs[k]) if ss[k]>=r9.REF['verifier_threshold'] else None
            tables[i][r,x]=chosen
            trace[i].append(dict(relation=r,input=x,initial=chr(cs[0]),verified=chosen,candidates=list(map(chr,cs)),scores=ss))
    return tables,trace

def teacher_decisions(r9,models,ps,d,bs):
    tabs,trace=neural_tables(r9,models,ps,d,bs)
    out=[]
    for p,t,log in zip(ps,tabs,trace):
        z=decide(p,t);z['transitions']=log;out.append(z)
    return out

def predict(r7,model,ps,d,bs,mode='full'):
    import torch
    model.eval();out=[]
    with torch.no_grad():
        for off in range(0,len(ps),bs):
            batch=ps[off:off+bs];z=r7.typed_logits(model,[input_for(r7,p,mode) for p in batch],d)
            require(torch.isfinite(z).all().item(),'nonfinite student logits')
            for i,p in enumerate(batch):out.append(max(p.nodes,key=lambda x:float(z[i,ord(x)])))
    return out

def primitive_predictions(r7,model,ps,d,bs):
    import torch
    jobs=primitive_jobs(r7,ps);out=[]
    model.eval()
    with torch.no_grad():
        for off in range(0,len(jobs),bs):
            chunk=jobs[off:off+bs];z=r7.typed_logits(model,[v[3] for v in chunk],d)
            for i,(index,r,x,row) in enumerate(chunk):out.append(max(ps[index].nodes,key=lambda y:float(z[i,ord(y)])))
    return out

def score(pred,grades):
    require(len(pred)==len(grades),'grade count mismatch')
    return dict(total=len(grades),correct=sum(a==g.answer for a,g in zip(pred,grades)),abstain=sum(a is None for a in pred))
def assess(r7,student,grades,d,bs):
    return score(predict(r7,student,[g.public for g in grades],d,bs),grades)
def full_assess(r9,student,models,grades,d,bs):
    ps=[g.public for g in grades];direct=predict(r9.r007,student,ps,d,bs);nodemo=predict(r9.r007,student,ps,d,bs,'no_demos')
    decisions=teacher_decisions(r9,models,ps,d,bs);verified=[x['answer'] for x in decisions]
    # The complete system can recover the student's incorrect proposal; if
    # HLR+verifier cannot resolve the program, report uncertainty, not a guess.
    return dict(direct=score(direct,grades),no_demonstration_control=score(nodemo,grades),integrated=score(verified,grades),recovered=sum(v==g.answer and a!=g.answer for a,v,g in zip(direct,verified,grades)),details=[dict(public=asdict(g.public),expected=g.answer,hidden_program=g.hidden_program,direct=a,no_demos=n,integrated=v,reasoning=t) for g,a,n,v,t in zip(grades,direct,nodemo,verified,decisions)])

def counterfactual_pairs(grades):
    """Construct an independent intervention: same primitive world/query,
    different demonstrations from another legal program with different result.
    Teacher-only. Never train on these rows."""
    out=[]
    for g in grades:
        p=g.public;table=teacher_map(p.edges);xs=[x for x,_ in p.demos]
        for alt in programs(p.depth):
            ans=compose(table,alt,p.query)
            if ans==g.answer:continue
            demos=tuple((x,compose(table,alt,x)) for x in xs)
            if sum(all(compose(table,z,x)==y for x,y in demos) for z in programs(p.depth))!=1:continue
            out.append((g,Grade(Public(p.id+'-cf',p.nodes,p.edges,demos,p.query,p.depth),ans,alt)));break
    return out

def pair_score(r7,model,pairs,d,bs):
    flat=[g for pair in pairs for g in pair];p=predict(r7,model,[g.public for g in flat],d,bs)
    return dict(total=len(pairs),both_correct=sum(p[2*i]==a.answer and p[2*i+1]==b.answer for i,(a,b) in enumerate(pairs)),changed=sum(p[2*i]!=p[2*i+1] for i in range(len(pairs))))

def state(model):return {k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
def tensor_hash(model):
    h=hashlib.sha256()
    for k,v in sorted(model.state_dict().items()):h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def retained(before,after,truth):
    require(len(before)==len(after)==len(truth),'retention count mismatch')
    base=sum(x==y for x,y in zip(before,truth));lost=sum(a==t and b!=t for a,b,t in zip(before,after,truth));gain=sum(a!=t and b==t for a,b,t in zip(before,after,truth))
    return dict(total=len(truth),baseline_correct=base,lost=lost,gained=gain,correct=base-lost+gain,pass_gate=lost<=math.floor(.01*base))

def dr2_probe(a,m,models,parser,lang,dr,control,d):
    out={}
    for i,(l,s) in enumerate(control.items()):
        z,_,_=dr.evaluate_system(lang,m,models,parser,s['exam'],d,a.eval_batch,90000+i*10000);out[l]=dr.compact(z)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24)
    return dict(by_lesson=out,correct=sum(v['correct'] for v in out.values()),documents=doc['hybrid_exact'])

def history_probe(a,m,models,d):
    # Historical 012R6 world predictions, including witnesses; no refit and
    # no teacher-label use in inference. The historical decision chain itself
    # is not re-run here: report this as a world-prediction retention sample.
    from nexus012_integrity_replay import graph_from
    from nexus014cr1 import neural_solve
    jobs=[];expected=[]
    for j in (1,2):
        path=a.checkpoints/'NEXUS-012R6'/f'exam_{j}.jsonl'
        rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()][:a.history_cases]
        require(bool(rows),'missing historical rows')
        for row in rows:
            g=graph_from(row['graph'])
            for gg in [g]+[dict(g,start=w['pair'][0],goal=w['pair'][1]) for w in row['witnesses']]:
                for world in gg['worlds']:
                    jobs.append(m.r.r7.Input(gg['id'],world,gg['start'],gg['goal'],'epistemic',len(set(x for e in world for x in e)),'base'))
            expected.extend(row['preds']);expected.extend(x for w in row['witness_predictions'] for x in w)
    pred=neural_solve(m,models,jobs,d,a.eval_batch)
    return dict(total=len(expected),matches=sum(x==y for x,y in zip(pred,expected)),predictions=pred,expected=expected)

def run(a,report):
    import torch
    import torch.nn.functional as F
    import nexus012r6 as m, nexus011 as lang, nexus014dr2 as dr
    from nexus.checkpoint import save
    from nexus.learning import setup,device_for
    r9=m.r.r9;r7=r9.r007;d=device_for(a.device);setup(SEED,d,threads=a.threads)
    parent=read(a.checkpoints/'NEXUS-014DR2'/'summary.json');cp=a.checkpoints/'NEXUS-014DR2'/'selected.pt'
    require(parent['global_promotion'] and parent['protected_unchanged'] and sha(cp)==parent['candidate_sha256'],'DR2 checkpoint not promoted or changed')
    last=read(a.checkpoints/'NEXUS-015B-PROCEDURAL'/'summary.json')
    protected=dict(last['protected_after']);require(last['protected_unchanged'],'015B parent integrity failed')
    protected[str(cp)]=sha(cp);report['protected_before']=protected
    require(all(Path(p).is_file() and sha(p)==h for p,h in protected.items()),'protected state changed; do not train')
    models,hashes,c=r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    core=models['core'];original_hash=tensor_hash(core);student=copy.deepcopy(core);student.requires_grad_(True);r7.protect(student)
    report['core_parameters']=sum(x.numel() for x in core.parameters());report['trainable_parameters']=sum(x.numel() for x in student.parameters() if x.requires_grad)
    require(sum(x.numel() for x in student.parameters())==report['core_parameters'],'topology changed')
    parser=dr.load_candidate(cp,d);old=dr.c.old_rows(lang);control,_=dr.rows_for(lang,[q for v in old for q in v]);
    report['dr2_before']=dr2_probe(a,m,models,parser,lang,dr,control,d)
    require(report['dr2_before']['correct']==82 and report['dr2_before']['documents']==23,'historical DR2 baseline mismatch')
    report['history_before']=history_probe(a,m,models,d);require(report['history_before']['matches']==report['history_before']['total'],'historical 012R6 baseline mismatch')
    print('HISTORICAL BASELINE PASS',report['dr2_before']['correct'],report['history_before']['matches'],flush=True)
    seen=set();dev={h:dataset(SEED+100+h,h,6,a.dev,seen,'dev') for h in (2,3)}
    exams={f'depth{h}_n{n}':dataset(SEED+1000+h*100+n,h,n,a.exam,seen,'exam') for h in (2,3) for n in (6,8)}
    pairs={k:counterfactual_pairs(v) for k,v in exams.items()}
    ret=dataset(SEED+500,2,6,a.dev,seen,'retention');retpub=[g.public for g in ret]
    base_ret=primitive_predictions(r7,core,retpub,d,a.eval_batch)
    true_ret=[teacher_map(p.edges)[r,x] for p in retpub for r in RELATIONS for x in p.nodes]
    report['dataset_counts']=dict(dev={str(k):len(v) for k,v in dev.items()},exam={k:len(v) for k,v in exams.items()},retention=len(true_ret))
    report['dataset_hashes']={k:digest([asdict(g) for g in v]) for k,v in exams.items()};report['education']=[]
    # Frozen integrated teacher is measured separately; not claimed as new learning.
    # Independent exams are not scored until the final candidate is selected.
    selected=state(student);accepted=[];attempts=0;update_count=0;labels_total=0;label_correct=0
    cumulative=[]
    for depth in (2,3):
        start_state=state(student);prior_dev={h:assess(r7,student,dev[h],d,a.eval_batch) for h in (*cumulative,depth)}
        best=state(student);best_correct=prior_dev[depth]['correct'];best_step=0
        # Measure the complete candidate system on validation before training.
        base_system={h:score([z['answer'] for z in teacher_decisions(r9,dict(models,core=student),[g.public for g in dev[h]],d,a.eval_batch)],dev[h]) for h in (*cumulative,depth)}
        opt=torch.optim.AdamW([p for p in student.parameters() if p.requires_grad],lr=a.lr,foreach=False,fused=False)
        history=[];train_seen=0;consecutive=0;gate_streak=0;last_gain=0
        for step in range(1,a.steps+1):
            rng=random.Random(SEED+depth*100003+step*10000019)
            count=a.batch;new=[make_case(rng,depth,6,seen,f'train-{depth}-{step}-{i}',(step*count+i)%len(programs(depth))) for i in range(count)]
            # Fresh previous-lesson tasks, never replay the held-out datasets.
            if cumulative:
                new += [make_case(rng,cumulative[0],6,seen,f'replay-proc-{depth}-{step}-{i}') for i in range(max(1,count//4))]
            ps=[g.public for g in new];teach=teacher_decisions(r9,models,ps,d,a.eval_batch)
            good=[(g.public,t['answer']) for g,t in zip(new,teach) if t['answer'] is not None]
            # Audit only; grade is not used to filter/select a training label.
            labels_total+=len(good);label_correct+=sum(t['answer']==g.answer for g,t in zip(new,teach) if t['answer'] is not None)
            attempts+=1;train_seen+=len(new)
            if good:
                student.train();opt.zero_grad(set_to_none=True)
                x=[input_for(r7,p) for p,_ in good];target=torch.tensor([ord(y) for _,y in good],device=d)
                z=r7.typed_logits(student,x,d);loss=F.cross_entropy(z,target)
                # Preserve actual typed binding using a fresh primitive replay
                # query with an observed edge as supervision, as in 007 replay.
                jobs=[];ys=[]
                for p in ps:
                    r,u,v=rng.choice(p.edges);jobs.append(r7.Input(p.id,p.edges,u,'forward',r,'base'));ys.append(ord(v))
                replay=r7.typed_logits(student,jobs,d)
                with torch.no_grad():tlog=r7.typed_logits(core,jobs,d)
                kd=F.kl_div(F.log_softmax(replay/2,-1),F.softmax(tlog/2,-1),reduction='batchmean')*4
                loss=loss+.5*F.cross_entropy(replay,torch.tensor(ys,device=d))+.5*kd
                require(torch.isfinite(loss).item(),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(student.parameters(),1.,error_if_nonfinite=True);opt.step();update_count+=1
            if step%a.eval_every and step!=a.steps:continue
            scores={h:assess(r7,student,dev[h],d,a.eval_batch) for h in (*cumulative,depth)}
            keep=retained(base_ret,primitive_predictions(r7,student,retpub,d,a.eval_batch),true_ret)
            prev_ok=all(scores[h]['correct']>=prior_dev[h]['correct'] for h in cumulative)
            integrated_by_depth={h:score([z['answer'] for z in teacher_decisions(r9,dict(models,core=student),[g.public for g in dev[h]],d,a.eval_batch)],dev[h]) for h in (*cumulative,depth)}
            system_ok=all(integrated_by_depth[h]['correct']>=base_system[h]['correct'] for h in integrated_by_depth)
            safe=keep['pass_gate'] and prev_ok and system_ok;now=scores[depth]['correct']
            if safe and now>best_correct:
                best=state(student);best_correct=now;best_step=step;last_gain=step
            consecutive=consecutive+1 if safe and now>=math.ceil(.90*len(dev[depth])) else 0
            # Integrated teacher evaluates the lesson independently of parser or
            # student-only mastery. This score is not a neural-learning claim.
            integrated=integrated_by_depth[depth]
            gate_streak=gate_streak+1 if integrated['correct']>=math.ceil(.90*len(dev[depth])) else 0
            history.append(dict(step=step,updates=update_count,direct_dev=scores,integrated_dev=integrated,integrated_by_depth=integrated_by_depth,integrated_baseline=base_system,retention=keep,previous_lessons_preserved=prev_ok,integrated_preserved=system_ok,safe=safe,teacher_labels=labels_total,best_step=best_step))
            print('LESSON',depth,'STEP',step,'DIRECT',now,'/',len(dev[depth]),'INTEGRATED',integrated,'RETENTION_LOST',keep['lost'],'BEST',best_step,flush=True)
            if not safe:
                student.load_state_dict(best);opt=torch.optim.AdamW([p for p in student.parameters() if p.requires_grad],lr=a.lr*.5,foreach=False,fused=False)
            if consecutive>=2 and gate_streak>=2:break
            if step-last_gain>=a.patience*a.eval_every and best_step>0:break
        student.load_state_dict(best);selected=state(student);cumulative.append(depth)
        accepted.append(dict(depth=depth,selected_step=best_step,dev_before=prior_dev[depth],dev_after=assess(r7,student,dev[depth],d,a.eval_batch),integrated_confirmations=gate_streak,examples_seen=train_seen))
        report['education'].append(dict(lesson=depth,history=history,selection=accepted[-1]))
        save(a.run/f'lesson_{depth}_candidate.pt',dict(model=selected,config=asdict(c),parent_sha256=hashes['core'],scope='experimental only',depth=depth))
    report.update(updates_attempted=attempts,weight_updates=update_count,teacher_label_audit=dict(total=labels_total,correct=label_correct),lessons=accepted)
    report['exam']={}
    for k,grades in exams.items():
        before=full_assess(r9,core,models,grades,d,a.eval_batch)
        ps=[g.public for g in grades];after_direct=predict(r7,student,ps,d,a.eval_batch)
        after=dict(direct=score(after_direct,grades),integrated=before['integrated'],recovered=sum(v['integrated']==g.answer and x!=g.answer for v,g,x in zip(before['details'],grades,after_direct)))
        # Frozen teacher integrated score above is intentionally unchanged.
        # Also test the candidate as the actual HLR in the complete pipeline.
        candidate_models=dict(models,core=student)
        cand_integrated=full_assess(r9,student,candidate_models,grades,d,a.eval_batch)
        report['exam'][k]=dict(before=before,after_frozen_teacher=after,after_candidate_system=cand_integrated,counterfactual_before=pair_score(r7,core,pairs[k],d,a.eval_batch),counterfactual_after=pair_score(r7,student,pairs[k],d,a.eval_batch))
        print('EXAM',k,'DIRECT',before['direct'],'->',after['direct'],'CANDIDATE_SYSTEM',cand_integrated['integrated'],flush=True)
    report['primitive_retention']=retained(base_ret,primitive_predictions(r7,student,retpub,d,a.eval_batch),true_ret)
    candidate_models=dict(models,core=student)
    report['dr2_after']=dr2_probe(a,m,candidate_models,parser,lang,dr,control,d)
    report['history_after']=history_probe(a,m,candidate_models,d)
    report['original_core_unchanged']=tensor_hash(core)==original_hash
    report['candidate_changed']=tensor_hash(student)!=original_hash
    report['selected_update_steps']={str(x['depth']):x['selected_step'] for x in accepted}
    report['candidate_changed_tensors']=sum(not torch.equal(v.cpu(),core.state_dict()[k].cpu()) for k,v in student.state_dict().items())
    # Conservative scientific gates, not a production checkpoint promotion.
    report['gates']={
      'original_unchanged':report['original_core_unchanged'],
      'actual_neural_change':report['candidate_changed'] and update_count>0,
      'primitive_retention':report['primitive_retention']['pass_gate'],
      'historical_world_predictions':report['history_after']['matches']==report['history_after']['total'],
      'DR2_retention':report['dr2_after']['documents']==23 and all(report['dr2_after']['by_lesson'][l]['correct']==s['correct'] for l,s in report['dr2_before']['by_lesson'].items()),
      'integrated_mastery':all(z['after_candidate_system']['integrated']['correct']>=math.ceil(.90*z['after_candidate_system']['integrated']['total']) for z in report['exam'].values()),
      'neural_transfer':all(z['after_candidate_system']['direct']['correct']>=math.ceil(.75*z['after_candidate_system']['direct']['total']) and z['after_candidate_system']['direct']['correct']>z['before']['direct']['correct'] for z in report['exam'].values()),
      'demonstration_dependence':all(z['after_candidate_system']['direct']['correct']>z['after_candidate_system']['no_demonstration_control']['correct'] and z['counterfactual_after']['total']>0 and z['counterfactual_after']['both_correct']>=math.ceil(.70*z['counterfactual_after']['total']) for z in report['exam'].values())}
    report['status']='CONTROLLED_PROCEDURAL_LEARNING_PASS' if all(report['gates'].values()) else 'PROCEDURAL_LEARNING_NOT_DEMONSTRATED'
    dest=a.run/'experimental_candidate.pt';save(dest,dict(model=selected,config=asdict(c),parent_sha256=hashes['core'],status=report['status'],production_promotion=False));report['candidate_sha256']=sha(dest)

def self_test():
    seen=set();rows=dataset(SEED,2,6,40,seen,'fixture')+dataset(SEED+1,3,8,40,seen,'fixture')
    for g in rows:
        p=g.public;check_public(p);assert decide(p,teacher_map(p.edges))['answer']==g.answer
        assert decide(p,{})['answer'] is None
        assert decide(p,teacher_map(p.edges))==decide(Grade(p,'Z',('S',)).public,teacher_map(p.edges))
        assert decide(Public(p.id,p.nodes,p.edges,(),p.query,p.depth),teacher_map(p.edges))['answer'] is None
        try:decide(g,teacher_map(p.edges));raise AssertionError('private grade accepted')
        except RuntimeError:pass
    g=rows[0];p=g.public;table=teacher_map(p.edges);x=p.demos[0][0];possible={compose(table,z,x) for z in programs(p.depth)};impossible=next((v for v in p.nodes if v not in possible),None);assert impossible is not None
    assert decide(Public(p.id,p.nodes,p.edges,((x,impossible),),p.query,p.depth),table)['answer'] is None
    pairs=counterfactual_pairs(rows);assert pairs and all(a.answer!=b.answer and a.public.edges==b.public.edges for a,b in pairs)
    assert all(decide(b.public,teacher_map(b.public.edges))['answer']==b.answer for a,b in pairs)
    assert retained(['A','B'],['A','C'],['A','B'])['pass_gate'] is False
    assert retained(['A','B'],['A','B'],['A','B'])['pass_gate'] is True
    print('SELF-TEST PASS: 80 distinct worlds, private grade guard, ambiguity, no-demo, counterfactuals, retention; symbolic fixture tables only',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('runs/NEXUS-015C-PROCEDURAL-LEARNING'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--steps',type=int,default=96);p.add_argument('--batch',type=int,default=4);p.add_argument('--eval-every',type=int,default=16);p.add_argument('--eval-batch',type=int,default=12);p.add_argument('--dev',type=int,default=32);p.add_argument('--exam',type=int,default=64);p.add_argument('--history-cases',type=int,default=8);p.add_argument('--patience',type=int,default=5);p.add_argument('--threads',type=int,default=4);p.add_argument('--lr',type=float,default=.0003);p.add_argument('--self-test',action='store_true');a=p.parse_args();self_test()
    if a.self_test:return
    require(1<=a.steps<=1024 and 1<=a.batch<=16 and 1<=a.eval_every<=a.steps and 1<=a.eval_batch<=32 and 16<=a.dev<=256 and 16<=a.exam<=512 and 1<=a.history_cases<=64 and 0<a.lr<=.002 and 1<=a.threads<=16 and 1<=a.patience<=20,'invalid bounded configuration')
    a.run.mkdir(parents=True,exist_ok=False);start=time.perf_counter();report=dict(stage='NEXUS-015C',status='BLOCKED',new_parameters=0,production_promotion=False,limits=['Synthetic symbolic procedural induction, not arithmetic or natural-language comprehension.','Fixed R/S hypothesis alphabet and depth; Python enumerates candidates and compares predictions to public demonstrations. HLR and verifier predict individual transitions; no hidden program or expected answer enters inference.','Training modifies a separate copy of the existing HLR; first two blocks and embeddings protected by the original 007 policy. No changes to original model or architecture.','Integrated and isolated scores reported separately. Student generalization on labeled new worlds, 8-node transfer and demonstration counterfactuals. No claim of unbounded procedure discovery.','Frontier/controller retained and tested in DR2/012R6 historical probes; not used for enumeration of two/three-step programs. Parser is not needed for explicitly structured inputs, cannot gate HLR.','Historical retention sample, not the complete historical benchmark. No automatic promotion.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-start;write(a.run/'summary.json',report);zp=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:z.write(a.run/'summary.json','summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',zp,flush=True)
    if report['status'] in ('ERROR','INTEGRITY_FAILURE'):raise SystemExit(1)
if __name__=='__main__':main()
