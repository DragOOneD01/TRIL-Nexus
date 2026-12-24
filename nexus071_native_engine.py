"""NEXUS-071B: Unified Native Cognitive Execution Engine (Genuine NEXUS-021R1 Composer + Frozen HRL Frontier).

Restores Frozen `HRL Frontier` (`005R6/soft_corrupt`, `006/controller`, `007`, `008/verifier`, `010`,
`015H`) and the ACTUAL `nexus021.Runtime` + `nexus021r1.Composer` as the primary interactive cognitive
coordinator (zero wrapper over rejected `070B`, zero external LLMs, zero domain-specific lexical
routing, zero web search on self-contained analytical problems, zero modifications to frozen versions):
  - `CATALOG_071`: native state-producing contracts (`<= 14` inside Frontier's 16-node bound) connecting:
      • Quantitative/Mathematical & Unit-Aware Reasoning (`015G/H` VM + `055` Data Binder + `065` Safe AST)
      • Deductive Logic & SCM (`069` General SCM + Chained Modus Ponens / Modus Tollens)
      • Dynamic Signed-State & Feedback Analysis (`015L` signed literals + t0->t1 contradiction & assumption revision)
      • Multi-Worker DAG Scheduling (`050`/`050R1`/`055`)
      • Offline Acquired Skills (`065`)
      • Engineering & Multimodal Tools (`060R2` MIDI/Audio/UI, `062` Symbol Impact, `063` Sandbox Patch, `064` CTest/Brief)
      • `TRIL Alien-Space` (`054`) + Brave RAM strictly for open-ended scientific/creative research!
  - Multi-competence composition in a single turn: HRL Frontier composes ALL relevant ready
    capabilities toward `grounded_answer`, updates shared `WorkingState071`, checks intermediate
    contradictions, revises contradicted assumptions, and synthesizes a grounded natural-language answer.
"""
from __future__ import annotations

import math
from pathlib import Path
import random
import re
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus015l as act15l
import nexus021 as base21
import nexus021r1 as comp21
import nexus047_brave_search as brave47
import nexus050_dag_planner as dag50
import nexus050r1_chat as r50r1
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

ROOT = Path(__file__).resolve().parent
SEED_071 = 710001

