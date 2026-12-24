"""075R3. Retain the 021R1 scheduling loop and the 015IR3 runtime."""
from __future__ import annotations
import copy, random, re, time
from typing import Any
import nexus075r2_core as parent
from nexus075r2_core import c21, core75r1, bv75r2
import nexus075r3_semantics as sem
import nexus075r3_verify as audit
import nexus012r6 as p12

TRUNK_CATALOG_075R3=tuple(c for c in parent.TRUNK_CATALOG_075R2 if c[0]!="typed_world_073a")+(
    ("revise_binding",("feedback",),"formal_binding"),
    ("verify_witnesses",("witness_window",),"witness_answer"),
)

class Nexus075R3Core(parent.Nexus075R2Core):
    def __init__(self,*args,control=False,**kw):
        super().__init__(*args,**kw)
        self.control=control
        self.verifier=audit.Verifier(self.rt,self.evidence_memory)
        self.premise_net=None

    def _execute_contract(self,name,state,ev,scope_mem,*,revision_round=0,inject_binding_fault=None):
        text=state["raw_text"]
        if name=="verify_witnesses":
            if self.premise_net is None:
                path=self.checkpoints_dir/"NEXUS-012R6/premise_verifier.pt"
                sem.require(p12.file_hash(path)=="d6d69f2f26d45cceb2692d1f224efc69de5efac8708ca4ce86fd259e2f6798b5","012R6 integrity")
                net=p12.PremiseVerifier()
                net.load_state_dict(p12.load(path)["model"])
                self.premise_net=net.to(self.rt.d).eval().requires_grad_(False)
            return p12.trajectory(state["witness_window"],"hybrid",self.premise_net,self.rt.d,4,1.01)
        if name=="advisory_grounder":
            if self.control is True:
                return None
            try:
                doc=sem.ground(self._get_advisory_grounder(),text)
            except (RuntimeError,ValueError,IndexError,OSError) as exc:
                ev["advisory_failure"]=str(exc)
                return None
            if doc and self.control=="remove_coreference":
                doc.edges[:]=[e for e in doc.edges if e.rel!="COREF_OF"]
            ev["edges"]=len(doc.edges) if doc else 0
            return doc
        if name=="semantic_to_formal_bind":
            pw=sem.parts.solve_part_whole_quantitative(text)
            if pw:
                return {"part_whole":pw}
            doc=state["semantic_hypothesis"]
            self.verifier.doc=doc
            ref=sem.source(text,scope_mem)
            self.verifier.reference=ref
            plan=sem.propose(ref,doc)
            rows=plan["rows"]
            if inject_binding_fault=="missing_operation":
                rows.pop()
            elif inject_binding_fault=="incorrect_quantity":
                rows[0]["amount"]+=1
            elif inject_binding_fault=="incomplete_temporal":
                plan["horizon"]=1
            elif inject_binding_fault=="incorrect_entity_binding":
                rows[0]["entity"],rows[1]["entity"]=rows[1]["entity"],rows[0]["entity"]
            ev["binding"]=copy.deepcopy(plan)
            return plan
        if name=="revise_binding":
            last=state["feedback"]
            errors=last["verifier_report"]["diagnostic_errors"]
            ev["diagnostics"]=errors
            return sem.revise(last["faulty_output"]["plan"],errors)
        if name=="formal_world_vm_015g":
            plan=state["formal_binding"]
            return plan if "part_whole" in plan else sem.execute(self.rt,plan)
        return super()._execute_contract(name,state,ev,scope_mem)

    def _commit_verified_to_memory(self,mem,obj,goal,out):
        if goal=="formal_world_answer" and "plan" in out:
            p=out["plan"]
            if p["rows"]:
                if not hasattr(mem,"history"):
                    mem.history=[]
                mem.history.append(copy.deepcopy(dict(turn=p["turn"],premises=p["rows"],slots=p["slots"],
                    initial=out["initial"],intermediate=out["trace"],final=out["final"],
                    questions=p["requests"],prior=p["prior"])))
                mem.verified_premises.extend(r["span"] for r in p["rows"])
                for key,v in out["final"].items():
                    self.evidence_memory.record(mem.scope,f"state:{p['turn']}:{key}",2,f"value={v}")
            else:
                mem.verified_conclusions.append(dict(objective=obj,goal=goal,verified=True))
                return
        super()._commit_verified_to_memory(mem,obj,goal,out)

    def _solve_single_objective(
        self,
        obj: dict[str, str],
        full_prompt: str,
        scope_mem: bv75r2.ScopedCognitiveMemory075R2,
        *,
        mode: str = "neural",
        seed: int = 75201,
        extra_state: dict[str, Any] | None = None,
        inject_binding_fault: str | None = None,
    ) -> dict[str, Any]:
        """Run 021R1 Frozen HRL composition -> Genuine Verification -> Representation-Reconsideration Recovery."""
        obj_text = obj["text"]
        if obj.get("origin")=="resumed_from_memory":
            full_prompt=obj_text
        # Adapt scope_mem for math expression extraction
        tmp_scope = core75r1.ConversationalScopeState(
            scope=scope_mem.scope, last_math_answer=scope_mem.last_math_answer,
            unresolved_objectives=list(scope_mem.unresolved_objectives),
        )
        math_expr, unsup_reason = core75r1._extract_math_expression(obj_text, tmp_scope)
        if unsup_reason is not None:
            return {
                "id": obj["id"], "objective": obj_text,
                "status": "UNSUPPORTED_OPERATION", "answer": None,
                "reason": unsup_reason, "controller_calls": 0, "events": [],
                "recovery_trace": [],
            }

        base_state: dict[str, Any] = {"raw_text": full_prompt, "objective_text": obj_text}
        if extra_state:
            base_state.update({k:v for k,v in extra_state.items() if k in ("witness_window","sources","scope")})
            if "scope" in base_state:
                base_state["scope"]=scope_mem.scope
        if math_expr is not None and (len(sem.sentences(obj_text))>1 or
                set(sem.words(obj_text.lower())) & {"and","or"}):
            math_expr=None
        if math_expr is not None:
            base_state["math_expression"] = math_expr
        if "cartography" in obj_text.lower() or obj_text.strip().lower().startswith("/cartography"):
            base_state["cartography_request"] = True
            base_state.setdefault("cartography_seed", 190191)

        candidate_goals = parent._candidate_goals_075r2(obj_text, full_prompt, base_state)
        candidate_goals.remove("world_state_answer")
        if "witness_window" in base_state:
            candidate_goals=["witness_answer"]
        events: list[dict[str, Any]] = []
        recovery_trace: list[dict[str, Any]] = []
        total_calls = 0
        r = self.rt.r9
        rng = random.Random(seed)

        # Bounded recovery over revision rounds (round 0 = primary representation; round 1 = reconsidered representation!)
        failed: set[str] = set()
        for g_idx, goal in enumerate(candidate_goals):
            for revision_round in range(2):
                state = dict(base_state)
                if revision_round:
                    last=recovery_trace[-1]
                    if not last["verifier_report"].get("diagnostic_errors"):
                        break
                    state["feedback"]=last
                    state["semantic_hypothesis"]=self.verifier.doc
                round_failed = set(failed)
                for cycle in range(6):
                    if goal in state:
                        vrep = self.verifier.verify(obj_text, full_prompt, goal, state[goal], scope_mem)
                        if vrep["verified"]:
                            self._commit_verified_to_memory(scope_mem, obj_text, goal, state[goal])
                            return {
                                "id": obj["id"], "objective": obj_text,
                                "status": "VERIFIED_RESOLVED", "resolved_goal": goal,
                                "answer": state[goal], "verification": vrep,
                                "recovery_trace": recovery_trace,
                                "revision_round": revision_round,
                                "controller_calls": total_calls, "events": events,
                            }

                        # Section C: Verification detected substantive error!
                        # DO NOT blindly blacklist `formal_world_vm_015g` when the input representation was faulty!
                        recovery_trace.append({
                            "revision_round": revision_round,
                            "goal": goal,
                            "faulty_output": state[goal],
                            "verifier_report": vrep,
                            "action": "reconsider_representation" if (goal == "formal_world_answer" and revision_round == 0) else "try_alternate_competence",
                        })
                        if goal == "formal_world_answer" and revision_round == 0:
                            # Break inner loop to re-enter round 1 with reconsidered representation (preserving Formal VM!)
                            break
                        else:
                            for cap_n, _, cap_out in TRUNK_CATALOG_075R3:
                                if cap_out == goal:
                                    failed.add(cap_n)
                            break

                    catalog = list(TRUNK_CATALOG_075R3)
                    if revision_round:
                        catalog=[c for c in catalog if c[0]!="semantic_to_formal_bind"]
                    else:
                        catalog=[c for c in catalog if c[0]!="revise_binding"]
                    rng.shuffle(catalog)
                    ready, ids, target, edges, size = c21.graph(
                        catalog, state, round_failed, goal, seed + 1009 * (g_idx * 20 + revision_round * 7 + cycle)
                    )
                    if not ready:
                        break

                    predictions, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"075r3-{obj['id']}-{revision_round}-{cycle}")
                    total_calls += cc

                    if mode == "neural":
                        choices = [(x["distance"], i) for i, x in enumerate(predictions) if 0 < x["distance"] < r.r7.UNREACH]
                        selected = min(choices)[1] if choices else None
                    else:
                        selected = rng.randrange(len(ready))

                    teacher_dist = {c[0]: r.r7.teacher(edges, ids[c[0]])[r.IDX[target]] for c in ready}
                    ev: dict[str, Any] = {
                        "goal": goal, "revision_round": revision_round, "cycle": cycle,
                        "graph_size": size, "ready": [c[0] for c in ready],
                        "selected": None if selected is None else ready[selected][0],
                        "controller_calls": cc, "teacher_dist_diag": teacher_dist,
                    }
                    events.append(ev)
                    if selected is None:
                        break

                    cap_name, _, out_field = ready[selected]
                    try:
                        state[out_field] = self._execute_contract(
                            cap_name, state, ev, scope_mem,
                            revision_round=revision_round,
                            inject_binding_fault=inject_binding_fault,
                        )
                        ev["produced"] = out_field
                    except (c21.Blocked,ValueError,KeyError,IndexError) as exc:
                        round_failed.add(cap_name)
                        ev["blocked"] = str(exc)
                        if "UNSUPPORTED_EXPRESSION" in str(exc):
                            return {
                                "id": obj["id"], "objective": obj_text,
                                "status": "UNSUPPORTED_OPERATION", "answer": None,
                                "reason": str(exc), "recovery_trace": recovery_trace,
                                "controller_calls": total_calls, "events": events,
                            }
                # Only retry revision_round=1 when round 0 actually executed `formal_world_answer` and failed verification
                if not (goal == "formal_world_answer" and revision_round == 0 and recovery_trace and recovery_trace[-1]["goal"] == "formal_world_answer"):
                    break

        return {
            "id": obj["id"], "objective": obj_text,
            "status": "MISSING_EVIDENCE" if any(x["verifier_report"].get("missing_or_unsupported") for x in recovery_trace) else "UNRESOLVED",
            "answer": None,
            "reason": recovery_trace[-1]["verifier_report"]["reason"] if recovery_trace else next((e["blocked"] for e in events if e.get("blocked") and e["selected"]=="semantic_to_formal_bind"),"No verified capability."),
            "recovery_trace": recovery_trace,
            "controller_calls": total_calls, "events": events,
        }

    def handle_turn(
        self,
        prompt: str,
        *,
        scope: str | None = None,
        mode: str = "neural",
        extra_state: dict[str, Any] | None = None,
        inject_binding_fault: str | None = None,
    ) -> dict[str, Any]:
        """Single unified interactive entry point (Section F) preserving objectives & scoped memory."""
        t0 = time.perf_counter()
        scope_mem = self.get_scope_mem(scope)
        tmp_scope = core75r1.ConversationalScopeState(
            scope=scope_mem.scope, last_math_answer=scope_mem.last_math_answer,
            unresolved_objectives=list(scope_mem.unresolved_objectives),
        )
        objectives = core75r1._extract_objectives_075r1(prompt, tmp_scope)
        if prompt.count("?")>1 and len(objectives)<prompt.count("?"):
            objectives=[{"id":"OBJ_1","text":prompt,"origin":"multi_request"}]
        if any(o["origin"]=="resumed_from_memory" for o in objectives) and prompt.endswith("?") and "remaining" in prompt.lower():
            objectives=[{"id":"OBJ_1","text":prompt,"origin":"current"}]

        results: list[dict[str, Any]] = []
        total_calls = 0
        for idx, obj in enumerate(objectives):
            res = self._solve_single_objective(
                obj, prompt, scope_mem, mode=mode,
                seed=self.seed + len(scope_mem.turns) * 997 + idx * 37,
                extra_state=extra_state,
                inject_binding_fault=inject_binding_fault,
            )
            results.append(res)
            total_calls += int(res["controller_calls"])

        resolved_n = sum(1 for r in results if r["status"] == "VERIFIED_RESOLVED")
        # Section E: Retain prior unresolved objectives across turns unless resolved or superseded!
        newly_unresolved = [r["objective"] for r in results if r["status"] != "VERIFIED_RESOLVED"]
        if any(o["origin"]=="resumed_from_memory" for o in objectives):
            scope_mem.unresolved_objectives = newly_unresolved
        else:
            for u in newly_unresolved:
                if u not in scope_mem.unresolved_objectives:
                    scope_mem.unresolved_objectives.append(u)

        if results and resolved_n == len(results):
            overall = "VERIFIED_RESOLVED"
        elif resolved_n > 0:
            overall = "PARTIALLY_RESOLVED"
        elif any(r["status"] == "UNSUPPORTED_OPERATION" for r in results):
            overall = "UNSUPPORTED_OPERATION"
        else:
            overall = "UNRESOLVED"

        report = {
            "version": "NEXUS-075R3",
            "scope": scope_mem.scope,
            "mode": mode,
            "overall_status": overall,
            "resolved_count": resolved_n,
            "total_objectives": len(results),
            "objectives": results,
            "retained_unresolved_in_scope": list(scope_mem.unresolved_objectives),
            "verified_entity_memory": dict(scope_mem.verified_entity_values),
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }
        report["history"]=copy.deepcopy(getattr(scope_mem,"history",[]))
        scope_mem.turns.append({"prompt": prompt, "overall_status": overall, "resolved": resolved_n, "total": len(results)})
        self.last_turn_report = report
        return report
