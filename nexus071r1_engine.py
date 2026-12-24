"""NEXUS-071R1: Native Cognitive Execution Without Scripted Problem-Family Templates.

Removes `signed_feedback_analyzer` and ALL predefined problem-family answer templates from interactive
execution. Every numerical conclusion originates from an actual safe AST / arithmetic computation,
and every logical conclusion originates from an actual deductive inference over supplied premises.
Reuses `nexus021.Runtime` + `nexus021r1.Composer` + Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`),
`050` DAG, `054` Alien-Space (open research only), `055` Working Memory & Part-Whole, `065` Safe AST,
`069` General SCM, `070C` Objective Ledger & Partial Modus Tollens — zero edits to frozen versions!
"""
from __future__ import annotations

import math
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

ROOT = Path(__file__).resolve().parent
SEED_071R1 = 711001

# Clean 8-contract native catalog (8 + root + target = 10 <= 16 Frontier node cap; ZERO scripted templates!)
CATALOG_071R1: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("quant_state_compute", ("working_state", "has_quantities"), "quant_result"),
    ("deductive_logic_compute", ("working_state", "has_conditional_rules"), "logic_result"),
    ("dag_schedule_compute", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_compute", ("working_state", "has_acquired_skill"), "skill_result"),
    ("local_tool_compute", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_open_research", ("working_state", "is_open_research"), "research_result"),
    ("contradiction_revision", ("working_state", "computed_results"), "revised_results"),
    ("grounded_verbalizer", ("working_state", "revised_results"), "final_answer"),
)
assert len(CATALOG_071R1) <= 14


# ============================================================================
# 1. GENERAL QUANTITATIVE & STATE-TRANSITION COMPUTATION (SAFE AST ONLY)
# ============================================================================

FRAC_WORDS: dict[str, float] = {
    "half": 0.5,
    "a half": 0.5,
    "one-half": 0.5,
    "quarter": 0.25,
    "a quarter": 0.25,
    "one-quarter": 0.25,
    "third": 1.0 / 3.0,
    "a third": 1.0 / 3.0,
    "one-third": 1.0 / 3.0,
    "fifth": 0.2,
    "a fifth": 0.2,
    "tenth": 0.1,
    "a tenth": 0.1,
}

ADD_OP_RE = re.compile(
    r"\b(?:adds?|added|gains?|gained|receives?|received|buys?|bought|harvests?|harvested|"
    r"produces?|produced|delivers?|delivered|increases?\s+by|increased\s+by|refills?|fills?|deposits?|earns?)\b",
    re.I,
)
SUB_OP_RE = re.compile(
    r"\b(?:sells?|sold|ships?|shipped|removes?|removed|loses?|lost|uses?|used|consumes?|consumed|"
    r"spends?|spent|drains?|drained|gives?\s+away|spoils?|spoiled|damaged|wastes?|wasted|"
    r"decreases?\s+by|decreased\s+by|withdraws?|discards?|exports?|transfers?\s+out)\b",
    re.I,
)


def _safe_eval(expr: str, env: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None or err is not None:
        raise ValueError(f"Unsafe math expr: {expr} ({err})")
    return round(acq65.eval_safe_math_ast(tree, env), 6)


def compute_quantitative_world(ws: ws71.WorkingState071, wm_store: binder55.WorkingMemoryStore) -> dict[str, Any] | None:
    """Derive actual numerical results via safe AST over quantities, rates, deltas, ratios & thresholds."""
    raw = ws.original_prompt

    # A. Part-Whole Quantitative (`055`)
    pw = binder55.solve_part_whole_quantitative(raw)
    if pw is not None:
        return {"kind": "part_whole", "verified": True, "steps": [pw["answer"]], "derived": pw}

    # B. Working-Memory Formula (`055`, single-turn or multi-turn)
    wm_ing = None
    for s in ws.sentences:
        if not s.endswith("?"):
            res_i = wm_store.ingest_if_premise(s)
            if res_i is not None:
                wm_ing = res_i
    wm_ans = wm_store.try_answer_followup(raw)
    if wm_ans is not None:
        return {"kind": "working_memory_formula", "verified": True, "steps": [wm_ans["answer"]], "derived": wm_ans}
    if wm_ing is not None and "?" not in raw:
        return {"kind": "working_memory_store", "verified": True, "steps": [wm_ing.get("answer", str(wm_ing))], "derived": wm_ing}

    # C. Net-Rate * Duration + Optional Threshold Check
    init_m = re.search(
        r"\b(?:starts?\s+with|initial(?:ly)?\s+(?:contains?|has|holds?|stores?|volume|level|stock|inventory|balance|mass)?\s*(?:is|of)?|begins?\s+with|has|holds?|stores?)\s+(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?",
        raw,
        re.I,
    )
    time_m = re.search(
        r"\b(?:after|in|for|over|during)\s+(\d+(?:\.\d+)?)\s*(seconds?|secs?|s|minutes?|mins?|min|hours?|hrs?|h|days?|weeks?|months?)\b",
        raw,
        re.I,
    )
    if ws.rates and time_m:
        dur = float(time_m.group(1))
        dur_unit = time_m.group(2)
        net_rate = 0.0
        parts: list[str] = []
        unit = ws.rates[0]["num_unit"]
        for rt in ws.rates:
            val = rt["value"]
            s_low = rt["sentence"].lower()
            n_str = str(int(val) if val.is_integer() else val)
            m_pos = re.search(rf"(?<!\d){re.escape(n_str)}(?!\d)", s_low)
            pos_idx = m_pos.start() if m_pos else 0
            ctx = s_low[max(0, pos_idx - 26) : pos_idx + 12]
            is_pos = bool(ADD_OP_RE.search(ctx))
            is_neg = bool(SUB_OP_RE.search(ctx))
            sv = -val if (is_neg and not is_pos) else val
            net_rate += sv
            parts.append(f"{sv:+g} {rt['num_unit']}/{rt['den_unit']}")
        init_val = float(init_m.group(1)) if init_m else 0.0
        final_val = _safe_eval(f"x + ({net_rate}) * t", {"x": init_val, "t": dur})
        steps = [
            f"Initial value = `{init_val:g} {unit}`; net rate = `{net_rate:+g} {unit}/{ws.rates[0]['den_unit']}` ({', '.join(parts)}); duration = `{dur:g} {dur_unit}`.",
            f"Computed result: `{init_val:g} + ({net_rate:+g}) * {dur:g}` = **`{final_val:g} {unit}`**.",
        ]
        ws.derived_facts.update({"computed_value": final_val, "computed_unit": unit, "net_rate": net_rate, "duration": dur})

        m_th = re.search(r"\b(below|under|less\s+than|above|over|exceeds?|greater\s+than)\s+(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?", raw, re.I)
        if m_th:
            w = m_th.group(1).lower()
            th = float(m_th.group(2))
            trig = (final_val < th) if w in ("below", "under", "less than") else (final_val > th)
            sym = ("<" if trig else ">=") if w in ("below", "under", "less than") else (">" if trig else "<=")
            ws.derived_facts["threshold_triggered"] = trig
            steps.append(f"Threshold check: `{final_val:g} {unit} {sym} {th:g} {unit}` → **{'TRUE (triggered)' if trig else 'FALSE (not triggered)'}**.")
        return {"kind": "net_rate", "verified": True, "steps": steps, "derived": dict(ws.derived_facts)}

    # D. General Sequential Inventory / Ledger State-Transition Computation (ANY domain!)
    # Tracks starting quantity and applies sequential +/-/fraction/%/unit-price/capacity operations via safe AST!
    if init_m is not None:
        cur_val = float(init_m.group(1))
        cur_unit = (init_m.group(2) or "").strip()
        steps = [f"Initial quantity = `{cur_val:g}`{(' ' + cur_unit) if cur_unit else ''}."]
        ops_applied = 0
        init_sent_idx = -1
        for si, s in enumerate(ws.sentences):
            if init_m.group(0).lower() in s.lower():
                init_sent_idx = si
                break

        for si, s in enumerate(ws.sentences):
            if s.endswith("?") or rec70c.META_CONSTRAINT_RE.match(s):
                continue
            s_low = s.lower()
            # Split compound sentences on `and` / `,` / `;` to apply each delta in order
            sub_clauses = re.split(r"(?:;|,\s*(?:and|then|but)?\s*|\band\s+(?:then\s+)?)", s)
            for cl in sub_clauses:
                cl_s = cl.strip()
                if not cl_s:
                    continue
                if si == init_sent_idx and init_m.group(0).lower() in cl_s.lower():
                    continue
                is_add = bool(ADD_OP_RE.search(cl_s))
                is_sub = bool(SUB_OP_RE.search(cl_s))
                if not (is_add or is_sub):
                    continue
                sign = -1.0 if (is_sub and not is_add) else 1.0
                sign_sym = "-" if sign < 0 else "+"

                # Check percentage delta (`15%`, `20 percent`)
                m_pct = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", cl_s, re.I)
                if m_pct:
                    pct = float(m_pct.group(1))
                    delta = _safe_eval(f"x * ({pct} / 100)", {"x": cur_val})
                    new_val = _safe_eval(f"x + ({sign}) * d", {"x": cur_val, "d": delta})
                    steps.append(f"Step ({cl_s[:60]}): `{cur_val:g} {sign_sym} {pct:g}% ({delta:g})` = **`{new_val:g}`**{(' ' + cur_unit) if cur_unit else ''}.")
                    cur_val = new_val
                    ops_applied += 1
                    continue

                # Check fraction word (`half`, `a quarter`, `one-third`)
                frac_hit = None
                for fw, fv in FRAC_WORDS.items():
                    if re.search(rf"\b{re.escape(fw)}\b", cl_s, re.I):
                        frac_hit = (fw, fv)
                        break
                if frac_hit is not None:
                    fw, fv = frac_hit
                    delta = _safe_eval(f"x * {fv}", {"x": cur_val})
                    new_val = _safe_eval(f"x + ({sign}) * d", {"x": cur_val, "d": delta})
                    steps.append(f"Step ({cl_s[:60]}): `{cur_val:g} {sign_sym} {fw} ({delta:g})` = **`{new_val:g}`**{(' ' + cur_unit) if cur_unit else ''}.")
                    cur_val = new_val
                    ops_applied += 1
                    continue

                # Check explicit numeric delta (`sells 12`, `adds 25`)
                m_num = re.search(r"(?<![A-Za-z_])(\d+(?:\.\d+)?)(?!\s*(?:%|percent))", cl_s)
                if m_num:
                    delta = float(m_num.group(1))
                    new_val = _safe_eval(f"x + ({sign}) * d", {"x": cur_val, "d": delta})
                    steps.append(f"Step ({cl_s[:60]}): `{cur_val:g} {sign_sym} {delta:g}` = **`{new_val:g}`**{(' ' + cur_unit) if cur_unit else ''}.")
                    cur_val = new_val
                    ops_applied += 1

        # Optional capacity / batching or unit-price step
        m_cap = re.search(r"\b(?:capacity\s+of|at\s+most|holds?\s+(?:up\s+to)?|per\s+(?:crate|box|trip|batch|truck|container)\s*(?:is|of)?)\s*(\d+(?:\.\d+)?)\b", raw, re.I)
        if m_cap and cur_val > 0 and ops_applied >= 0:
            cap = float(m_cap.group(1))
            if cap > 0 and re.search(r"\b(?:how\s+many\s+(?:trips?|crates?|boxes?|batches?|containers?)|containers?\s+needed|trips?\s+needed)\b", raw, re.I):
                trips = math.ceil(cur_val / cap)
                steps.append(f"Capacity check: `ceil({cur_val:g} / {cap:g})` = **`{trips}`**.")
                ws.derived_facts["containers_or_trips"] = trips
                ops_applied += 1

        # Check reported/counted observation for discrepancy / contradiction!
        m_obs_cnt = re.search(
            r"\b(?:counted|recorded|observed|measured|reports?|shows?|inventory\s+(?:shows?|lists?|records?))\s+(?:only\s+)?(\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?",
            raw,
            re.I,
        )
        if ops_applied > 0:
            ws.derived_facts["computed_value"] = cur_val
            ws.derived_facts["computed_unit"] = cur_unit
            if m_obs_cnt:
                obs_v = float(m_obs_cnt.group(1))
                if abs(obs_v - cur_val) > 1e-6:
                    diff = round(obs_v - cur_val, 6)
                    ws.contradictions.append({
                        "expected": f"{cur_val:g} {cur_unit}".strip(),
                        "observed": f"{obs_v:g} {cur_unit}".strip(),
                        "discrepancy": diff,
                        "revision": (
                            f"Derived quantity (`{cur_val:g}`) contradicts observed/recorded quantity (`{obs_v:g}`, "
                            f"discrepancy=`{diff:+g}`). At least one initial assumption (unrecorded loss/gain, "
                            f"measurement/counting error, or misstated transaction) must be revised."
                        ),
                    })
            return {"kind": "sequential_ledger", "verified": True, "steps": steps, "derived": dict(ws.derived_facts)}

    # E. Direct arithmetic expression (`calculate 15 * 4 + 12`)
    m_expr = re.search(r"(-?\d+(?:\.\d+)?(?:\s*[+\-*/^]\s*-?\d+(?:\.\d+)?)+)", raw)
    if m_expr:
        raw_e = m_expr.group(1)
        val = _safe_eval(f"({acq65.normalize_math_expr(raw_e)}) + x", {"x": 0.0})
        ws.derived_facts["computed_value"] = val
        return {"kind": "arithmetic", "verified": True, "steps": [f"`{raw_e}` = **`{val:g}`**."], "derived": {"computed_value": val}}

    return None


# ============================================================================
# 2. GENERAL DEDUCTIVE LOGIC ENGINE (ZERO SCRIPTED TEMPLATES!)
# ============================================================================

def compute_deductive_world(ws: ws71.WorkingState071) -> dict[str, Any] | None:
    """Derive actual logical conclusions from General SCM (`069`), Modus Tollens (`070C`), or threshold rules."""
    raw = ws.original_prompt

    if ws.scm_spec is not None:
        sol = scm69.solve_general_scm(ws.scm_spec, frontier=None)
        return {"kind": "general_scm", "verified": True, "steps": [scm69.format_general_scm_answer(sol, ws.scm_spec)], "derived": sol}

    mt_hits = rec70c.try_partial_modus_tollens_recovery(raw, ws.ledger)
    if mt_hits:
        return {"kind": "partial_modus_tollens", "verified": True, "steps": [h["proof"] for h in mt_hits], "derived": mt_hits}

    if "threshold_triggered" in ws.derived_facts and ws.conditional_rules:
        trig = ws.derived_facts["threshold_triggered"]
        r0 = ws.conditional_rules[0]
        step = (
            f"From rule `If {r0['antecedent']}, {r0['consequent']}` and computed value "
            f"`{ws.derived_facts.get('computed_value')}`: `{r0['consequent']}` is **{'TRUE' if trig else 'FALSE'}**."
        )
        if re.search(r"\b(?:actually\s+(?:sounded|triggered|alarmed|fired|occurred)|yet\s+it|contradicts?|contrary\s+to)\b", raw, re.I):
            ws.contradictions.append({
                "expected": f"{r0['consequent']} = {trig}",
                "observed": f"Contradicting observation stated for `{r0['consequent']}`",
                "revision": (
                    "Retract the unverified nominal assumption: either the threshold/sensor is miscalibrated or faulty, "
                    "or the actual rates/initial quantity differed from stated values."
                ),
            })
        return {"kind": "threshold_deduction", "verified": True, "steps": [step], "derived": {"triggered": trig}}

    return None


# ============================================================================
# 3. NATIVE COGNITIVE ENGINE 071R1 (GENUINE 021R1 COMPOSER + FROZEN HRL)
# ============================================================================

class NativeCognitiveEngine071R1:
    """Genuine NEXUS-021R1 Composer + Frozen HRL Frontier (`005R6/006/007/008/010/015H`) interactive engine."""

    def __init__(self, device: str = "cuda", out_root: Path = ROOT / "runs" / "NEXUS-071R1-NATIVE", allow_online: bool = True):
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
            seed=SEED_071R1,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R1)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn: str | None = None
        self.last_turn_trace: dict[str, Any] | None = None

    def _hrl_select(self, state: dict[str, Any], failed: set[str], goal: str, seed: int) -> tuple[str | None, dict[str, Any]]:
        ready, ids, target, edges, size = comp21.graph(list(CATALOG_071R1), state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071r1-{seed}")
        unreach = self.rt.r9.r7.UNREACH
        choices = [(p["distance"], i) for i, p in enumerate(preds) if 0 < p["distance"] < unreach]
        sel_idx = min(choices)[1] if choices else None
        sel_name = None if sel_idx is None else ready[sel_idx][0]
        return sel_name, {"ready": [c[0] for c in ready], "graph_size": size, "predictions": preds, "selected": sel_name, "calls": cc}

    def _run_local_tool(self, ws: ws71.WorkingState071) -> dict[str, Any]:
        raw = ws.original_prompt
        paths = ws.local_paths
        p0 = paths[0] if paths else "."
        low = raw.lower()
        steps: list[str] = []
        if re.search(r"\bwhere\s+is\s+([A-Za-z_]\w*)", raw, re.I) and paths:
            sym = re.search(r"\bwhere\s+is\s+([A-Za-z_]\w*)", raw, re.I).group(1)
            rep = cpp62.query_cpp_symbol_impact(p0, sym, max_files=5000)
            steps.append(f"Symbol `{sym}` in `{p0}`: risk={rep.get('impact_risk')}, affected={rep.get('total_files_affected')} files ({rep.get('src_files_affected')} src, {rep.get('test_files_affected')} tests).")
        if re.search(r"\blist\s+ctest\b", low):
            rep = sc64.list_cmake_ctests(p0)
            steps.append(f"CTest in `{rep.get('build_dir')}`: {rep.get('total_tests', 0)} tests.")
        if re.search(r"\b(?:propose|sandbox)\s+patch\b", low) and paths:
            cpp_f = next((x for x in paths if x.lower().endswith((".cpp", ".hpp", ".h"))), p0)
            rep = patch63.propose_and_verify_cpp_patch(cpp_f)
            steps.append(f"Sandbox patch `{cpp_f}`: verified={rep.get('verified')}, findings {rep.get('before_findings')}->{rep.get('after_findings')}, diff={rep.get('saved_diff_path')}.")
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

        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        state = ws.capability_readiness_keys()
        computed_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        trace: list[dict[str, Any]] = []
        total_calls = 0

        # Stage 1: HRL Composer selects & executes all reachable relevant computational/deductive contracts
        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_quantities", "quant_result"),
            ("has_conditional_rules", "logic_result"),
            ("is_open_research", "research_result"),
        ]
        active_goals = [g for k, g in producer_goals if k in state]

        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select(state, failed, goal=g, seed=SEED_071R1 + gi * 97)
            total_calls += p_ev["calls"]
            if sel_name is None:
                trace.append({"stage": f"select_{g}", **p_ev})
                continue

            res_obj: dict[str, Any] | None = None
            if sel_name == "dag_schedule_compute":
                sched = dag50.solve_dag_problem(ws.dag_spec)
                res_obj = {"kind": "dag_schedule", "verified": bool(sched.get("feasible")), "steps": [sched.get("json_compact") or sched.get("reason", "")]}
            elif sel_name == "acquired_skill_compute":
                ex = acq65.execute_acquired_formula_offline(raw, self.skill_store)
                if ex:
                    res_obj = {"kind": "acquired_skill", "verified": True, "steps": [f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**" + (f" | {ex['counterfactual']}" if ex.get("counterfactual") else "")]}
            elif sel_name == "local_tool_compute":
                res_obj = self._run_local_tool(ws)
            elif sel_name == "quant_state_compute":
                res_obj = compute_quantitative_world(ws, self.wm_store)
            elif sel_name == "deductive_logic_compute":
                res_obj = compute_deductive_world(ws)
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
            sel_name, p_ev = self._hrl_select(state, failed, goal="final_answer", seed=SEED_071R1 + 500 + si * 31)
            total_calls += p_ev["calls"]
            if sel_name == "contradiction_revision":
                for c in ws.contradictions:
                    ws.revisions.append(c["revision"])
                state["revised_results"] = {"computed": computed_results, "contradictions": ws.contradictions, "revisions": ws.revisions}
                trace.append({"stage": "contradiction_revision", "contradictions": len(ws.contradictions), **p_ev})
            elif sel_name == "grounded_verbalizer":
                if len(computed_results) == 1 and computed_results[0]["kind"] == "dag_schedule":
                    ans_text = computed_results[0]["steps"][0]
                elif computed_results:
                    out_lines: list[str] = []
                    for cr in computed_results:
                        out_lines.extend(cr["steps"])
                    if ws.revisions:
                        out_lines.append("• **Contradiction Detected & Assumption Revised**:")
                        for rv in ws.revisions:
                            out_lines.append(f"  - {rv}")
                    # Preserve any objectives in the ledger that were NOT covered by the computed evidence!
                    combined_text = "\n".join(out_lines)
                    ans_toks = rec70c._content_tokens(combined_text)
                    unresolved_objs = []
                    if len(ws.ledger.objectives) >= 2:
                        for idx, o in enumerate(ws.ledger.objectives, 1):
                            o_toks = rec70c._content_tokens(o.text)
                            overlap = len(o_toks & ans_toks) / max(1, len(o_toks))
                            has_num = bool(re.search(rf"(?:^|\n)\s*{idx}\.", combined_text))
                            if not has_num and overlap < 0.25 and not o.partial_answer:
                                unresolved_objs.append(o)
                    if unresolved_objs:
                        out_lines.append("\n• **Unresolved Objectives (Explicit Uncertainty — No Speculation)**:")
                        for uo in unresolved_objs:
                            out_lines.append(f"  - [{uo.obj_id}]: {uo.text}")
                    ans_text = "\n".join(out_lines)
                else:
                    obj_lines = "\n".join(f"  - [{o.obj_id}]: {o.text}" for o in ws.ledger.objectives)
                    ans_text = (
                        f"[NEXUS-071R1 Native Cognitive Loop | Explicit Uncertainty]\n"
                        f"No verified numerical computation or logical deduction could be derived from the supplied premises for:\n{obj_lines}"
                    )
                state["final_answer"] = ans_text
                trace.append({"stage": "grounded_verbalizer", "produced": "final_answer", **p_ev})
            else:
                break

        contracts_used = [cr["contract"] for cr in computed_results]
        out = {
            "version": "NEXUS-071R1",
            "route": "NEXUS071R1::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if computed_results else "UNCERTAIN",
            "verified": bool(computed_results and all(cr.get("verified") for cr in computed_results)),
            "contracts_composed": contracts_used,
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
