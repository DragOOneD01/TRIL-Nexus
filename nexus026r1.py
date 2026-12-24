"""NEXUS-026R1. Repeat the 026 language lesson in the post-mathematics TRIL runtime.
No historical entry point is called. No fallback checkpoint and no promotion.
"""
from pathlib import Path
import argparse, dataclasses, hashlib, json, os, random, time, traceback, zipfile

ROOT = Path(__file__).resolve().parent
NAME = 'NEXUS-026R1-TRIL-POST-MATH'
IR2 = Path('runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION')
IR3 = Path('runs/NEXUS-015IR3-GLOBAL-INVESTIGATION')
# Digests of the two completed runs. Never infer lineage from a folder timestamp.
LOCK = {
    IR2/'summary.json': 'd23725f9d2156014c625039b632f7650dcd168df763566fd28ab5f8c978c9e6f',
    IR3/'summary.json': '093ab8ad77a7c5acb7169c4b1f4344fdf7699f22465c61c2407f9029b12d8fe6',
    Path('nexus015ir3.py'): 'caea91d717c06e4e2c9a9a5691e7b2990191ea7be13dbbc7e6fbd80dd902afb0',
    Path('nexus026.py'): 'dd07f43d03483fddfc883a2127d0becee9ec5121ea8b2daa34d9c6abde3ef9f3',
}

def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()

def write(p, obj):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False), encoding='utf8')
    tmp.replace(p)

def read(p):
    return p.read_text(encoding='utf-8-sig')

def identity():
    for path, digest in LOCK.items():
        check(path.is_file() and sha(path) == digest, 'Missing or different historical artifact: '+str(path))
    h = json.loads(read(IR3/'summary.json'))
    check(h['status']=='SYSTEM_GLOBAL_INVESTIGATION_PASS' and h['protected_unchanged']
          and h['gates'] and all(h['gates'].values()), 'Unvalidated IR3 state')
    journal = IR3/'epistemic_memory.jsonl'
    check(sha(journal)==h['snapshot_reuse']['journal_sha256'], 'Global evidence journal mismatch')
    return h, journal

def restore(a, report):
    history, journal = identity()
    import nexus015ir3 as system
    # ready constructs the complete model registry, including a branch solver whose
    # closure references this same registry. Never replace the dictionary.
    try:
        x = system.ready(a, report)
    except Exception:
        # The legacy loader emits a generic error if a protected path is gone.
        missing=[]
        different=[]
        for path,h in history['protected_after'].items():
            if not Path(path).is_file():
                missing.append(path)
            elif sha(path)!=h:
                different.append(path)
        report['dependency_diagnostics']=dict(missing=missing,different=different)
        print('Missing / changed dependencies',len(missing),len(different),flush=True)
        raise
    protected = report['protected_before']
    for p, digest in history['protected_after'].items():
        check(protected.get(p)==digest and sha(p)==digest, 'IR3 dependency mismatch: '+p)
    protected.update({str(p):digest for p,digest in LOCK.items()})
    protected[str(journal)] = history['snapshot_reuse']['journal_sha256']
    x.evidence = system.EvidenceMemory.restore(x.mod, journal)
    x.scope = history['snapshot_reuse']['scope']
    x.keys = [system.source_id(e) for e in system.b.catalogue(x.prev)]
    check(x.select.solver is not None, 'HLR branch solver is unavailable')
    check('core' in x.models and len(x.mem)>0, 'Missing integrated state')
    report['lineage'] = dict(stage=history['stage'], definitions=sorted(x.mem),
        math_memory=x.prev['memory_sha256'], notation=x.prev['notation_sha256'],
        global_journal=protected[str(journal)], journal_records=len(x.evidence.j.active()),
        models=sorted(x.models), auxiliary=['EvidenceNet','Investigator','PremiseVerifier'],
        core_tensor_sha256=system.c.tensor_hash(x.models['core']))
    print('TRIL', history['stage'], 'definitions',len(x.mem),'evidence records',
          len(x.evidence.j.active()),flush=True)
    return system,x,history

def reset_selector(system,x):
    # Old branch decisions must never mask damage to the candidate HLR.
    solver=x.select.solver
    check(solver is not None,'No learned selector')
    x.select=system.g.Selector(solver)

