"""Read-only integrity and frozen replay of historical NEXUS-012R6."""
import argparse, hashlib, json, time, zipfile, traceback
from pathlib import Path
from types import SimpleNamespace

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read(p): return json.loads(p.read_text(encoding="utf-8"))
def verify(p, expected):
    actual=sha(p) if p.is_file() else None
    return dict(path=str(p),expected=expected,actual=actual,match=actual is not None and actual==expected)
def case_from(r, c):
    def records(xs): return tuple(r.Record(card=r.Card(**x["card"]),claim=x["claim"]) for x in xs)
    return r.Case(id=c["id"],family=c["family"],initial=records(c["initial"]),reserve=records(c["reserve"]),truth=c["truth"],latent=tuple(tuple(x) for x in c["latent"]))
def graph_from(g):
    return dict(g,worlds=[tuple(tuple(e) for e in w) for w in g["worlds"]],edges=[tuple(e) for e in g["edges"]],disputed=[tuple(e) for e in g["disputed"]])
def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def replay(a, report):
    root=Path(__file__).resolve().parent
    old=a.checkpoints/"NEXUS-012R6"
    manifest=read(old/"manifest.json"); summary=read(old/"summary.json")
    report["historical_pass"]=summary.get("pass_all")
    require(not manifest.get("small") and not manifest.get("oracle_worlds"),"Not a production 012R6 run")
    report["sources"]=[verify(root/k,v) for k,v in sorted(manifest["sources"].items())]
    print("SOURCE HASHES",sum(x["match"] for x in report["sources"]),"/",len(report["sources"]),flush=True)
    for x in report["sources"]:
        if not x["match"]: print("SOURCE DIFFERENCE",x["path"],flush=True)
    protected={old/n:summary["output_hashes"][n] for n in ("manifest.json","premise_verifier.pt","calibration.json","exam_1.jsonl","exam_2.jsonl")}
    paths={"core":"NEXUS-007/replay/selected.pt","head":"NEXUS-005R7/frontier_deep/selected.pt","controller":"NEXUS-006/controller.pt","verifier":"NEXUS-008/verifier.pt","evidence":"NEXUS-012R3/candidate.pt"}
    for k,n in paths.items(): protected[a.checkpoints/n]=manifest["checkpoints"][k]
    report["artifacts"]=[verify(p,h) for p,h in protected.items()]
    print("ARTIFACT HASHES",sum(x["match"] for x in report["artifacts"]),"/",len(report["artifacts"]),flush=True)
    require(all(x["match"] for x in report["artifacts"]),"Historical checkpoint or exam artifact missing/changed")
    # Imports use the real local implementation and its original strict checkpoint loader.
    import torch
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load
    d=device_for(a.device); setup(726219,d)
    models,hashes,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    ev=m.r.EvidenceNet().to(d); ev.load_state_dict(load(a.checkpoints/paths["evidence"])["model"])
    net=m.PremiseVerifier().to(d); net.load_state_dict(load(old/"premise_verifier.pt")["model"])
    for model in [ev,net,*models.values()]: model.eval().requires_grad_(False)
    thresholds=read(old/"calibration.json")
    report["parameter_counts"]={k:sum(p.numel() for p in v.parameters()) for k,v in dict(models,evidence=ev,premise=net).items()}
    report["exams"]=[]
    for ix in (1,2):
        originals=[json.loads(line) for line in (old/f"exam_{ix}.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        selected=originals[:a.cases] if a.cases else originals
        require(bool(selected),"Empty exam")
        jobs=[]; cases=[]
        for row in selected:
            g=graph_from(row["graph"]); jobs.append(g)
            for w in row["witnesses"]: jobs.append(dict(g,start=w["pair"][0],goal=w["pair"][1]))
            cases.extend(case_from(m.r,c) for c in row["evidence"])
        with torch.no_grad():
            pp,gg=m.p.solve(models,jobs,d,a.eval_batch,False)
            pri=m.p.public_scores(ev,cases,d)
            rows=[]; world_match=world_total=gold_match=0; prior_error=0.
            for i,oldrow in enumerate(selected):
                off=i*(m.W+1)*8
                pred=pp[off:off+8]; gold=gg[off:off+8]
                wp=[pp[off+8*(j+1):off+8*(j+2)] for j in range(m.W)]
                wg=[gg[off+8*(j+1):off+8*(j+2)] for j in range(m.W)]
                prev=oldrow["preds"]+[x for w in oldrow["witness_predictions"] for x in w]
                new=pred+[x for w in wp for x in w]
                world_match+=sum(x==y for x,y in zip(prev,new)); world_total+=len(prev)
                gold_match+=sum(x==y for x,y in zip(oldrow["gold"]+[x for w in oldrow["witness_gold"] for x in w],gold+[x for w in wg for x in w]))
                n=[x["neural"][0] for x in pri[3*i:3*i+3]]; b=[x["bayes"][0] for x in pri[3*i:3*i+3]]
                prior_error=max(prior_error,*(abs(x-y) for x,y in zip(n,oldrow["neural"])),*(abs(x-y) for x,y in zip(b,oldrow["bayes"])))
                row=dict(oldrow,graph=graph_from(oldrow["graph"]),neural=n,bayes=b,preds=pred,gold=gold,witness_predictions=wp,witness_gold=wg)
                del row["arms"]
                rows.append(row)
            stats,newrows=m.evaluate(rows,net,d,thresholds)
        decision_match=decision_total=0; differences=[]
        for before,after in zip(selected,newrows):
            for mode,arms in before["arms"].items():
                for arm,budgets in arms.items():
                    for budget,x in budgets.items():
                        y=after["arms"].get(mode,{}).get(arm,{}).get(budget)
                        ok=y is not None and all(x[k]==y[k] for k in ("prediction","queries","initial_world","initial_answer"))
                        decision_match+=ok; decision_total+=1
                        if not ok: differences.append(dict(id=before["id"],mode=mode,arm=arm,budget=budget,before=x,after=y))
        result=dict(exam=ix,cases=len(selected),world_prediction_match=world_match,world_total=world_total,gold_match=gold_match,max_prior_absolute_delta=prior_error,decision_match=decision_match,decision_total=decision_total,metrics=stats,differences=differences)
        report["exams"].append(result)
        print("EXAM",ix,"WORLDS",world_match,"/",world_total,"DECISIONS",decision_match,"/",decision_total,flush=True)
    report["artifacts_after"]=[verify(p,h) for p,h in protected.items()]
    report["replay_pass"]=all(x["world_prediction_match"]==x["world_total"]==x["gold_match"] and x["decision_match"]==x["decision_total"] for x in report["exams"]) and all(x["match"] for x in report["artifacts_after"])
    report["source_parity"]=all(x["match"] for x in report["sources"])
    report["status"]="FROZEN_REPLAY_MATCH" if report["replay_pass"] else "FROZEN_REPLAY_DIFFERENCE"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkpoints",type=Path,default=Path("runs"))
    p.add_argument("--run",type=Path,default=Path("runs/NEXUS-012-INTEGRITY"))
    p.add_argument("--device",choices=("cpu","cuda","auto"),default="cpu")
    p.add_argument("--cases",type=int,default=8,help="Cases per historical exam; 0 = all")
    p.add_argument("--eval-batch",type=int,default=16)
    a=p.parse_args()
    if a.cases<0 or a.eval_batch<1: p.error("invalid cases or batch")
    a.run.mkdir(parents=True,exist_ok=False)
    report=dict(stage="NEXUS-012-INTEGRITY",status="BLOCKED",training=False,device=a.device,scope="Historical 012R6 checkpoint and source integrity plus frozen replay, not novel generalization.")
    start=time.perf_counter()
    try: replay(a,report)
    except Exception as e:
        report["error"]=str(e);report["traceback"]=traceback.format_exc(); print(report["traceback"],flush=True)
    report["seconds"]=time.perf_counter()-start
    dst=a.run/"summary.json";dst.write_text(json.dumps(report,indent=2),encoding="utf-8")
    archive=a.run.parent/f"NEXUS-012-INTEGRITY_report_{time.time_ns()}.zip"
    with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED) as z:
        z.write(dst,"summary.json");z.write(Path(__file__),"source/"+Path(__file__).name)
    print(report["status"],"REPORT",archive,flush=True)

if __name__=="__main__": main()
