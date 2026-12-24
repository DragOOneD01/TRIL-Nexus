"""NEXUS-014E: real A1 source-based written English learning and internal exam.
Preserves 011/012R6. Reuses R2 semantic encoder and historical replay. No new
parameters. Not a CEFR certificate; HLR is not claimed to parse arbitrary English.
"""
import argparse, collections, copy, hashlib, json, random, re, time, traceback, zipfile
from pathlib import Path
import nexus014br2a as audit
import nexus014br2d as diag
import nexus014br3 as br3

SEED=140501
PROMPT="a grammatically correct English sentence"
SPLITS=("train","dev","exam","transfer")
def require(ok,msg):
    if not ok: raise ValueError(msg)
def norm(s):return audit.norm(s)
def split_groups(groups, seed, transfer=True):
    groups=sorted(set(groups));random.Random(seed).shuffle(groups)
    n=len(groups);require(n>=10,"too few distinct curriculum groups")
    k=max(1,n//7);out={}
    for i,g in enumerate(groups):
        out[g]="transfer" if transfer and i<k else "exam" if i<(2*k if transfer else k) else "dev" if i<(3*k if transfer else 2*k) else "train"
    return out
def question(id,skill,query,options,target,group,split,seed):
    require(len(options)==len(set(map(norm,options))) and target in options,"invalid options")
    options=list(options);random.Random(seed+int(hashlib.sha256(id.encode()).hexdigest()[:12],16)).shuffle(options)
    return dict(id=id,skill=skill,query=query,options=options,label=options.index(target),group=group,split=split)
def curriculum(records,valid,protected=()):
    protected=set(protected);lex=[];gram=[];seen=set();skips=collections.Counter()
    for rows in records.values():
        for r in rows:
            if r["level"]!="A1":continue
            d=r["data"];rid=r["id"]
            if r["kind"] in ("vocabulary","confused"):
                w=norm(d.get("word",""));ex=d.get("example","").strip();meaning=d.get("meaning","").strip()
                if not re.fullmatch(r"[a-z]+(?:'[a-z]+)?",w) or not meaning or not ex:skips["lex_missing_or_multiword"]+=1;continue
                matches=list(re.finditer(r"(?<![\w'])"+re.escape(w)+r"(?![\w'])",norm(ex)))
                if len(matches)!=1:skips["lex_target_not_unique_exact"]+=1;continue
                m=matches[0];exmask=norm(ex)[:m.start()]+" [blank] "+norm(ex)[m.end():]
                if not all(valid(t) for t in (w,meaning,exmask)) or any(norm(t) in protected for t in (meaning,ex,exmask)):skips["lex_native_limit_or_historical_overlap"]+=1;continue
                key=("lex",w,norm(exmask))
                if key in seen:skips["duplicate"]+=1;continue
                seen.add(key);lex.append(dict(id=rid,word=w,meaning=meaning,example=ex,query=exmask,pos=audit.pos_family(d.get("part_of_speech",""))))
            elif r["kind"]=="grammar":
                right=d.get("right","").strip();wrong=d.get("wrong","").strip();why=d.get("why","").strip()
                key=("grammar",*sorted((norm(right),norm(wrong))))
                if not right or not wrong or norm(right)==norm(wrong) or not all(valid(t) for t in (right,wrong,PROMPT)) or any(norm(t) in protected for t in (right,wrong,why)):skips["grammar_invalid_or_historical_overlap"]+=1;continue
                if key in seen:skips["duplicate"]+=1;continue
                seen.add(key);group=norm(d.get("topic",""))+"|"+norm(d.get("lesson",""));gram.append(dict(id=rid,right=right,wrong=wrong,why=why,group=group))
    ls=split_groups([r["word"] for r in lex],SEED);gs=split_groups([r["group"] for r in gram],SEED+1,False)
    bypos=collections.defaultdict(set)
    for r in lex:bypos[r["pos"]].add(r["word"])
    data={s:[] for s in SPLITS};study=[];raw_split=collections.Counter()
    for r in lex:
        w=r["word"];sp=ls[w];raw_split[sp]+=1
        # Distractors are from the same split and POS; transfer words are
        # never explicit training targets or options. Incidental text may overlap.
        others=sorted(x for x in bypos[r["pos"]] if x!=w and ls[x]==sp)
        if len(others)<3:skips["lex_insufficient_same_pos_options"]+=1;continue
        rng=random.Random(SEED+int(hashlib.sha256(r["id"].encode()).hexdigest()[:12],16));opts=[w,*rng.sample(others,3)]
        data[sp].append(question(r["id"]+":cloze","cloze",r["query"],opts,w,w,sp,SEED))
        # Explicit study definitions for studied exam/dev vocabulary. Their
        # usage sentences remain entirely held out. Transfer is never studied.
        if sp!="transfer":
            study.append(question(r["id"]+":definition","definition",r["meaning"],opts,w,w,"train",SEED+2))
    for r in gram:
        sp=gs[r["group"]];opts=[r["right"],r["wrong"]]
        data[sp].append(question(r["id"]+":grammar","grammar",PROMPT,opts,r["right"],r["group"],sp,SEED))
        if sp=="train" and r["why"] and valid(r["why"]):
            study.append(question(r["id"]+":explanation","grammar_explanation",r["why"],opts,r["right"],r["group"],"train",SEED+3))
    # Remove cross-split duplicate evaluation text. Shared instructions
    # and shared word choices are intentional; shared usage sentences are not.
    ownership=collections.defaultdict(set)
    for sp in ("dev","exam","transfer"):
        for q in data[sp]:
            for t in ([q["query"]] if q["skill"]=="cloze" else q["options"]):ownership[norm(t)].add(sp)
    for sp in ("dev","exam","transfer"):
        before=len(data[sp])
        data[sp]=[q for q in data[sp] if all(len(ownership[norm(t)])==1 for t in ([q["query"]] if q["skill"]=="cloze" else q["options"]))]
        skips["cross_split_eval_text_overlap"]+=before-len(data[sp])
    # No held-out sentence or cloze text may occur in training inputs,
    # including explanatory text, definitions and grammar options.
    held=set()
    for sp in ("dev","exam","transfer"):
        for q in data[sp]:
            held.add(norm(q["query"])) if q["skill"]=="cloze" else held.update(map(norm,q["options"]))
    def clean(q):
        return not any(norm(t) in held for t in [q["query"],*q["options"]])
    original=len(data["train"])+len(study)
    data["train"]=[q for q in data["train"]+study if clean(q)]
    skips["train_heldout_text_overlap"]=original-len(data["train"])
    # Remove duplicate study/validation questions and contradictory answer
    # keys with identical query and candidate set, without favoring any label.
    def dedup(rows):
        by=collections.defaultdict(list)
        for q in rows:by[(q["skill"],norm(q["query"]),tuple(sorted(map(norm,q["options"]))))].append(q)
        out=[]
        for rr in by.values():
            if len({norm(q["options"][q["label"]]) for q in rr})>1:skips["conflicting_question"]+=len(rr);continue
            out.append(rr[0]);skips["duplicate_question"]+=len(rr)-1
        return out
    data={s:dedup(v) for s,v in data.items()}
    for sp in ("train","dev","exam"):
        require(all(sum(q["skill"]==k for q in data[sp])>=4 for k in ("cloze","grammar")),f"insufficient eligible {sp} vocabulary/grammar")
    require(len(data["transfer"])>=4,"insufficient unseen-word transfer questions")
    return data,dict(skips),dict(raw_split)
def scores(model,r1,rows,device,torch):
    # Reuse the existing native 96D semantic representation; no extra head.
    width=len(rows[0]["options"]);require(all(len(q["options"])==width for q in rows),"mixed options")
    ts=br3.pack(r1,[t for q in rows for t in [q["query"],*q["options"]]],device)
    _,v=br3.vectors(model,ts);v=torch.nn.functional.normalize(v,dim=-1).reshape(len(rows),width+1,-1)
    return (v[:,0:1]*v[:,1:]).sum(-1)*10
def batches(rows,n,rng=None):
    by=collections.defaultdict(list)
    for q in rows:by[q["skill"]].append(q)
    out=[]
    for rr in by.values():
        rr=list(rr)
        if rng:rng.shuffle(rr)
        out.extend(rr[i:i+n] for i in range(0,len(rr),n))
    if rng:rng.shuffle(out)
    return out
def evaluate(model,r1,rows,device,torch):
    model.eval();by=collections.defaultdict(list);details=[]
    with torch.no_grad():
        for chunk in batches(rows,16):
            vals=scores(model,r1,chunk,device,torch);pred=vals.argmax(-1).cpu().tolist()
            for q,p,v in zip(chunk,pred,vals.cpu().tolist()):
                ok=p==q["label"];by[q["skill"]].append(ok);details.append(dict(id=q["id"],skill=q["skill"],correct=ok,pred=p,expected=q["label"],scores=v))
    return dict(metrics={k:dict(correct=sum(v),total=len(v),accuracy=sum(v)/len(v)) for k,v in by.items()},details=details)
def rank(metrics):
    v=[x["accuracy"] for x in metrics.values()];return (min(v),sum(v)/len(v))
def run(a,report):
    import torch
    import nexus014a as academy
    from nexus.learning import setup,device_for
    F=torch.nn.functional;d=device_for(a.device);setup(SEED,d,threads=2);r1=academy.r1
    hashes={n:audit.digest(a.baseline/n) for n in audit.EXPECTED};require(hashes==audit.EXPECTED,"BR1 source hash mismatch")
    old=json.loads((a.previous/"summary.json").read_text(encoding="utf-8-sig"))
    require(old["stage"]=="NEXUS-014D" and old["protected_unchanged"] and old["core_updates"]==0,"014D provenance mismatch")
    report["controlled_cognition_previous"]={k:{x:y for x,y in old[k].items() if x not in ("records","trace")} for k in ("cognitive_exam","document_exam")}
    for p,h in old["protected_after"].items():require(Path(p).is_file() and audit.digest(Path(p))==h,"protected 011/012 file changed: "+p)
    r1src=academy.Archive(a.reports,"NEXUS-013DAR1",a.r1_report);r2src=academy.Archive(a.reports,"NEXUS-013DAR2",a.r2_report)
    f=r1src.obj("curriculum.json");natural=r2src.obj("curriculum.json");mem=r2src.obj("anchor_labels.json")["words"]
    teacher=academy.cart.encode_model(r2src.checkpoint("direct_candidate.pt")["state"],d);teacher.eval().requires_grad_(False);digest=diag.model_digest(teacher)
    model=copy.deepcopy(teacher);history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{"r2_wordnet_memory":(natural[sp],mem),"r2_wordnet_no_memory":(natural[sp],{})} for sp in ("train","dev","exam")}
    history["exam"]["r1_wordnet_no_memory"]=(f["wordnet"]["exam"],{})
    protected={norm(r["gloss"]) for sp in ("dev","exam") for rows,_ in history[sp].values() for r in rows}
    records=json.loads((a.baseline/"teaching_records.json").read_text(encoding="utf-8-sig"))
    data,skips,raw=curriculum(records,lambda t:0<len(r1.tokenize(t))<=r1.TOKENS,protected)
    report["curriculum"]={sp:dict(collections.Counter(q["skill"] for q in rr)) for sp,rr in data.items()};report["exclusions"]=skips;report["lexical_group_counts"]=raw
    (a.run/"exam_local.json").write_text(json.dumps({s:data[s] for s in ("dev","exam","transfer")},ensure_ascii=False,indent=2),encoding="utf-8")
    (a.run/"train_local.json").write_text(json.dumps(data["train"],ensure_ascii=False,indent=2),encoding="utf-8")
    print("CURRICULUM",report["curriculum"],flush=True)
    blocked=protected|{norm(t) for sp in ("dev","exam","transfer") for q in data[sp] for t in ([q["query"]] if q["skill"]=="cloze" else q["options"])}
    replay={k:([r for r in rows if norm(r["gloss"]) not in blocked],m) for k,(rows,m) in history["train"].items()}
    require(all(rr for rr,_ in replay.values()),"historical replay exhausted")
    devbase=br3.history_eval(teacher,r1,history["dev"],d);hist_exam_base=br3.history_eval(teacher,r1,history["exam"],d)
    initial=evaluate(teacher,r1,data["dev"],d,torch);best=br3.snapshot(model);best_rank=rank(initial["metrics"]);best_round=0
    report["dev_initial"]=initial["metrics"];report["education"]=[];rng=random.Random(SEED)
    for n,p in model.named_parameters():p.requires_grad_(n.startswith(("position.","local.","context.","attn.","head.0.","head.2.")))
    params=[p for p in model.parameters() if p.requires_grad];require(params,"no existing trainable layers")
    opt=torch.optim.AdamW(params,lr=a.lr,weight_decay=.001,foreach=False);updates=0;streak=0
    for epoch in range(1,a.rounds+1):
        # Error-focused ordering, one exposure per unique question per round.
        train_eval=evaluate(model,r1,data["train"],d,torch);wrong={q["id"] for q in train_eval["details"] if not q["correct"]}
        groups=batches(data["train"],a.batch,rng);groups.sort(key=lambda rr:-sum(q["id"] in wrong for q in rr)/len(rr))
        total_loss=0.
        for chunk in groups:
            model.train();opt.zero_grad(set_to_none=True);logits=scores(model,r1,chunk,d,torch);y=torch.tensor([q["label"] for q in chunk],device=d);loss=F.cross_entropy(logits,y)
            # Replay rotates through original competence suites, using only
            # historical training rows. Teacher outputs remain frozen.
            k=list(replay)[updates%len(replay)];rr,memory=replay[k];rt=r1.tensorize(rng.sample(rr,min(16,len(rr))),d,memory)
            with torch.no_grad():tl,tv=br3.vectors(teacher,rt)
            ml,mv=br3.vectors(model,rt);loss=loss+F.cross_entropy(ml,rt[-1])+2*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction="batchmean")*4+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
            require(bool(torch.isfinite(loss)),"nonfinite loss");loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1;total_loss+=float(loss.detach())
        dev=evaluate(model,r1,data["dev"],d,torch);ret=br3.history_compare(history["dev"],devbase,br3.history_eval(model,r1,history["dev"],d));safe=br3.safe_history(ret);r=rank(dev["metrics"])
        if safe and r>best_rank:best=br3.snapshot(model);best_rank=r;best_round=epoch
        streak=streak+1 if safe and r[0]>=a.mastery else 0
        row=dict(round=epoch,updates=updates,mean_loss=total_loss/len(groups),dev=dev["metrics"],retention=ret,retention_ok=safe,selected_round=best_round,mastery_streak=streak);report["education"].append(row);print("ROUND",epoch,"DEV",dev["metrics"],"RETENTION",safe,"SELECTED",best_round,flush=True)
        if streak>=2:break
        if epoch-best_round>=3:
            report["stop_reason"]="no safe validation improvement in three rounds";break
        if not safe:
            # Transactional rollback to the latest safe selected state.
            model.load_state_dict(best);opt=torch.optim.AdamW(params,lr=a.lr*.5,weight_decay=.001,foreach=False)
    model.load_state_dict(best);model.eval().requires_grad_(False)
    # Exam first evaluated after model selection. No exam-guided retry.
    report["exam"]={sp:{tag:evaluate(m,r1,data[sp],d,torch) for tag,m in (("R2",teacher),("candidate",model))} for sp in ("exam","transfer")}
    ret=br3.history_compare(history["exam"],hist_exam_base,br3.history_eval(model,r1,history["exam"],d));report["historical_retention"]=ret
    report["selected_round"]=best_round;report["updates"]=updates;report["parameters_new"]=0;report["trainable_parameters"]=sum(p.numel() for p in params)
    report["mastery"]={sp:all(v["accuracy"]>=a.mastery for v in x["candidate"]["metrics"].values()) for sp,x in report["exam"].items()}
    report["integrity"]=diag.model_digest(teacher)==digest and all(audit.digest(a.baseline/n)==h for n,h in hashes.items()) and all(audit.digest(Path(p))==h for p,h in old["protected_after"].items()) and all(audit.digest(Path(p))==h for p,h in {**r1src.inputs,**r2src.inputs}.items())
    require(report["integrity"],"protected state modified")
    if best_round and br3.safe_history(ret):
        torch.save(dict(state=br3.snapshot(model),parent_sha256=digest,stage="NEXUS-014E",selected_round=best_round,promoted=False),a.run/"candidate.pt")
    report["status"]="EXAM_EXECUTED" if br3.safe_history(ret) else "RETENTION_FAILED_NO_CANDIDATE"
    report["promoted"]=False
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--baseline",type=Path,default=Path("runs/NEXUS-014BR1"));p.add_argument("--previous",type=Path,default=Path("runs/NEXUS-014D"));p.add_argument("--reports",type=Path,default=Path("runs"));p.add_argument("--r1-report",type=Path);p.add_argument("--r2-report",type=Path);p.add_argument("--run",type=Path,default=Path("runs/NEXUS-014E"));p.add_argument("--device",choices=("cpu","cuda","auto"),default="cpu");p.add_argument("--rounds",type=int,default=8);p.add_argument("--batch",type=int,default=16);p.add_argument("--lr",type=float,default=.00015);p.add_argument("--mastery",type=float,default=.9);a=p.parse_args()
    require(1<=a.rounds<=24 and 4<=a.batch<=32 and 0<a.lr<=.001 and .8<=a.mastery<=1,"invalid budget")
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage="NEXUS-014E",status="BLOCKED",limitations=["Internal A1 written source-alignment exam, not CEFR certification. No listening, speaking, free writing or comprehensive reading.","Cloze distractors share POS but may admit more than one plausible answer; source key is not absolute linguistic gold.","Studied-word exam uses held-out usage sentences, transfer withholds words from this new training only. Prior R2 exposure is unknown.","Grammar groups held out by source topic and lesson; related constructions may overlap.","HLR results are prior controlled-domain results, not fresh A1 linguistic reasoning. 011 and 012R6 remain unchanged.","Existing semantic vectors are reused for ranking; no claim of causal neural cartography or general parser integration."])
    try:run(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report["traceback"],flush=True)
    finally:
        report["seconds"]=time.perf_counter()-t;(a.run/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
        archive=a.run.parent/f"NEXUS-014E_report_{time.time_ns()}.zip"
        with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:z.write(a.run/"summary.json","summary.json");z.write(Path(__file__),"source/nexus014e.py")
        print(report["status"],"REPORT",archive,flush=True)
if __name__=="__main__":main()