def system_exam(system,x,a,history):
    import nexus011 as lang
    reset_selector(system,x)
    x.models['core'].eval()
    audit={}
    # DR2 loader expands a module-global lexicon. Restore it between independent
    # exams, including on exceptions. Keep the 015IR3 implementation untouched.
    voc=lang.VOC
    try:
        retained=system.retention(a,x,audit)
    finally:
        lang.VOC=voc
    pubs,choose,post=system.policies(a,x)
    syn=system.synthetic(x,pubs,choose,post)
    ir=system.ir
    stress=ir.stress(a,x.r5,x.m,x.inv,x.ver,x.ev,x.device,ir.predictions(a,x.m,x.models,x.device,3))
    def no_fetch(key):
        raise RuntimeError('Unexpected acquisition during offline replay')
    stored=system.adaptive(x.keys,x.scope,x.evidence,pubs,choose,post,no_fetch,0)
    old=history['snapshot_reuse']['warm']
    q=stress['persistent']
    tests={
        'original_retention':bool(retained),
        'math_and_procedures':all(audit[k]['correct']>=history[k]['correct'] and
            audit[k]['total']==history[k]['total'] for k in ('math_retention','015d','015e','015f')),
        'math_per_case':[(t.get('goal'),t.get('args'),t.get('expr'),t['expected']) for t in audit['math_retention']['details']]
              ==[(t.get('goal'),t.get('args'),t.get('expr'),t['expected']) for t in history['math_retention']['details']]
              and all(t['new']!=t['expected'] or u['new']==u['expected']
                      for t,u in zip(history['math_retention']['details'],audit['math_retention']['details'])),
        'selector_used':x.select.calls>0 and bool(x.select.trace),
        'history':audit['history']==history['history'],
        'language_DR2':audit['dr2']==history['dr2'],
        'persisted_evidence':stored['answer']==old['answer'] and stored['cached_certified']==old['cached_certified']>0,
        'investigation':all(syn[k]['correct']==history['global_stress'][k]['correct'] and syn[k]['wrong']==0
                             for k in ('first','warm','cold')) and syn['warm']['queries']<syn['cold']['queries'],
        'conflicts':syn['conflict_recovery']==history['global_stress']['conflict_recovery'] and stress['conflict_quarantine'],
        'recovery':q['recoverable_correct']==q['recoverable']==history['ir2_stress']['persistent']['recoverable']
            and q['wrong']==q['unjustified_accept']==0 and q['wrong_to_right']==q['wrong_initial']>0,
    }
    audit.update(global_stress=syn,stress=stress,stored_evidence=stored,
                 selector_calls=x.select.calls,branch_trace=x.select.trace,gates=tests)
    return audit

def lesson_data(n,seed):
    _,_,data=n.curriculum.build(seed)
    sets={k:[w for pair in pairs for w in pair] for k,pairs in data.items()}
    def key(w):
        return tuple(sorted(map(tuple,w['edges']))), w['start'],w['direction'],w['hops']
    used={key(w) for rows in sets.values() for w in rows}
    check(len(used)==sum(map(len,sets.values())), 'Duplicate language world')
    fresh=[]
    for offset in range(1,9):
        for pair in n.curriculum.build(seed+offset*1009)[2]['exam']:
            if any(key(w) in used for w in pair):
                continue
            for w in pair:
                w['id']='fresh:'+str(len(fresh))
                used.add(key(w))
                fresh.append(w)
            if len(fresh)>=len(sets['exam']):
                break
        if len(fresh)>=len(sets['exam']):
            break
    check(len(fresh)==len(sets['exam']),'Insufficient additional paired worlds')
    sets['fresh']=fresh
    for rows in sets.values():
        for u,v in zip(rows[::2],rows[1::2]):
            check(u['question']==v['question'] and u['trace'][-1]!=v['trace'][-1]
                  and sorted(''.join(u['facts']))==sorted(''.join(v['facts'])), 'Bad pair')
    b=n.binding
    train=b.typed_dataset(seed+99,'train',2,set())
    seen={b.gh(q) for q in train}
    dev=b.typed_dataset(seed+100,'dev',1,seen)
    test=b.typed_dataset(seed+101,'exam',1,seen|{b.gh(q) for q in dev})
    return sets,train,dev,test

def typed(n,m,rows,d,bs):
    with n.torch.no_grad():
        m.eval()
        out=[]
        for i in range(0,len(rows),bs):
            rr=rows[i:i+bs]
            z=n.binding.typed_logits(m,list(map(n.binding.public,rr)),d)
            check(n.torch.isfinite(z).all().item(),'Nonfinite binding')
            out.extend(p==ord(q.answer) for p,q in zip(z.argmax(-1).cpu().tolist(),rr))
        return out

