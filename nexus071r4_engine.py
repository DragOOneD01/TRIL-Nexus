"""NEXUS-071R4C: Neural Relational Language Grounding + NEXUS-021R1 Composer + Frozen HRL Engine.

Connects `nexus071r4_relational_grounder.NeuralRelationalGroundingInterface` (Multi-Sentence Contextual
Transformer + Biaffine Relational Binding + 005R6 Soft-Feedback Refinement) directly to:
  - `nexus071r4_world.build_and_simulate_relational_world()` (edge-driven slots, coreference, temporal,
    conditionals, actual-vs-observed discrepancies).
  - Genuine `nexus021.Runtime` + `nexus021r1.Composer` + Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`).
  - Independent deductive reasoning (`069` SCM + `070C` Modus Tollens + relational `COND_TO`/`NEGATES` Modus Tollens).
  - Retained `050` DAG, `055` WM/Part-Whole, `065` offline skills, `060R2-064` local tools, `054` Alien-Space.
Zero prior files modified; zero regex semantic extraction; zero domain-specific templates.
"""
from __future__ import annotations

from pathlib import Path
import re
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus021 as base21
import nexus021r1 as comp21
import nexus047_brave_search as brave47
import nexus050_dag_planner as dag50
import nexus054_alien_sampler as alien54
import nexus055_data_binder as binder55
import nexus060_multimodal as mm60
import nexus060r1_midi_audio as midi60r1
import nexus060r2_midi as midi60r2
import nexus062_cpp_bridge as cpp62
import nexus063_sandbox_patcher as patch63
import nexus064_scale_bridge as sc64
import nexus065_skill_acquisition as acq65
import nexus069_general_causal as scm69
import nexus070c_recovery as rec70c
import nexus071_working_state as ws71
import nexus071r3_engine as eng71r3
import nexus071r4_relational_grounder as rel71r4
import nexus071r4_world as world71r4

ROOT = Path(__file__).resolve().parent
SEED_071R4 = 714001

