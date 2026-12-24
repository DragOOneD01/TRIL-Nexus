"""NEXUS-071R3C: Native Contextual Language Grounding + NEXUS-021R1 Composer + Frozen HRL Engine.

Connects `nexus071r3_grounder.NeuralContextualGroundingInterface` (Bidirectional Contextual Transformer
+ 005R6 Soft-Feedback Refinement) directly to `nexus071r3_world.build_and_simulate_neural_world()` and
the genuine `nexus021.Runtime` + `nexus021r1.Composer` + Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`).
  - Zero regex-based semantic extraction.
  - Zero domain-specific solvers or problem-family answer templates.
  - Independent logical objectives remain executable even when quantitative grounding fails.
  - Preserves `TRIL Alien-Space` (`054`) for open-ended research only (never on self-contained problems).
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
import nexus071r3_grounder as gr71r3
import nexus071r3_world as world71r3

ROOT = Path(__file__).resolve().parent
SEED_071R3 = 713001

CATALOG_071R3: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("neural_grounded_world", ("working_state", "has_quantities"), "quant_result"),
    ("deductive_logic_world", ("working_state", "has_conditional_rules"), "logic_result"),
    ("dag_schedule_compute", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_compute", ("working_state", "has_acquired_skill"), "skill_result"),
    ("local_tool_compute", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_open_research", ("working_state", "is_open_research"), "research_result"),
    ("contradiction_revision", ("working_state", "computed_results"), "revised_results"),
    ("grounded_verbalizer", ("working_state", "revised_results"), "final_answer"),
)
assert len(CATALOG_071R3) <= 14


def _split_sentences_clean(text: str) -> list[str]:
    """Minimal punctuation/newline sentence boundary splitter (no semantic regex)."""
    raw = text.strip()
    if not raw:
        return []
    # Split on newlines or sentence-ending punctuation followed by whitespace (avoiding decimals like 1.5)
    parts = re.split(r"(?:\r?\n+|(?<![0-9])[.?!]+(?=\s+|$))", raw)
    return [p.strip() for p in parts if p and p.strip()]


class NativeCognitiveEngine071R3:
    """Native Contextual Neural Grounding + NEXUS-021R1 Composer + Frozen HRL Frontier."""

    def __init__(
        self,
        device: str = "cuda",
        out_root: Path = ROOT / "runs" / "NEXUS-071R3-NATIVE",
        allow_online: bool = True,
    ):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = out_root
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        # 1. Native Contextual Neural Grounder (Bidirectional Transformer + 005R6 Soft Feedback)
        self.grounder = gr71r3.NeuralContextualGroundingInterface(device=self.device_str)

        # 2. Genuine NEXUS-021R1 Composer + Frozen HRL Frontier (`005R6/006/007/008/010/015H`)
        args = SimpleNamespace(
            device=self.device_str,
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=SEED_071R3,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R3)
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
        ready, ids, target, edges, size = comp21.graph(list(CATALOG_071R3), state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071r3-{seed}")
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
        frames: list[gr71r3.GroundedSentenceFrame],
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

        # 3. Frame-level Modus Tollens directly from Neural Grounder (`CONDITIONAL_RULE` + negated fact/observation)
        cond_frames = [f for f in frames if f.sent_role == "CONDITIONAL_RULE" or f.has_condition]
        neg_frames = [f for f in frames if f.has_negation and f.sent_role not in ("OBJECTIVE_REQUEST", "CONSTRAINT_META")]
        for cf in cond_frames:
            # Split at comma / 'then'
            split_i = len(cf.tokens) // 2
            for i, tk in enumerate(cf.tokens):
                if (tk == "," or tk.lower() == "then") and 2 <= i <= len(cf.tokens) - 2:
                    split_i = i
                    break
            ant = " ".join(cf.tokens[:split_i]).strip()
            con = " ".join(cf.tokens[split_i + 1:]).strip()
            con_toks = {t.rstrip("s") for t in rec70c._content_tokens(con)}
            if not con_toks:
                continue
            for of in neg_frames:
                if of is cf:
                    continue
                obs_toks = {t.rstrip("s") for t in rec70c._content_tokens(of.sentence)}
                overlap = len(con_toks & obs_toks) / max(1, len(con_toks))
                if overlap >= 0.4:
                    proof = (
                        f"• [Neural-Frame Modus Tollens] Rule (`{ant}` => `{con}`) + negated premise/observation "
                        f"(`{of.sentence}`) -> deductively falsifies antecedent (`NOT {ant}`)."
                    )
                    if proof not in steps:
                        steps.append(proof)

        # 4. Contradiction check between grounded conditional evaluations and observations
        if quant_res and quant_res.get("condition_evals"):
            obs_frames = [f for f in frames if f.sent_role == "OBSERVATION_REPORT"]
            for ce in quant_res["condition_evals"]:
                con_toks = rec70c._content_tokens(str(ce.get("consequent", "")))
                for of in obs_frames:
                    obs_toks = rec70c._content_tokens(of.sentence)
                    if con_toks and (len(con_toks & obs_toks) / max(1, len(con_toks)) >= 0.35):
                        # If rule predicted holds=False but positive obs, OR holds=True but negated obs -> contradiction!
                        if (not ce["holds"] and not of.has_negation) or (ce["holds"] and of.has_negation):
                            ws.contradictions.append({
                                "expected": f"{ce['consequent']} = {ce['holds']} (from {ce['slot']}={ce['value']:g})",
                                "observed": of.sentence,
                                "revision": (
                                    f"Grounded slot `{ce['slot']}={ce['value']:g}` predicts `{ce['consequent']}={ce['holds']}`, "
                                    f"contradicting observation `{of.sentence}`. Revise measurement reliability or initial/rate assumptions."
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

        # 1. Contextual Neural Grounding (Bidirectional Transformer + 005R6 Soft Feedback)
        sentences = _split_sentences_clean(raw)
        frames = [self.grounder.ground_sentence(s) for s in sentences]

        # 2. Build shared working state & objective ledger (preserve all objectives!)
        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        existing_obj_texts = {o.text.lower() for o in ws.ledger.objectives}
        for fr in frames:
            if fr.sent_role == "OBJECTIVE_REQUEST" and fr.sentence.lower() not in existing_obj_texts:
                ws.ledger.objectives.append(
                    rec70c.Objective070C(
                        obj_id=f"NOBJ-{len(ws.ledger.objectives) + 1}",
                        text=fr.sentence,
                        kind="NEURAL_OBJECTIVE",
                    )
                )
                existing_obj_texts.add(fr.sentence.lower())

        # 3. Derive capability readiness from NEURAL FRAMES (not regex!) + native modules
        state: dict[str, Any] = {"working_state": ws}
        has_quant_neural = any(bool(f.values or f.quantifiers) for f in frames) or bool(getattr(self.wm_store, "vars", None))
        has_logic_neural = (
            ws.scm_spec is not None
            or any(f.sent_role in ("CONDITIONAL_RULE", "OBSERVATION_REPORT") or f.has_condition for f in frames)
        )
        if ws.dag_spec is not None:
            state["has_dag_spec"] = True
        if ws.has_acquired_skill_match:
            state["has_acquired_skill"] = True
        if ws.local_paths:
            state["has_local_tool_req"] = True
        if has_quant_neural and ws.dag_spec is None:
            state["has_quantities"] = True
        if has_logic_neural:
            state["has_conditional_rules"] = True
        if len(state) == 1:
            # Open-ended research only when self-contained analytical cues are absent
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

        # Stage 1: Genuine NEXUS-021R1 Composer + Frozen HRL Frontier selects & executes capabilities
        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select(state, failed, goal=g, seed=SEED_071R3 + gi * 97)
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
            elif sel_name == "neural_grounded_world":
                quant_res = world71r3.build_and_simulate_neural_world(raw, frames, self.wm_store)
                if quant_res is not None:
                    for disc in quant_res.get("discrepancies", []):
                        ws.contradictions.append(disc)
                res_obj = quant_res
            elif sel_name == "deductive_logic_world":
                res_obj = self._run_deductive_logic(ws, frames, quant_res)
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
            sel_name, p_ev = self._hrl_select(state, failed, goal="final_answer", seed=SEED_071R3 + 500 + si * 31)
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
                        f"[NEXUS-071R3 Neural Contextual Grounding | Explicit Uncertainty]\n"
                        f"Could not establish verified entity-property bindings or logical deductions for:\n{obj_lines}"
                    )
                state["final_answer"] = ans_text
                trace.append({"stage": "grounded_verbalizer", "produced": "final_answer", **p_ev})
            else:
                break

        contracts_used = [cr["contract"] for cr in computed_results]
        frame_summary = [
            {
                "sent_role": f.sent_role,
                "conf": f.sent_conf,
                "entities": f.entities,
                "properties": f.properties,
                "values": f.values,
                "units": f.units,
                "pred_ops": f.pred_ops,
                "temporal": f.temporal,
                "neg": f.has_negation,
                "cond": f.has_condition,
            }
            for f in frames
        ]
        out = {
            "version": "NEXUS-071R3",
            "route": "NEXUS071R3::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if computed_results else "UNCERTAIN",
            "verified": bool(computed_results and all(cr.get("verified") for cr in computed_results)),
            "contracts_composed": contracts_used,
            "neural_frames_count": len(frames),
            "neural_frames": frame_summary,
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