def assess(n,m,rows,d,bs):
    return {k:n.assess(m,rows,d,bs,k) for k in ('language','native','stress')}

def lost(before,after):
    check(len(before)==len(after),'Comparison length mismatch')
    return sum(a and not b for a,b in zip(before,after))

def regressions(before,after):
    out={}
    for k in ('native','stress'):
        left,right=before[k]['records'],after[k]['records']
        check([(q['id'],q['gold']) for q in left]==[(q['id'],q['gold']) for q in right],'Unpaired exam')
        out[k]=lost([q['correct'] for q in left],[q['correct'] for q in right])
    return out

def apply_procedure(system,x,goal,values,pred):
    if not pred or pred[-1] not in values:
        return None
    return system.i.call(goal,[values[pred[-1]]],x.mem,x.select,4000000,15)['answer']

def consequences(system,x,records,seed):
    # Only the public numeric inventory, operation and the predicted endpoint go
    # to the VM. The label is used separately in the grader. Same inventory per pair.
    reset_selector(system,x)
    rng=random.Random(seed)
    roster=list(map(ord,system.c.SYMBOLS))
    results=[]
    for j,q in enumerate(records):
        if j%2==0:
            values=dict(zip(roster,rng.sample(range(1,17),len(roster))))
            goal=rng.choice(('double','square'))
        answer=apply_procedure(system,x,goal,values,q['pred'])
        val=values[q['gold'][-1]]
        target=val*2 if goal=='double' else val*val
        results.append(dict(id=q['id'],operation=goal,values=values,answer=answer,
                            target=target,correct=q['correct'] and answer==target))
    return dict(correct=sum(t['correct'] for t in results),total=len(results),
                calls=x.select.calls,unique_branch_masks=len(x.select.cache),records=results)

def optimizer(n,m,lr):
    m.requires_grad_(False)
    for block in (m.blocks[0],m.blocks[1]):
        block.requires_grad_(True)
    return n.torch.optim.AdamW([p for p in m.parameters() if p.requires_grad],lr=lr,foreach=False,fused=False)

def update(n,m,rr,train_rows,d,opt):
    # Original 026 losses and corruption schedule. Structured rows are training
    # labels or independent replay inputs, never fields on language inference.
    m.train()
    opt.zero_grad(set_to_none=True)
    f,z=n.language(m,[n.public(w) for w in rr],d,True)
    loss=n.r6.loss_for(f,z,list(map(n.task,rr)),d,'soft_corrupt')
    loss.backward()
    f,z=n.native(m,rr,d,.25)
    (.5*n.r6.loss_for(f,z,list(map(n.task,rr)),d,'soft_corrupt')).backward()
    tr=random.choices(train_rows,k=len(rr))
    z=n.binding.typed_logits(m,list(map(n.binding.public,tr)),d)
    (.5*n.F.cross_entropy(z,n.torch.tensor([ord(q.answer) for q in tr],device=d))).backward()
    n.torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True)
    opt.step()
    return float(loss.detach())

def dev_math(system,x):
    # A small independent check using acquired definitions throughout education.
    reset_selector(system,x)
    results=[]
    for name,args in [('square',[7]),('double',[13]),('div2',[10]),('gcd',[18,12]),
                      ('sqrt',[25]),('tail_mul',[4,3]),('max',[9,2]),('log2',[16])]:
        z=system.i.call(name,args,x.mem,x.select,4000000,15)
        results.append(z['answer'])
    return results