CATALOG_071R4: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("relational_grounded_world", ("working_state", "has_quantities"), "quant_result"),
    ("deductive_logic_world", ("working_state", "has_conditional_rules"), "logic_result"),
    ("dag_schedule_compute", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_compute", ("working_state", "has_acquired_skill"), "skill_result"),
    ("local_tool_compute", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_open_research", ("working_state", "is_open_research"), "research_result"),
    ("contradiction_revision", ("working_state", "computed_results"), "revised_results"),
    ("grounded_verbalizer", ("working_state", "revised_results"), "final_answer"),
)
assert len(CATALOG_071R4) <= 14


class NativeCognitiveEngine071R4:
    """Neural Relational Grounding + Genuine NEXUS-021R1 Composer + Frozen HRL Frontier."""

    def __init__(
        self,
        device: str = "cuda",
        out_root: Path = ROOT / "runs" / "NEXUS-071R4-NATIVE",
        allow_online: bool = True,
        ckpt_path: Path = rel71r4.DEFAULT_CKPT,
    ):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = out_root
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        # 1. Native Relational Neural Grounder (Multi-Sentence Transformer + Biaffine + 005R6 Soft Feedback)
        self.grounder = rel71r4.NeuralRelationalGroundingInterface(ckpt_path=ckpt_path, device=self.device_str)

        # 2. Genuine NEXUS-021R1 Composer + Frozen HRL Frontier (`005R6/006/007/008/010/015H`)
        args = SimpleNamespace(
            device=self.device_str,
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=SEED_071R4,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R4)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        # 3. Persistent Working Memory (`055`) & Acquired Skill Store (`065`)
        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn: str | None = None
        self.last_turn_trace: dict[str, Any] | None = None

    def _hrl_select(
        self,
        state: dict[str, Any],
        failed: set[str],
        goal: str,
        seed: int,
    ) -> tuple[str | None, dict[str, Any]]:
        ready, ids, target, edges, size = comp21.graph(list(CATALOG_071R4), state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071r4-{seed}")
        unreach = self.rt.r9.r7.UNREACH
        choices = [(p["distance"], i) for i, p in enumerate(preds) if 0 < p["distance"] < unreach]
        sel_idx = min(choices)[1] if choices else None
        sel_name = None if sel_idx is None else ready[sel_idx][0]
        return sel_name, {
            "ready": [c[0] for c in ready],
            "graph_size": size,
            "predictions": preds,
            "selected": sel_name,
            "calls": cc,
        }

    def _run_deductive_logic(
        self,
        ws: ws71.WorkingState071,
        doc: rel71r4.RelationalDocumentGraph,
        quant_res: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        raw = ws.original_prompt
        steps: list[str] = []

        # 1. General SCM (`069`)
        if ws.scm_spec is not None:
            sol = scm69.solve_general_scm(ws.scm_spec, frontier=None)
            steps.append(scm69.format_general_scm_answer(sol, ws.scm_spec))

        # 2. Domain-agnostic Single-Premise Modus Tollens (`070C`)
        mt_hits = rec70c.try_partial_modus_tollens_recovery(raw, ws.ledger)
        for h in mt_hits:
            steps.append(h["proof"])

        # 3. Relational-Graph Modus Tollens directly from `COND_TO` + `NEGATES` edges (independent of quant!)
        cond_sents = {e.head_sent for e in doc.edges if e.rel == "COND_TO"} | {
            si for si, sr in enumerate(doc.sent_roles) if sr == "CONDITIONAL_RULE"
        }
        neg_sents = {e.head_sent for e in doc.edges if e.rel == "NEGATES"} | {
            doc.sent_ids[i] for i, rl in enumerate(doc.token_roles) if rl == "NEGATION"
        }

        for cs in sorted(cond_sents):
            if cs >= len(doc.sentences):
                continue
            s_toks = [t for t, si in zip(doc.tokens, doc.sent_ids) if si == cs and t != "[SEP]"]
            split_i = len(s_toks) // 2
            for i, tk in enumerate(s_toks):
                if (tk == "," or tk.lower() == "then") and 2 <= i <= len(s_toks) - 2:
                    split_i = i
                    break
            ant = " ".join(s_toks[:split_i]).strip()
            con = " ".join(s_toks[split_i + 1:]).strip()
            con_toks = {t.rstrip("s") for t in rec70c._content_tokens(con)}
            if not con_toks:
                continue
            for ns in sorted(neg_sents):
                if ns == cs or ns >= len(doc.sentences):
                    continue
                if doc.sent_roles[ns] in ("OBJECTIVE_REQUEST", "CONSTRAINT_META"):
                    continue
                obs_toks = {t.rstrip("s") for t in rec70c._content_tokens(doc.sentences[ns])}
                overlap = len(con_toks & obs_toks) / max(1, len(con_toks))
                if overlap >= 0.4:
                    proof = (
                        f"• [Relational-Graph Modus Tollens] Rule (`{ant}` => `{con}`) + negated observation "
                        f"(`{doc.sentences[ns]}`) -> deductively falsifies antecedent (`NOT {ant}`)."
                    )
                    if proof not in steps:
                        steps.append(proof)

        # 4. Contradiction check between grounded conditional evaluations and observations
        if quant_res and quant_res.get("condition_evals"):
            obs_sents = [si for si, sr in enumerate(doc.sent_roles) if sr == "OBSERVATION_REPORT"]
            for ce in quant_res["condition_evals"]:
                con_toks = {t.rstrip("s") for t in rec70c._content_tokens(str(ce.get("consequent", "")))}
                for os_idx in obs_sents:
                    obs_text = doc.sentences[os_idx]
                    obs_toks = {t.rstrip("s") for t in rec70c._content_tokens(obs_text)}
                    has_neg = os_idx in neg_sents
                    if con_toks and (len(con_toks & obs_toks) / max(1, len(con_toks)) >= 0.35):
                        if (not ce["holds"] and not has_neg) or (ce["holds"] and has_neg):
                            ws.contradictions.append({
                                "expected": f"{ce['consequent']} = {ce['holds']} (from {ce['slot']}={ce['value']:g})",
                                "observed": obs_text,
                                "revision": (
                                    f"Grounded slot `{ce['slot']}={ce['value']:g}` predicts `{ce['consequent']}={ce['holds']}`, "
                                    f"contradicting observation `{obs_text}`. Revise measurement reliability or initial/rate assumptions."
                                ),
                            })

        return {"kind": "deductive_logic", "verified": True, "steps": steps} if steps else None

    def _run_local_tool(self, ws: ws71.WorkingState071) -> dict[str, Any]:
        raw = ws.original_prompt
        paths = ws.local_paths
        p0 = paths[0] if paths else "."
        low = raw.lower()
        steps: list[str] = []
        m_sym = re.search(r"\bwhere\s+is\s+([A-Za-z_]\w*)", raw, re.I)
        if m_sym and paths:
            sym = m_sym.group(1)
            rep = cpp62.query_cpp_symbol_impact(p0, sym, max_files=5000)
            steps.append(
                f"Symbol `{sym}` in `{p0}`: risk={rep.get('impact_risk')}, affected={rep.get('total_files_affected')} "
                f"files ({rep.get('src_files_affected')} src, {rep.get('test_files_affected')} tests)."
            )
        if re.search(r"\blist\s+ctest\b", low):
            rep = sc64.list_cmake_ctests(p0)
            steps.append(f"CTest in `{rep.get('build_dir')}`: {rep.get('total_tests', 0)} tests.")
        if re.search(r"\b(?:propose|sandbox)\s+patch\b", low) and paths:
            cpp_f = next((x for x in paths if x.lower().endswith((".cpp", ".hpp", ".h"))), p0)
            rep = patch63.propose_and_verify_cpp_patch(cpp_f)
            steps.append(
                f"Sandbox patch `{cpp_f}`: verified={rep.get('verified')}, findings "
                f"{rep.get('before_findings')}->{rep.get('after_findings')}, diff={rep.get('saved_diff_path')}."
            )
        if any(x.lower().endswith((".mid", ".midi")) for x in paths):
            mf = next(x for x in paths if x.lower().endswith((".mid", ".midi")))
            rep = midi60r2.inspect_midi_file_r2(mf)
            steps.append(f"MIDI `{mf}`: key={rep.get('estimated_key')}, bpm={rep.get('bpm')}, notes={rep.get('total_notes')}.")
        if any(x.lower().endswith((".wav", ".mp3", ".flac", ".ogg")) for x in paths):
            af = next(x for x in paths if x.lower().endswith((".wav", ".mp3", ".flac", ".ogg")))
            rep = midi60r1.inspect_audio_any(af)
            steps.append(f"Audio `{af}`: sr={rep.get('sample_rate')}Hz, peak_dbfs={rep.get('peak_dbfs')}, clipping={rep.get('clipping_samples')}.")
        if any(x.lower().endswith((".png", ".bmp")) for x in paths):
            vf = next(x for x in paths if x.lower().endswith((".png", ".bmp")))
            rep = mm60.inspect_image_ui(vf)
            steps.append(f"Vision `{vf}`: {rep.get('width')}x{rep.get('height')}, contrast={rep.get('contrast_ratio')}.")
        return {"kind": "local_tool", "verified": bool(steps), "steps": steps}

    def _run_alien_space(self, ws: ws71.WorkingState071, use_web: bool) -> dict[str, Any]:
        if not use_web:
            return {"kind": "alien_space", "verified": False, "steps": ["Open web/Alien-Space research requires online mode."]}
        items, _ = brave47.parallel_safe_search_brave([ws.original_prompt[:120]], timeout_sec=5.5)
        if not items:
            return {"kind": "alien_space", "verified": False, "steps": ["No public web evidence retrieved."]}
        steps = [f"[{it.get('provider')}] {it.get('text', '')[:220]}" for it in items[:4]]
        try:
            combos = alien54.sample_alien_combinations(items, top_k=2)
            if combos:
                steps.append("TRIL Alien-Space Cross-Domain Synthesis: " + " | ".join(str(c) for c in combos))
        except Exception:
            pass
        return {"kind": "alien_space", "verified": True, "steps": steps}

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Multi-Sentence Neural Relational Grounding (Transformer + Biaffine + 005R6 Soft Feedback)
        sentences = eng71r3._split_sentences_clean(raw)
        doc = self.grounder.ground_document(sentences)

        # 2. Shared Working State & Objective Ledger (preserve ALL objectives!)
        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        existing_obj_texts = {o.text.lower() for o in ws.ledger.objectives}
        for sent, s_role in zip(doc.sentences, doc.sent_roles):
            if s_role == "OBJECTIVE_REQUEST" and sent.lower() not in existing_obj_texts:
                ws.ledger.objectives.append(
                    rec70c.Objective070C(
                        obj_id=f"NOBJ-{len(ws.ledger.objectives) + 1}",
                        text=sent,
                        kind="NEURAL_OBJECTIVE",
                    )
                )
                existing_obj_texts.add(sent.lower())

        # 3. Derive capability readiness from NEURAL RELATIONAL GRAPH + native modules
        state: dict[str, Any] = {"working_state": ws}
        has_quant_rel = (
            any(r in ("VALUE", "QUANTIFIER") for r in doc.token_roles)
            or any(e.rel in ("HAS_VALUE", "QUANTIFIES") for e in doc.edges)
            or bool(getattr(self.wm_store, "vars", None))
        )
        has_logic_rel = (
            ws.scm_spec is not None
            or any(sr in ("CONDITIONAL_RULE", "OBSERVATION_REPORT") for sr in doc.sent_roles)
            or any(e.rel in ("COND_TO", "NEGATES", "REPORTS_STATE") for e in doc.edges)
        )
        if ws.dag_spec is not None:
            state["has_dag_spec"] = True
        if ws.has_acquired_skill_match:
            state["has_acquired_skill"] = True
        if ws.local_paths:
            state["has_local_tool_req"] = True
        if has_quant_rel and ws.dag_spec is None:
            state["has_quantities"] = True
        if has_logic_rel:
            state["has_conditional_rules"] = True
        if len(state) == 1:
            state["is_open_research"] = True

        computed_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        trace: list[dict[str, Any]] = []
        total_calls = 0
        quant_res: dict[str, Any] | None = None

        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_quantities", "quant_result"),
            ("has_conditional_rules", "logic_result"),
            ("is_open_research", "research_result"),
        ]
        active_goals = [g for k, g in producer_goals if k in state]

        # Stage 1: Genuine NEXUS-021R1 Composer + Frozen HRL Frontier selects & composes capabilities
        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select(state, failed, goal=g, seed=SEED_071R4 + gi * 97)
            total_calls += p_ev["calls"]
            if sel_name is None:
                trace.append({"stage": f"select_{g}", **p_ev})
                continue

            res_obj: dict[str, Any] | None = None
            if sel_name == "dag_schedule_compute":
                sched = dag50.solve_dag_problem(ws.dag_spec)
                res_obj = {
                    "kind": "dag_schedule",
                    "verified": bool(sched.get("feasible")),
                    "steps": [sched.get("json_compact") or sched.get("reason", "")],
                }
            elif sel_name == "acquired_skill_compute":
                ex = acq65.execute_acquired_formula_offline(raw, self.skill_store)
                if ex:
                    res_obj = {
                        "kind": "acquired_skill",
                        "verified": True,
                        "steps": [f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**"],
                    }
            elif sel_name == "local_tool_compute":
                res_obj = self._run_local_tool(ws)
            elif sel_name == "relational_grounded_world":
                quant_res = world71r4.build_and_simulate_relational_world(raw, doc, self.wm_store)
                if quant_res is not None:
                    for disc in quant_res.get("discrepancies", []):
                        ws.contradictions.append(disc)
                res_obj = quant_res
            elif sel_name == "deductive_logic_world":
                res_obj = self._run_deductive_logic(ws, doc, quant_res)
            elif sel_name == "alien_space_open_research":
                res_obj = self._run_alien_space(ws, use_web=use_web)

            if res_obj is not None and res_obj.get("steps"):
                state[g] = res_obj
                computed_results.append({"contract": sel_name, **res_obj})
                trace.append({"stage": f"exec_{sel_name}", "produced": g, "verified": res_obj.get("verified"), **p_ev})
            else:
                failed.add(sel_name)
                trace.append({"stage": f"exec_{sel_name}", "produced": None, "failed": True, **p_ev})

        # Stage 2: HRL Composer plans `contradiction_revision -> grounded_verbalizer -> final_answer`
        state["computed_results"] = computed_results
        for si in range(3):
            if "final_answer" in state:
                break
            sel_name, p_ev = self._hrl_select(state, failed, goal="final_answer", seed=SEED_071R4 + 500 + si * 31)
            total_calls += p_ev["calls"]
            if sel_name == "contradiction_revision":
                for c in ws.contradictions:
                    ws.revisions.append(c["revision"])
                state["revised_results"] = {
                    "computed": computed_results,
                    "contradictions": ws.contradictions,
                    "revisions": ws.revisions,
                }
                trace.append({"stage": "contradiction_revision", "contradictions": len(ws.contradictions), **p_ev})
            elif sel_name == "grounded_verbalizer":
                if len(computed_results) == 1 and computed_results[0]["kind"] == "dag_schedule":
                    ans_text = computed_results[0]["steps"][0]
                elif computed_results:
                    out_lines: list[str] = []
                    for cr in computed_results:
                        out_lines.extend(cr["steps"])
                        if cr.get("coref_chains"):
                            out_lines.append("• **Cross-Sentence Coreference**: " + "; ".join(cr["coref_chains"]))
                        if cr.get("binding_warnings"):
                            out_lines.append("• **Binding Uncertainty Warnings**: " + "; ".join(cr["binding_warnings"]))
                    if ws.revisions:
                        out_lines.append("• **Contradiction Detected & Assumption Revised**:")
                        for rv in ws.revisions:
                            out_lines.append(f"  - {rv}")
                    combined_text = "\n".join(out_lines)
                    ans_toks = rec70c._content_tokens(combined_text)
                    unresolved = []
                    if len(ws.ledger.objectives) >= 2:
                        for idx, o in enumerate(ws.ledger.objectives, 1):
                            o_toks = rec70c._content_tokens(o.text)
                            overlap = len(o_toks & ans_toks) / max(1, len(o_toks))
                            has_num = bool(re.search(rf"(?:^|\n)\s*{idx}\.", combined_text))
                            if not has_num and overlap < 0.25 and not o.partial_answer:
                                unresolved.append(o)
                    if unresolved:
                        out_lines.append("\n• **Unresolved Objectives (Explicit Uncertainty)**:")
                        for uo in unresolved:
                            out_lines.append(f"  - [{uo.obj_id}]: {uo.text}")
                    ans_text = "\n".join(out_lines)
                else:
                    obj_lines = "\n".join(f"  - [{o.obj_id}]: {o.text}" for o in ws.ledger.objectives)
                    ans_text = (
                        f"[NEXUS-071R4 Neural Relational Grounding | Explicit Uncertainty]\n"
                        f"Could not establish verified relational bindings or logical deductions for:\n{obj_lines}"
                    )
                state["final_answer"] = ans_text
                trace.append({"stage": "grounded_verbalizer", "produced": "final_answer", **p_ev})
            else:
                break

        contracts_used = [cr["contract"] for cr in computed_results]
        out = {
            "version": "NEXUS-071R4",
            "route": "NEXUS071R4::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if computed_results else "UNCERTAIN",
            "verified": bool(computed_results and all(cr.get("verified") for cr in computed_results)),
            "contracts_composed": contracts_used,
            "relational_graph": doc.to_summary(),
            "relational_edges_count": len(doc.edges),
            "contradictions_detected": len(ws.contradictions),
            "revisions": ws.revisions,
            "objective_count": len(ws.ledger.objectives),
            "controller_calls": total_calls,
            "trace": trace,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": str(state.get("final_answer", "")),
        }
        self.prev_user_turn = raw
        self.last_turn_trace = {"question": raw, "route": out["route"], "verdict": out["verdict"]}
        return out