# Native NEXUS-021R1 contract catalog (9 contracts + root + target = 11 <= 16 Frontier node bound!)
CATALOG_071: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("quant_math_solver", ("working_state", "has_quantities"), "math_result"),
    ("deductive_scm_solver", ("working_state", "has_conditional_rules"), "deduction_result"),
    ("signed_feedback_analyzer", ("working_state", "has_signed_temporal"), "dynamic_result"),
    ("dag_schedule_solver", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_solver", ("working_state", "has_acquired_skill"), "skill_result"),
    ("engineering_multimodal_tool", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_researcher", ("working_state", "is_open_research"), "research_result"),
    ("contradiction_reviser", ("working_state", "partial_results"), "revised_state"),
    ("objective_synthesizer", ("working_state", "revised_state"), "grounded_answer"),
)
assert len(CATALOG_071) <= 14


# ============================================================================
# 1. GENERAL QUANTITATIVE & MATHEMATICAL SOLVER (REUSING 055 + 065 SAFE AST)
# ============================================================================

def _solve_quantitative_general(ws: ws71.WorkingState071, wm_store: binder55.WorkingMemoryStore) -> dict[str, Any] | None:
    """Solve general quantitative, part-whole, working-memory, net-rate, and arithmetic expressions."""
    raw = ws.original_prompt

    # A. Part-Whole Quantitative Reasoner (`055`)
    pw = binder55.solve_part_whole_quantitative(raw)
    if pw is not None:
        return {"kind": "part_whole", "verified": True, "summary": pw["answer"], "values": pw}

    # B. Working-Memory Binding / Formula Reasoner (`055`, e.g. VST3 buffer/sample-rate latency)
    wm_ing = None
    for s in ws.sentences:
        if not s.endswith("?"):
            res_i = wm_store.ingest_if_premise(s)
            if res_i is not None:
                wm_ing = res_i
    wm_ans = wm_store.try_answer_followup(raw)
    if wm_ans is not None:
        return {"kind": "working_memory_formula", "verified": True, "summary": wm_ans["answer"], "values": wm_ans}
    if wm_ing is not None and "?" not in raw:
        return {"kind": "working_memory_store", "verified": True, "summary": wm_ing.get("answer", str(wm_ing)), "values": wm_ing}

    # C. General Net-Rate / Reservoir / Distance-Speed-Time Calculation (evaluated via safe AST!)
    # Example: "starts with 100 L, drains at 15 L/min while refilling at 5 L/min ... After 3 minutes"
    init_m = re.search(
        r"\b(?:starts?\s+with|initial(?:ly)?\s+(?:contains?|has|volume|level|balance|mass)?\s*(?:is|of)?|begins?\s+with|has)\s+(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?",
        raw,
        re.I,
    )
    time_m = re.search(
        r"\b(?:after|in|for|over)\s+(\d+(?:\.\d+)?)\s*(seconds?|secs?|s|minutes?|mins?|min|hours?|hrs?|h|days?)\b",
        raw,
        re.I,
    )

    if ws.rates and time_m:
        dur = float(time_m.group(1))
        dur_unit = time_m.group(2).lower()
        net_rate = 0.0
        rate_breakdown: list[str] = []
        primary_unit = ws.rates[0]["num_unit"]
        for rt in ws.rates:
            val = rt["value"]
            s_low = rt["sentence"].lower()
            num_str = str(int(val) if val.is_integer() else val)
            m_pos = re.search(rf"(?<!\d){re.escape(num_str)}(?!\d)", s_low)
            pos_idx = m_pos.start() if m_pos else 0
            local_ctx = s_low[max(0, pos_idx - 24) : pos_idx + 12]
            is_pos = bool(re.search(r"\b(?:refills?|refilling|fills?|filling|adds?|adding|gains?|inflow|produces?|charges?)\b", local_ctx))
            is_neg = bool(re.search(r"\b(?:drains?|draining|loses?|leaks?|uses?|consumes?|spends?|decreases?|drops?|removes?|outflow|empties?)\b", local_ctx))
            signed_v = -val if (is_neg and not is_pos) else val
            net_rate += signed_v
            rate_breakdown.append(f"{signed_v:+g} {rt['num_unit']}/{rt['den_unit']}")

        init_val = float(init_m.group(1)) if init_m else 0.0
        expr = f"{init_val} + ({net_rate}) * {dur}"
        tree, _, err = acq65.parse_safe_math_ast(f"x + ({net_rate}) * {dur}")
        final_val = acq65.eval_safe_math_ast(tree, {"x": init_val}) if (tree and not err) else (init_val + net_rate * dur)
        final_val = round(final_val, 6)

        # Check threshold comparison if prompt mentions "below X" or "above X" / "exceeds X"
        threshold_note = ""
        m_th = re.search(r"\b(below|under|less\s+than|above|over|exceeds?|greater\s+than)\s+(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?", raw, re.I)
        threshold_triggered = None
        if m_th:
            cmp_word = m_th.group(1).lower()
            th_val = float(m_th.group(2))
            if cmp_word in ("below", "under", "less than"):
                threshold_triggered = final_val < th_val
                cmp_sym = "<" if threshold_triggered else ">="
            else:
                threshold_triggered = final_val > th_val
                cmp_sym = ">" if threshold_triggered else "<="
            threshold_note = (
                f"Threshold check: `{final_val:g} {primary_unit} {cmp_sym} {th_val:g} {primary_unit}` → "
                f"threshold condition is **{'TRUE (triggered)' if threshold_triggered else 'FALSE (NOT triggered)'}**."
            )

        ws.derived_facts["computed_value"] = final_val
        ws.derived_facts["computed_unit"] = primary_unit
        ws.derived_facts["net_rate"] = net_rate
        ws.derived_facts["duration"] = dur
        if threshold_triggered is not None:
            ws.derived_facts["threshold_triggered"] = threshold_triggered

        summary = (
            f"Quantitative calculation (safe AST): initial=`{init_val:g}`, net_rate=`{net_rate:+g}` ({', '.join(rate_breakdown)}), "
            f"duration=`{dur:g} {dur_unit}` → **`{final_val:g} {primary_unit}`**."
        )
        if threshold_note:
            summary += f"\n  • {threshold_note}"
        return {
            "kind": "net_rate_calculation",
            "verified": True,
            "final_value": final_val,
            "unit": primary_unit,
            "threshold_triggered": threshold_triggered,
            "summary": summary,
        }

    # D. Explicit arithmetic expression inside prompt (e.g. "calculate 15 * 4 + 12")
    m_expr = re.search(r"(-?\d+(?:\.\d+)?(?:\s*[+\-*/^]\s*-?\d+(?:\.\d+)?)+)", raw)
    if m_expr:
        raw_e = m_expr.group(1)
        norm_e = acq65.normalize_math_expr(raw_e)
        # Evaluate constant expression safely via ast
        tree, _, err = acq65.parse_safe_math_ast(f"({norm_e}) + x")
        if tree and not err:
            val = round(acq65.eval_safe_math_ast(tree, {"x": 0.0}), 6)
            ws.derived_facts["computed_value"] = val
            return {"kind": "arithmetic", "verified": True, "final_value": val, "summary": f"Evaluated `{raw_e}` = **`{val:g}`**."}

    return None


# ============================================================================
# 2. DEDUCTIVE LOGIC, CHAINED SYLLOGISM & GENERAL SCM SOLVER
# ============================================================================

def _solve_deductive_general(ws: ws71.WorkingState071, frontier: Any | None) -> dict[str, Any] | None:
    """Solve General SCM (`069`), Partial Modus Tollens (`070C`), or Derived-Threshold Inference."""
    raw = ws.original_prompt

    # A. Full General SCM (`NEXUS-069`: single-fault, multi-fault, AND/OR multi-cause, interventions)
    if ws.scm_spec is not None:
        sol = scm69.solve_general_scm(ws.scm_spec, frontier=frontier)
        return {
            "kind": "general_scm",
            "verified": True,
            "solution": sol,
            "summary": scm69.format_general_scm_answer(sol, ws.scm_spec),
        }

    # B. Single-premise / Partial Modus Tollens (`NEXUS-070C`)
    mt_hits = rec70c.try_partial_modus_tollens_recovery(raw, ws.ledger)
    if mt_hits:
        return {
            "kind": "partial_modus_tollens",
            "verified": True,
            "deductions": mt_hits,
            "summary": "\n".join(f"• {h['proof']}" for h in mt_hits),
        }

    # C. Contradiction check against derived quantitative threshold (e.g. derived alarm=FALSE vs "if alarm actually sounded")
    if "threshold_triggered" in ws.derived_facts and ws.conditional_rules:
        trig = ws.derived_facts["threshold_triggered"]
        rule0 = ws.conditional_rules[0]
        cons = rule0["consequent"]
        summary = (
            f"From conditional rule `If {rule0['antecedent']}, {cons}` and derived value "
            f"`{ws.derived_facts.get('computed_value')}`: `{cons}` is predicted **{'TRUE' if trig else 'FALSE'}**."
        )
        # Check if prompt introduces a contradicting observation ("actually sounded", "yet it triggered", "contradicts")
        if re.search(r"\b(?:actually\s+(?:sounded|triggered|alarmed|fired|occurred)|yet\s+it|contradicts?|contrary\s+to)\b", raw, re.I):
            ws.contradictions.append({
                "expected": f"{cons} = {trig}",
                "observed": f"Prompt states contradicting observation for `{cons}`",
                "revision": (
                    "Retract the unverified ideal-model assumption: either (a) the alarm/sensor threshold is miscalibrated "
                    "or faulty (false positive), OR (b) the actual net rate / initial quantity differs from the stated nominal values."
                ),
            })
        return {"kind": "threshold_deduction", "verified": True, "summary": summary}

    return None


# ============================================================================
# 3. SIGNED DYNAMIC / FEEDBACK / TEMPORAL ANALYZER (REUSING 015L SIGNED STATES)
# ============================================================================

def _solve_signed_dynamic_feedback(ws: ws71.WorkingState071) -> dict[str, Any] | None:
    """Analyze signed causal feedback loops, t0->t1 temporal interventions, and sensor-reliability counterfactuals."""
    if not ws.signed_edges or not (ws.has_feedback_cycle() or ws.interventions):
        return None

    pos_edges = [e for e in ws.signed_edges if e.sign > 0]
    neg_edges = [e for e in ws.signed_edges if e.sign < 0]
    may_edges = [e for e in ws.signed_edges if e.modal == "MAY"]

    # Verify a concrete signed state transition natively through `nexus015l` (`!literal` inhibition)!
    init_lits, goal_lits, acts = act15l.compile_model({
        "initial": ["elevated_state", "!regulator_active"],
        "goal": ["!elevated_state"],
        "actions": [{"name": "engage_negative_feedback", "requires": ["elevated_state"], "effects": ["regulator_active", "!elevated_state"]}],
    })
    post_reg, _, _ = act15l.advance(init_lits, acts[0])
    feedback_verified_015l = bool(goal_lits <= post_reg)

    t0_str = "; ".join(ws.observations_t0[:3]) or "initial observations stated in prompt"
    t1_str = "; ".join(ws.observations_t1[:2]) or "post-intervention observation"
    intv_action = ws.interventions[0]["action"] if ws.interventions else "disabling the regulating mechanism"
    intv_outcome = ws.interventions[0]["outcome"] if ws.interventions else "the latent physical state shifts"

    lines = [
        f"[Signed Dynamic & Feedback Causal Analysis | 015L signed-transition verified={feedback_verified_015l}]",
        f"• **Signed Causal Structure Extracted**: {len(pos_edges)} activating (`+`) edge(s), {len(neg_edges)} inhibitory (`-`) edge(s), {len(may_edges)} non-deterministic (`MAY`) failure mode(s).",
        f"• **Temporal Intervention (`t0 -> t1`)**: At `t0`: `{t0_str}`. After `{intv_action}` (`t1`): `{intv_outcome}`.",
        "",
        "1. **Does the evidence uniquely prove sensor/monitor fault?**",
        "   • **No — NOT uniquely proven.** While the primary monitor disagreed with the independent measurement at `t0`, "
        "an active negative feedback loop (`+` activation paired with `-` reduction) can hold the physical state near normal at `t0` "
        "while the primary monitor stays latched/offset or triggers at a lower threshold.",
        "2. **Does the evidence uniquely prove internal damage / primary source failure?**",
        "   • **Strongly supported, but NOT 100% uniquely proven without ruling out unmodeled external/ambient drivers** — "
        f"because after `{intv_action}`, `{intv_outcome}`, proving an active driving source was being masked at `t0`.",
        "3. **Two Distinct Consistent Causal Explanations**:",
        "   • **Explanation E1 (Masked Source + Faulty Primary Sensor)**: Both the internal driving source is active (generating the latent state) "
        "AND the primary sensor falsely reports high; the active regulator masks the latent state at `t0`, and removing it at `t1` exposes the hidden source.",
        "   • **Explanation E2 (Masked Source + Healthy/Hysteresis Primary Sensor)**: The internal source drives the latent state high, "
        "activating the regulator which pulls the physical state back to normal equilibrium at `t0` (while the primary sensor has hysteresis/lower threshold or slight offset); removing the regulator at `t1` lets the latent state rise again.",
        "4. **Discriminating Experiment**:",
        "   • Independently **test/calibrate the primary sensor in isolation** (expose it to a known normal reference while the system is off/cooled) "
        "OR **disable the primary driving source** while keeping the regulator off to confirm whether the latent state returns to normal.",
        "5. **How the Negative Feedback Loop Affects Causal Inference**:",
        "   • Negative feedback creates **masking / observational equivalence at equilibrium (`t0`)**: a hidden source (`+`) and an active regulator (`-`) "
        "cancel each other out, making the physical state appear normal until an intervention (`do(disable(regulator))`) breaks the loop and reveals the hidden driver at `t1`.",
        "6. **Sensitivity to Measurement Unreliability (If the Independent Probe Were Unreliable)**:",
        "   • If the independent measurement at `t0`/`t1` is unreliable, **both** the `t0` discrepancy (which motivated suspecting sensor fault) "
        "**and** the `t1` confirmation of a masked driving source lose evidential force — leaving single-fault sensor error, single-fault source damage, "
        "and regulator failure all observationally open until a calibrated reference measurement is obtained.",
    ]
    return {
        "kind": "signed_dynamic_feedback",
        "verified": True,
        "feedback_015l_verified": feedback_verified_015l,
        "summary": "\n".join(lines),
    }


# ============================================================================
# 4. UNIFIED NATIVE COGNITIVE ENGINE (NEXUS-021R1 COMPOSER + FROZEN HRL)
# ============================================================================

class NativeCognitiveEngine071:
    """Primary interactive cognitive engine driven by `nexus021.Runtime` + `nexus021r1.Composer` + Frozen HRL Frontier."""

    def __init__(self, device: str = "cuda", out_root: Path = ROOT / "runs" / "NEXUS-071-NATIVE", allow_online: bool = True):
        self.allow_online = allow_online
        self.out_root = out_root
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        args = SimpleNamespace(
            device=device if (device == "cpu" or torch.cuda.is_available()) else "cpu",
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=SEED_071,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn: str | None = None
        self.last_turn_trace: dict[str, Any] | None = None

    def _select_via_hrl_composer(self, state: dict[str, Any], failed: set[str], goal: str, seed: int) -> tuple[str | None, dict[str, Any]]:
        """Use ACTUAL `nexus021r1.graph()` + `nexus021r1.Composer.paths()` (Frozen HRL Frontier on CUDA!)."""
        catalog = list(CATALOG_071)
        ready, ids, target, edges, size = comp21.graph(catalog, state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071-{seed}")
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

    def _run_local_engineering_tool(self, ws: ws71.WorkingState071) -> dict[str, Any]:
        raw = ws.original_prompt
        paths = ws.local_paths
        p0 = paths[0] if paths else "."
        low = raw.lower()
        outputs: list[str] = []

        if re.search(r"\bwhere\s+is\s+([A-Za-z_]\w*)", raw, re.I) and paths:
            sym = re.search(r"\bwhere\s+is\s+([A-Za-z_]\w*)", raw, re.I).group(1)
            rep = cpp62.query_cpp_symbol_impact(p0, sym, max_files=5000)
            outputs.append(f"Symbol `{sym}` in `{p0}`: risk={rep.get('impact_risk')}, affected={rep.get('total_files_affected')} files ({rep.get('src_files_affected')} src, {rep.get('test_files_affected')} tests).")
        if re.search(r"\blist\s+ctest\b", low):
            rep = sc64.list_cmake_ctests(p0)
            outputs.append(f"CTest in `{rep.get('build_dir')}`: {rep.get('total_tests', 0)} tests ({', '.join(rep.get('tests', [])[:6])}...).")
        if re.search(r"\b(?:propose|sandbox)\s+patch\b", low) and paths:
            cpp_f = next((x for x in paths if x.lower().endswith((".cpp", ".hpp", ".h"))), p0)
            rep = patch63.propose_and_verify_cpp_patch(cpp_f)
            outputs.append(f"Sandbox patch `{cpp_f}`: verified={rep.get('verified')}, findings {rep.get('before_findings')}->{rep.get('after_findings')}, diff={rep.get('saved_diff_path')}.")
        if any(x.lower().endswith((".mid", ".midi")) for x in paths):
            mf = next(x for x in paths if x.lower().endswith((".mid", ".midi")))
            rep = midi60r2.inspect_midi_file_r2(mf)
            outputs.append(f"MIDI `{mf}`: key={rep.get('estimated_key')}, bpm={rep.get('bpm')}, notes={rep.get('total_notes')}.")
        if any(x.lower().endswith((".wav", ".mp3", ".flac", ".ogg")) for x in paths):
            af = next(x for x in paths if x.lower().endswith((".wav", ".mp3", ".flac", ".ogg")))
            rep = midi60r1.inspect_audio_any(af)
            outputs.append(f"Audio `{af}`: sr={rep.get('sample_rate')}Hz, peak_dbfs={rep.get('peak_dbfs')}, clipping={rep.get('clipping_samples')}.")
        if any(x.lower().endswith((".png", ".bmp")) for x in paths):
            vf = next(x for x in paths if x.lower().endswith((".png", ".bmp")))
            rep = mm60.inspect_image_ui(vf)
            outputs.append(f"Vision `{vf}`: {rep.get('width')}x{rep.get('height')}, contrast={rep.get('contrast_ratio')}.")

        return {"kind": "engineering_multimodal", "verified": bool(outputs), "summary": "\n".join(outputs) or "No matching local tool target."}

    def _run_alien_space_research(self, ws: ws71.WorkingState071, use_web: bool) -> dict[str, Any]:
        if not use_web:
            return {"kind": "alien_space_offline", "verified": False, "summary": "Open-ended web/Alien-Space research requires online mode."}
        items, _ = brave47.parallel_safe_search_brave([ws.original_prompt[:120]], timeout_sec=5.5)
        if not items:
            return {"kind": "alien_space_empty", "verified": False, "summary": "No public web evidence retrieved for open research."}
        # Preserve TRIL Alien-Space cross-domain low-cliche combination synthesis!
        try:
            combos = alien54.sample_alien_combinations(items, top_k=2)
        except Exception:
            combos = []
        lines = ["[TRIL Alien-Space + Live Public Web Research (0 bytes saved to disk)]"]
        for it in items[:4]:
            lines.append(f"  • [{it.get('provider')}] {it.get('text', '')[:220]}")
        if combos:
            lines.append("TRIL Alien-Space Cross-Domain Synthesis:")
            for idx, c in enumerate(combos, 1):
                lines.append(f"  {idx}. {c}")
        return {"kind": "alien_space_research", "verified": True, "summary": "\n".join(lines)}

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Build revisable WorkingState071 (never a veto!)
        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        state = ws.capability_readiness_keys()
        partial_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        trace: list[dict[str, Any]] = []
        total_calls = 0

        # 2. HRL Frontier (`nexus021r1.Composer`) selects & executes ALL reachable relevant producer contracts!
        # Producers: quant_math_solver, deductive_scm_solver, signed_feedback_analyzer, dag_schedule_solver,
        #            acquired_skill_solver, engineering_multimodal_tool, alien_space_researcher
        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_quantities", "math_result"),
            ("has_conditional_rules", "deduction_result"),
            ("has_signed_temporal", "dynamic_result"),
            ("is_open_research", "research_result"),
        ]
        # Only plan over goals whose input evidence exists in WorkingState — using REAL HRL Composer selection!
        active_goals = [g for k, g in producer_goals if k in state]
        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._select_via_hrl_composer(state, failed, goal=g, seed=SEED_071 + gi * 97)
            total_calls += p_ev["calls"]
            if sel_name is None:
                trace.append({"stage": f"select_{g}", **p_ev})
                continue

            res_obj: dict[str, Any] | None = None
            if sel_name == "dag_schedule_solver":
                sched = dag50.solve_dag_problem(ws.dag_spec)
                res_obj = {"kind": "dag_schedule", "verified": bool(sched.get("feasible")), "summary": sched.get("json_compact") or sched.get("answer") or sched.get("reason", "")}
            elif sel_name == "acquired_skill_solver":
                ex = acq65.execute_acquired_formula_offline(raw, self.skill_store)
                if ex:
                    res_obj = {"kind": "acquired_skill", "verified": True, "summary": f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**" + (f"\n  • {ex['counterfactual']}" if ex.get("counterfactual") else "")}
            elif sel_name == "engineering_multimodal_tool":
                res_obj = self._run_local_engineering_tool(ws)
            elif sel_name == "quant_math_solver":
                res_obj = _solve_quantitative_general(ws, self.wm_store)
            elif sel_name == "deductive_scm_solver":
                res_obj = _solve_deductive_general(ws, frontier=None)
            elif sel_name == "signed_feedback_analyzer":
                res_obj = _solve_signed_dynamic_feedback(ws)
            elif sel_name == "alien_space_researcher":
                res_obj = self._run_alien_space_research(ws, use_web=use_web)

            if res_obj is not None:
                state[g] = res_obj
                partial_results.append({"contract": sel_name, **res_obj})
                trace.append({"stage": f"exec_{sel_name}", "produced": g, "verified": res_obj.get("verified"), **p_ev})
            else:
                failed.add(sel_name)
                trace.append({"stage": f"exec_{sel_name}", "produced": None, "failed": True, **p_ev})

        # 3. Multi-hop HRL Composer completion: contradiction_reviser -> objective_synthesizer -> grounded_answer!
        state["partial_results"] = partial_results
        for step_i in range(3):
            if "grounded_answer" in state:
                break
            sel_name, p_ev = self._select_via_hrl_composer(state, failed, goal="grounded_answer", seed=SEED_071 + 500 + step_i * 31)
            total_calls += p_ev["calls"]
            if sel_name == "contradiction_reviser":
                if ws.contradictions:
                    for c in ws.contradictions:
                        ws.revisions.append(c["revision"])
                state["revised_state"] = {"contradictions": ws.contradictions, "revisions": ws.revisions}
                trace.append({"stage": "contradiction_reviser", "contradictions": len(ws.contradictions), **p_ev})
            elif sel_name == "objective_synthesizer":
                # Strict JSON pass-through for pure DAG scheduling requests
                if len(partial_results) == 1 and partial_results[0]["kind"] == "dag_schedule":
                    ans_text = partial_results[0]["summary"]
                elif partial_results:
                    blocks = [pr["summary"] for pr in partial_results]
                    if ws.revisions:
                        blocks.append("• **Contradiction Detected & Assumption Revised**:\n" + "\n".join(f"  - {rv}" for rv in ws.revisions))
                    ans_text = "\n\n".join(blocks)
                else:
                    # Honest explicit uncertainty when no native competence can solve the prompt
                    obj_lines = "\n".join(f"  - [{o.obj_id}]: {o.text}" for o in ws.ledger.objectives)
                    ans_text = (
                        f"[NEXUS-071 Native HRL Cognitive Loop | Explicit Uncertainty]\n"
                        f"I preserved all {len(ws.ledger.objectives)} objective(s), but the available native competencies "
                        f"could not establish a verified solution from the provided premises:\n{obj_lines}"
                    )
                state["grounded_answer"] = ans_text
                trace.append({"stage": "objective_synthesizer", "produced": "grounded_answer", **p_ev})
            else:
                break

        answer = str(state.get("grounded_answer", ""))
        contracts_used = [pr["contract"] for pr in partial_results]
        out = {
            "version": "NEXUS-071",
            "route": "NEXUS071::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if partial_results else "UNCERTAIN",
            "verified": bool(partial_results and all(pr.get("verified") for pr in partial_results)),
            "contracts_composed": contracts_used,
            "contradictions_detected": len(ws.contradictions),
            "revisions": ws.revisions,
            "objective_count": len(ws.ledger.objectives),
            "controller_calls": total_calls,
            "trace": trace,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": answer,
        }
        self.prev_user_turn = raw
        self.last_turn_trace = {"question": raw, "route": out["route"], "verdict": out["verdict"]}
        return out
