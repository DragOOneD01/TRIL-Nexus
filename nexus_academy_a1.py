"""Academy A1 continuation of the validated Academy Learn trainer.
No change to the original parser, HLR, core, encoder or decision functions.
Full A1 completion is not inferred from source recall or explicit bindings.
"""
import argparse, collections as C, copy, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus_academy_rules as rc
import nexus_academy_learn as learn
import academy_a1_extension as ext

STAGE='NEXUS-014-ACADEMY-A1'
SEED=learn.SEED
require=learn.require
compact=learn.compact

def verify_files(protected):
    require(all(Path(p).is_file() and rc.sha(p)==h for p,h in protected.items()),'protected state changed or missing')

def safe_legacy_study(data,plan,base):
    # Use only study content that survived compiler quarantine, never a
    # held-out source row or an excluded witness. Exact field matches required.
    study={r['source_id']:r for u in plan['units'] for r in u['study']};out=[]
    for l in base.LESSONS:
        for q in data[l]['train']:
            r=study.get(q['source_id']);sk=q['skill']
            if r is None:continue
            channels={k:{base.norm(x['text']) for x in v} for k,v in r['channels'].items()};target=base.norm(q['options'][q['label']]);ok=False
            if sk=='definition':ok=base.norm(q['query']) in channels.get('definition',set()) and any(base.norm(x)==target for x in r['subject'])
            elif sk=='cloze':ok=base.norm(q['source_sentence']) in channels.get('positive',set()) and any(base.norm(x)==target for x in r['subject'])
            elif sk=='verb_form':ok=any(f['relation']=='verb_form:'+q['role'] and base.norm(f['object'])==target for f in r['facts'])
            elif sk.startswith('grammar'):
                ok=target in channels.get('positive',set()) and all(base.norm(v) in channels.get('positive',set())|channels.get('negative',set()) for v in q['options'])
                if sk=='grammar_explanation':ok=ok and base.norm(q['query']) in channels.get('explanation',set())
            if ok:out.append(q)
    return out

def acc(x):return x['correct']/x['total'] if x['total'] else 0.
def grouped(rr):
    out=C.defaultdict(list)
    for r in rr:out[r['recipe']].append(r)
    return out