def train(n,system,x,a,report,sets,train_rows,dev_rows):
    m=x.models['core']
    d=x.device
    n.setup(a.seed,d)
    random.seed(a.seed)
    base=assess(n,m,sets['dev'],d,a.batch)
    typ=typed(n,m,dev_rows,d,a.batch)
    dev0=dev_math(system,x)
    check(all(v is not None for v in dev0),'Mathematical development probes unresolved')
    report.update(baseline_dev=base,typed_dev_before=sum(typ),typed_dev_total=len(typ),
                  math_dev_before=dev0,history=[])
    best=n.cpu_state(m)
    best_step=0
    best_key=(base['language']['correct'],base['language']['pairs'])
    opt=optimizer(n,m,a.lr)
    report['trainable']=sum(p.numel() for p in m.parameters() if p.requires_grad)
    for step in range(1,a.updates+1):
        rr=random.choices(sets['train'],k=a.batch)
        # Match 026's order of Python RNG draws, including the coarse-read noise.
        loss=update(n,m,rr,train_rows,d,opt)
        if step%a.eval_every and step!=a.updates:
            continue
        ev=assess(n,m,sets['dev'],d,a.batch)
        te=typed(n,m,dev_rows,d,a.batch)
        check_math=dev_math(system,x)
        reg=regressions(base,ev)
        reg.update(typed=lost(typ,te),math=sum(u!=v for u,v in zip(dev0,check_math)))
        key=ev['language']['correct'],ev['language']['pairs']
        if not any(reg.values()) and key>best_key:
            best=n.cpu_state(m)
            best_key=key
            best_step=step
        row=dict(step=step,loss=loss,retention_lost=reg,correct={k:v['correct'] for k,v in ev.items()},
                 pairs=key[1],typed=sum(te),math=check_math,best_step=best_step)
        report['history'].append(row)
        print(row,flush=True)
        write(a.run/'progress.json',report['history'])
    m.load_state_dict(best,strict=True)
    m.eval().requires_grad_(False)
    report.update(best_step=best_step,typed_dev_after=sum(typed(n,m,dev_rows,d,a.batch)))
    return best


def language_exam(n,system,x,a,sets,test):
    m=x.models['core']
    results={}
    for k in ('exam','fresh'):
        z=assess(n,m,sets[k],x.device,a.batch)
        z['application']=consequences(system,x,z['language']['records'],a.seed+len(results))
        if k=='fresh':
            for field in ('facts','question'):
                rows=[dict(w,**{field: ['?']*len(w['facts']) if field=='facts' else '?'}) for w in sets[k]]
                z['blank_'+field]=n.assess(m,rows,x.device,a.batch,'language')
        results[k]=z
    results['typed']=typed(n,m,test,x.device,a.batch)
    return results

def gates(before,after,changed,step,retained):
    checks=dict(updated=changed and step>0,integrated_retention=retained,
                typed_retention=lost(before['typed'],after['typed'])==0)
    for k in ('exam','fresh'):
        a,b=before[k],after[k]
        m=b['language']
        checks[k+'_native']=not any(regressions(a,b).values())
        checks[k+'_language']=m['correct']>a['language']['correct'] and 10*m['correct']>=9*m['total']
        checks[k+'_pairs']=20*m['pairs']>=9*m['total']
        app=b['application']
        checks[k+'_application']=app['calls']>0 and app['correct']==m['correct']
    b=after['fresh']
    checks['text_dependence']=all(b['language']['correct']>b[k]['correct'] for k in ('blank_facts','blank_question'))
    return checks

def brief(z):
    return {k:dict(correct=z[k]['language']['correct'],pairs=z[k]['language']['pairs'],
                   total=z[k]['language']['total'],application=z[k]['application']['correct'],
                   native=z[k]['native']['correct'],stress=z[k]['stress']['correct']) for k in ('exam','fresh')}