def run(a,report):
    import torch, nexus011 as lang, nexus012r6 as m, nexus014a as academy, nexus014dr2 as dr
    import nexus014academy_dr2r1a as prev_impl
    from nexus.learning import setup,device_for
    from nexus.checkpoint import save,load
    F=torch.nn.functional;br3=prev_impl.base.br3;d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1
    old_data,old_ev=learn.load_inputs(a,report);plan,scope,units,attrib,hashes=rc.load_curriculum(a.curriculum);pack=rc.read(a.rules);cfg=rc.read(a.config);extension=rc.read(a.extension)
    require(extension['schema_version']==1 and extension['subject']==plan['subject'],'extension mismatch')
    prev=rc.read(a.previous/'summary.json');cp=a.previous/'selected.pt';require(prev['stage']=='NEXUS-014DR2' and prev['global_promotion'] and all(prev['gates'].values()) and prev['protected_unchanged'],'DR2 not promoted');require(rc.sha(cp)==prev['candidate_sha256'],'DR2 hash mismatch')
    parent_report=a.parent/'summary.json';parent_cp=a.parent/'selected_structured.pt';parent=rc.read(parent_report)
    require(parent['stage']=='NEXUS-014-ACADEMY-LEARN' and parent['status']=='STRUCTURED_CURRICULUM_PASS' and parent['positive_heldout_delta'] and parent['protected_unchanged'],'Learn parent not promoted')
    require(rc.sha(parent_cp)==parent['selected_sha256'],'Learn parent checkpoint mismatch')
    require(parent['curriculum_inputs']==report['curriculum_inputs'],'Learn input hashes differ')
    protected={**prev['protected_after'],**parent['protected_after'],str(cp):prev['candidate_sha256'],str(parent_cp):parent['selected_sha256'],str(parent_report):rc.sha(parent_report),**report['curriculum_inputs'],str(a.extension):rc.sha(a.extension),**{str(a.baseline/n):h for n,h in prev_impl.base.audit.EXPECTED.items()}}
    report['protected_before']=protected;verify_files(protected)
    old_train,old_dev,old_exam=dr.c.old_rows(lang);parser=dr.load_candidate(cp,d);parser_state=br3.snapshot(parser);models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    control,_=dr.rows_for(lang,old_train+old_dev+old_exam);controlled={}
    for li,(l,ss) in enumerate(control.items()):
        s,_,_=dr.evaluate_system(lang,m,models,parser,ss['exam'],d,a.eval_batch,90000+li*10000);controlled[l]=compact(s)
    doc=dr.document_exam(lang,m,models,parser,control,d,a.eval_batch,24)
    require(all(controlled[l]['correct']==prev['system_exam'][l]['correct'] for l in controlled) and doc['hybrid_exact']==prev['document_exam']['hybrid_exact'],'DR2 regression')
    report['dr2_regression']={'correct':sum(v['correct'] for v in controlled.values()),'documents':doc['hybrid_exact']};print('DR2 REGRESSION',report['dr2_regression'],flush=True)
    ar1=academy.Archive(a.reports,'NEXUS-013DAR1',a.r1_report);ar2=academy.Archive(a.reports,'NEXUS-013DAR2',a.r2_report);protected.update(ar1.inputs);protected.update(ar2.inputs);verify_files(protected)
    f=ar1.obj('curriculum.json');natural=ar2.obj('curriculum.json');mem=ar2.obj('anchor_labels.json')['words'];original=academy.cart.encode_model(ar2.checkpoint('direct_candidate.pt')['state'],d);original.eval().requires_grad_(False)
    state=load(parent_cp);require(state['parser_parent_sha256']==rc.sha(cp) and state['completed']==parent['completed'],'parent state mismatch')
    teacher=copy.deepcopy(original);teacher.load_state_dict(state['model'],strict=True);teacher.eval().requires_grad_(False);model=copy.deepcopy(teacher).requires_grad_(True)
    hist={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')};hist['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    db=br3.history_eval(original,r1,hist['dev'],d);eb=br3.history_eval(original,r1,hist['exam'],d);pdb=br3.history_eval(teacher,r1,hist['dev'],d);peb=br3.history_eval(teacher,r1,hist['exam'],d)
    valid=lambda t:0<len(r1.tokenize(t))<=r1.TOKENS
    # Previous composition remains intact; no exam rows enter replay/training.
    cues={rc.digest({'rule_id':t['rule_id'],'bindings':t['bindings']}):t for t in rc.read(a.cues)['templates']};old={k:learn.prepare(v,old_ev,cues,k) for k,v in old_data.items()}
    extra,diagnostics=ext.expand(plan,pack,extension,valid);new,composition_diag=ext.new_compositions(plan,pack,cfg,extension,valid)
    report['curriculum_extension']=diagnostics;report['composition_extension']=composition_diag;report['scope']={'linked':sum(bool(x['matching_teaching_source_ids']) for x in scope),'total':len(scope)}
    rows={k:extra[k]+new[k] for k in ext.SPLITS};train=rows['train'];dev=rows['dev_candidate'];train_ids={r['id'] for r in train};dev_ids={r['id'] for r in dev};exam_ids={r['id'] for r in rows['exam_candidate']};require(not train_ids&dev_ids and not train_ids&exam_ids and not dev_ids&exam_ids,'exercise identity leakage')
    for sp in ext.SPLITS:require(not {r['id'] for r in rows[sp]}&{r['id'] for r in old[sp]},'old composition duplicated')
    for sp in ext.SPLITS:
        for other in ext.SPLITS:
            if sp!=other:require(not {r['group'] for r in new[sp]}&{r['group'] for r in old[other]+new[other]},'cross-stage composition subject leakage')
    for sp in ext.SPLITS:require(len({r['id'] for r in rows[sp]})==len(rows[sp]),'duplicate exercise id')
    report['new_counts']={k:dict(C.Counter(r['category'] for r in v)) for k,v in rows.items()};print('CURRICULUM',report['new_counts'],'SCOPE',report['scope'],flush=True)
    def live(rr):return learn.infer(rr,lang,parser,m,models,d,a.eval_batch,dr.cr1.neural_solve,prev_impl.parse_graphs)
    def assess(rr,dd,mm=None):return learn.assess(model if mm is None else mm,r1,rr,dd,d,torch,mem,br3,a.batch)
    def safe():
        now=br3.history_eval(model,r1,hist['dev'],d);ret=br3.history_compare(hist['dev'],db,now);parent_ret=br3.history_compare(hist['dev'],pdb,now);return ret,parent_ret,br3.safe_history(ret) and br3.safe_history(parent_ret)
    # Evidence is immutable and computed with live HLR; parser cannot veto.
    td=live(train+old['train']);dd=live(dev+old['dev_candidate']);print('HLR TRAIN',sum(v['winner'] is not None for v in td.values()),'/',len(td),flush=True)
    old_dev_by=grouped(old['dev_candidate']);old_floor={k:assess(rr,dd,teacher)['correct'] for k,rr in old_dev_by.items()};old_sem_floor=assess(old['dev_candidate'],dd,teacher)['semantic_correct'];report['old_dev_floor']=old_floor;report['old_semantic_dev_floor']=old_sem_floor
    prior=[r for r in old['train'] if r['item'] is not None and td[r['id']]['winner'] is not None and r['item']['options'][td[r['id']]['winner']] in r['expected']]
    # Unchanged Learn update/rollback policy. Old integrated mastery must be
    # preserved, and cumulative historical retention is measured against R2.
    rng=random.Random(SEED);completed=[];floors={};updates=0;report['lessons']=[];params=list(model.parameters());trg=grouped(train);dvg=grouped(dev)
    stage_order=['facts_'+s['id'] for s in plan['stages']];order=stage_order+[k for k in sorted(trg) if k.startswith('rules_')]+['source_contrasts']+[r['id'] for r in extension['extra_recipes']];order=list(dict.fromkeys(order+[k for k in trg if k not in order]))
    require(set(trg)==set(dvg),'lesson split mismatch')
    for recipe in order:
        if recipe not in trg:continue
        tr,dv=trg[recipe],dvg[recipe];rec={'recipe':recipe,'category':tr[0]['category'],'train':len(tr),'dev':len(dv),'history':[]};report['lessons'].append(rec);start=br3.snapshot(model);initial=assess(dv,dd);rec['initial']=compact(initial)
        verified=[r for r in tr if td[r['id']]['winner'] is not None and r['item']['options'][td[r['id']]['winner']] in r['expected']];rec['teacher_verified']=len(verified);rng.shuffle(verified);best_state=start;best_rank=(initial['correct'],-initial['hlr_wrong'],initial['semantic_correct']);lr=a.lr;seen=set();accepted=0
        for i in range(0,len(verified),a.batch):
            chunk=verified[i:i+a.batch];require(not seen&{r['id'] for r in chunk},'repeated new exercise');seen.update(r['id'] for r in chunk)
            batch=chunk+rng.sample(prior,min(len(prior),max(1,len(chunk)//3)));model.train();opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False);opt.zero_grad(set_to_none=True)
            zz=learn.logits(model,r1,batch,d,torch,mem,br3);loss=torch.stack([F.cross_entropy(z[None,:],torch.tensor([td[r['id']]['winner']],device=d)) for z,r in zip(zz,batch)]).mean()
            key=list(hist['train'])[updates%len(hist['train'])];rr,mm=hist['train'][key];rt=r1.tensorize(rng.sample(rr,min(3*len(chunk),len(rr))),d,mm)
            with torch.no_grad():tl,tv=br3.vectors(teacher,rt)
            ml,mv=br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+8*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean());require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
            now=assess(dv,dd);ret,parent_ret,safe_now=safe();rank=(now['correct'],-now['hlr_wrong'],now['semantic_correct'])
            # Avoid costly redundant checks for candidates already rejected.
            if safe_now and rank>=best_rank:
                safe_now=all(assess(dvg[k],dd)['correct']>=n for k,n in floors.items()) and all(assess(rr,dd)['correct']>=old_floor[k] for k,rr in old_dev_by.items()) and assess(old['dev_candidate'],dd)['semantic_correct']>=old_sem_floor-.01*len(old['dev_candidate'])
            else:safe_now=False
            rec['history'].append(dict(step=updates,loss=float(loss.detach()),lr=lr,dev=compact(now),safe=safe_now,retention=ret,parent_retention=parent_ret))
            if safe_now:best_state=br3.snapshot(model);best_rank=rank;accepted+=1
            else:model.load_state_dict(best_state);lr=max(a.lr/64,lr*.5)
        model.load_state_dict(best_state);final=assess(dv,live(dv));mastered=acc(final)>=a.mastery and final['hlr_wrong']==0 and safe()[2];rec.update(final=compact(final),new_examples=len(seen),accepted_updates=accepted,mastered=mastered)
        if mastered:
            completed.append(recipe);floors[recipe]=final['correct'];prior.extend(verified);path=a.run/f'lesson_{len(completed):02d}.pt';verify_files(protected);save(path,dict(model=best_state,parser_parent_sha256=rc.sha(cp),semantic_parent_sha256=rc.sha(parent_cp),completed=list(completed),full_a1=False));rec['checkpoint_sha256']=rc.sha(path)
        else:model.load_state_dict(start);rec['rollback']=True
        print('LESSON',recipe,rec['final']['correct'],'/',rec['final']['total'],'SEMANTIC',rec['final']['semantic_correct'],'MASTERED',mastered,'ACCEPTED',accepted,flush=True)
        rc.write(a.run/'progress.json',report['lessons'])
    # Retest the original 150 compositions, new held-out combinations, and
    # recall of studied material. None of these test sets selected weights.
    report['completed']=completed;report['updates_attempted']=updates;report['weights_changed']=any(not torch.equal(v,teacher.state_dict()[k]) for k,v in model.state_dict().items());report['exam']={}
    for name,rr in [('previous_compositions',old['exam_candidate']),('new_compositions',new['exam_candidate']),('studied_fact_recall',[r for r in extra['exam_candidate'] if r['category']=='studied_fact_recall']),('reviewed_rule_recall',[r for r in extra['exam_candidate'] if r['category']=='reviewed_rule_recall']),('studied_source_contrast',[r for r in extra['exam_candidate'] if r['category']=='studied_source_contrast'])]:
        if not rr:continue
        ed=live(rr);report['exam'][name]={'before':compact(assess(rr,ed,teacher)),'after':compact(assess(rr,ed)),'by_recipe':{k:compact(assess(v,ed)) for k,v in grouped(rr).items()}};print('EXAM',name,report['exam'][name]['before']['correct'],'->',report['exam'][name]['after']['correct'],'/',len(rr),flush=True)
    # Historical 231-question benchmark: same question construction/scorer as
    # DR2R1A, with safe study memory only; NEVER used for optimization or selection.
    hist_protected={prev_impl.norm(r['gloss']) for sp in ('dev','exam') for rr,_ in hist[sp].values() for r in rr}
    raw=rc.read(a.baseline/'teaching_records.json');legacy,skip,inv=prev_impl.rules.curriculum(raw,valid,hist_protected)
    exam=[q for l in prev_impl.LESSONS for sp in ('exam','transfer') for q in legacy[l][sp]];legacy_hash=hashlib.sha256(json.dumps([q['id'] for q in exam],ensure_ascii=False).encode()).hexdigest();require(len(exam)==plan['legacy']['count'] and legacy_hash==plan['legacy']['ids_sha256'],'legacy benchmark identity mismatch')
    study=safe_legacy_study(legacy,plan,prev_impl.base)
    held_text={prev_impl.norm(t) for l in prev_impl.LESSONS for sp in prev_impl.base.SPLITS[1:] for q in legacy[l][sp] for t in ([q['query'],q['source_sentence']] if q['skill']=='cloze' else q['options'] if q['skill'].startswith('grammar') else [q['query']])}
    prev_impl.StudyMemory.prior_lex=tuple(r for r in f['wordnet']['train']+natural['train'] if r.get('word') and r['word']!='unseen name' and r.get('gloss') and prev_impl.norm(r['gloss']) not in hist_protected|held_text and valid(r['gloss']))
    legacy_ev,calls=prev_impl.evidence(lang,parser,m,models,exam,prev_impl.StudyMemory(study),d,a.eval_batch);report['legacy_exam']={'id_sha256':legacy_hash,'safe_study_questions':len(study),'calls':calls,'by_lesson':{}}
    for l in prev_impl.LESSONS:
        for sp in ('exam','transfer'):
            rr=legacy[l][sp]
            if rr:report['legacy_exam']['by_lesson'][l+':'+sp]={'before':prev_impl.compact(prev_impl.evaluate(teacher,r1,rr,legacy_ev,d,torch,mem)),'after':prev_impl.compact(prev_impl.evaluate(model,r1,rr,legacy_ev,d,torch,mem))}
    for k in ('before','after'):
        report['legacy_exam'][k]={field:sum(v[k][field] for v in report['legacy_exam']['by_lesson'].values()) for field in ('total','correct','semantic_correct','hlr_decisive','hlr_recovered','hlr_wrong')}
    print('LEGACY EXAM',report['legacy_exam']['before'],'->',report['legacy_exam']['after'],flush=True)
    now=br3.history_eval(model,r1,hist['exam'],d);report['retention']=br3.history_compare(hist['exam'],eb,now);report['parent_retention']=br3.history_compare(hist['exam'],peb,now);require(all(torch.equal(v,parser.state_dict()[k].cpu()) for k,v in parser_state.items()),'parser changed');verify_files(protected)
    old_result=report['exam']['previous_compositions'];old_ok=all(s['correct']==parent['exam_by_recipe'][k]['correct'] and s['hlr_wrong']==0 for k,s in old_result['by_recipe'].items());old_sem_ok=old_result['after']['semantic_correct']>=parent['exam_final']['semantic_correct']-.01*old_result['after']['total'];new_ok=bool(new['exam_candidate']) and all(s['correct']>=a.mastery*s['total'] and s['hlr_wrong']==0 for s in report['exam']['new_compositions']['by_recipe'].values())
    report['gates']=dict(all_available_lessons=set(completed)==set(trg),previous_compositions=old_ok,previous_semantic_retention=old_sem_ok,new_compositions=new_ok,history_retention=br3.safe_history(report['retention']) and br3.safe_history(report['parent_retention']),legacy_exam=all(acc(v['after'])>=a.mastery and v['after']['hlr_wrong']==0 for v in report['legacy_exam']['by_lesson'].values()),curriculum_scope_complete=report['scope']['linked']==report['scope']['total'])
    # Save the best validated partial result locally; do not overwrite either parent.
    if report['gates']['history_retention'] and old_ok and old_sem_ok and new_ok and completed and report['weights_changed']:
        path=a.run/'selected_available_a1.pt';save(path,dict(model=br3.snapshot(model),parser_parent_sha256=rc.sha(cp),semantic_parent_sha256=rc.sha(parent_cp),completed=completed,full_a1=False));report['selected_sha256']=rc.sha(path)
    report['status']='AVAILABLE_CURRICULUM_PASS' if all(report['gates'][k] for k in ('all_available_lessons','previous_compositions','previous_semantic_retention','new_compositions','history_retention')) else 'PARTIAL_OR_NOT_MASTERED';report['full_a1']=False;print('GATES',report['gates'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014-ACADEMY-A1'));p.add_argument('--curriculum',type=Path,default=Path('runs/NEXUS-014-ACADEMY-CURRICULUM'));p.add_argument('--composition',type=Path,default=Path('runs/NEXUS-014-ACADEMY-COMPOSITION'));p.add_argument('--rules',type=Path,default=Path('academy_english_a1_rules.json'));p.add_argument('--config',type=Path,default=Path('academy_english_a1_composition.json'));p.add_argument('--cues',type=Path,default=Path('academy_english_a1_learning_cues.json'));p.add_argument('--extension',type=Path,default=Path('academy_english_a1_extension.json'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--parent',type=Path,default=Path('runs/NEXUS-014-ACADEMY-LEARN'));p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.001);p.add_argument('--mastery',type=float,default=.90);a=p.parse_args();require(4<=a.batch<=32 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .85<=a.mastery<=1,'bad budget');a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage=STAGE,status='BLOCKED',new_parameters=0,core_updates=0,parser_updates=0,full_a1=False,limits=['Structured and studied-fact exercises are not a full A1 exam.','77 reviewed rules have scoped conclusions, not exhaustive grammar.','No spontaneous general-language parsing or listening/speaking certification.','Legacy exam is evaluated after training with the historical adapter, not used as a training target.'])
    try:run(a,report)
    except Exception as e:report.update(status='ERROR',error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:rc.sha(p) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;rc.write(a.run/'summary.json',report);zpath=a.run.parent/(a.run.name+'_report_'+str(time.time_ns())+'.zip')
        with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED) as z:
            z.write(a.run/'summary.json','summary.json')
            for path in (Path(__file__),Path(ext.__file__),a.extension):z.write(path,'source/'+path.name)
        print(report['status'],'REPORT',zpath,flush=True)
if __name__=='__main__':main()