def run(a,r):
    system,x,history=restore(a,r)
    import nexus026 as n
    from nexus.checkpoint import save,load
    parent=x.models['core']
    parent_hash=system.c.tensor_hash(parent)
    print('Verifying post-math system before any gradient step...',flush=True)
    before=system_exam(system,x,a,history)
    write(a.run/'system_before.json',before)
    r['before_gates']=before['gates']
    print('BASELINE',r['before_gates'],flush=True)
    if not all(before['gates'].values()):
        r['status']='BASELINE_MISMATCH'
        return
    if a.preflight_only:
        r['status']='PREFLIGHT_ONLY'
        return
    sets,tr,dev,test=lesson_data(n,a.seed)
    write(a.run/'worlds.json',sets)
    r['worlds_sha256']=sha(a.run/'worlds.json')
    r['counts']={k:len(v) for k,v in sets.items()}
    # A branch of the full restored state. Frozen auxiliary models and external
    # memories remain shared. Changes are limited to the two 026 input blocks.
    import copy
    x.models['core']=copy.deepcopy(parent)
    m=x.models['core']
    check(system.c.tensor_hash(m)==parent_hash,'Wrong starting tensors')
    reset_selector(system,x)
    best=train(n,system,x,a,r,sets,tr,dev)
    changed=system.c.tensor_hash(m)!=parent_hash
    r['changed_tensors']=[k for k,v in parent.state_dict().items() if not n.torch.equal(v.cpu(),best[k])]
    check(all(k.startswith(('blocks.0.','blocks.1.')) for k in r['changed_tensors']),'Unexpected parameter change')
    check(changed==bool(r['changed_tensors']),'Tensor identity mismatch')
    r['candidate_changed']=changed
    # Seal selection before opening either language examination.
    if changed:
        cp=a.run/'candidate_unpromoted.pt'
        save(cp,dict(model=best,config=dataclasses.asdict(m.config),step=r['best_step'],
                     lineage=r['lineage'],parent_registry_sha256=sha(IR3/'summary.json'),production_promotion=False))
        r['candidate_sha256']=sha(cp)
        expected_hash=system.c.tensor_hash(m)
        m.load_state_dict(load(cp)['model'],strict=True)
        check(system.c.tensor_hash(m)==expected_hash and r['best_step']>0,'Invalid selection')
    x.models['core']=parent
    original=language_exam(n,system,x,a,sets,test)
    write(a.run/'language_before.json',original)
    x.models['core']=m
    selected=language_exam(n,system,x,a,sets,test)
    write(a.run/'language_after.json',selected)
    r.update(baseline=brief(original),selected=brief(selected),typed_exam_before=sum(original['typed']),
             typed_exam_after=sum(selected['typed']),typed_exam_total=len(test),
             fresh_controls={k:selected['fresh'][k]['correct'] for k in ('blank_facts','blank_question')})
    print('LANGUAGE',r['baseline'],'->',r['selected'],flush=True)
    print('Re-evaluating the complete post-math state with selected weights...',flush=True)
    after=system_exam(system,x,a,history)
    write(a.run/'system_after.json',after)
    r['after_gates']=after['gates']
    r['math']={k:{f:v['math_retention'][f] for f in ('total','correct','lost','wrong')}
               for k,v in [('before',before),('after',after)]}
    r['gates']=gates(original,selected,changed,r['best_step'],all(after['gates'].values()))
    r['gates']['parent_unchanged']=system.c.tensor_hash(parent)==parent_hash
    r['status']='BOUNDED_PASS' if all(r['gates'].values()) else 'FAIL_OR_PARTIAL'
    print('GATES',r['gates'],flush=True)

def main():
    os.chdir(ROOT)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--device',choices=('cpu','cuda','auto'),default='cuda')
    p.add_argument('--batch',type=int,default=2)
    p.add_argument('--updates',type=int,default=768)
    p.add_argument('--eval-every',type=int,default=128)
    p.add_argument('--lr',type=float,default=.0001)
    p.add_argument('--preflight-only',action='store_true')
    a=p.parse_args()
    if min(a.updates,a.eval_every,a.batch)<1 or not 0<a.lr<1:
        p.error('Invalid training configuration')
    # a.steps belongs to the historical mathematical VM, not the optimizer.
    a.seed=230023
    a.steps=4000000
    a.seconds_per_item=15.
    a.threads=4
    a.eval_batch=12
    a.history_cases=8
    a.previous=IR2
    a.checkpoints=Path('runs')
    a.run=Path('runs')/NAME/str(time.time_ns())
    a.run.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    report=dict(stage=NAME,status='ERROR',promotion=False,
                settings={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
                limits=['Controlled English with public sentence boundaries and hop count.',
                        'Original 023/026 exam reused. Fresh pairs exclude matching original problem keys, same grammar.',
                        'Operation and numeric inventory supplied separately. No free-text math parsing claim.',
                        'Only HLR input blocks receive gradients. Math and evidence are system checks.',
                        'No re-training of Academy or new knowledge fetched from the internet.'])
    try:
        run(a,report)
    except Exception as e:
        report.update(status='ERROR',error=str(e),traceback=traceback.format_exc())
        print(report['traceback'],flush=True)
    finally:
        bad=[]
        for path,h in report.get('protected_before',{}).items():
            try:
                if sha(path)!=h:
                    bad.append(path)
            except OSError:
                bad.append(path)
        report['integrity_failures']=bad
        report['protected_unchanged']=not bad if report.get('protected_before') else None
        if bad:
            report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.monotonic()-started
        write(a.run/'summary.json',report)
        out=Path('runs')/(NAME+'_report_'+a.run.name+'.zip')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for path in sorted(a.run.glob('*.json')):
                z.write(path,path.name)
            for path in (Path(__file__),Path('nexus026.py'),Path('nexus015ir3.py')):
                if path.is_file():
                    z.write(path,'source/'+path.name)
        print(report['status'],'REPORT',out.resolve(),flush=True)
    return int(report['status'] in ('ERROR','INTEGRITY_FAILURE','BASELINE_MISMATCH'))

if __name__=='__main__':
    raise SystemExit(main())
