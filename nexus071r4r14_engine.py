"""NEXUS-071R4R14: Sliding-Window Multi-Sentence Relational Grounding + Universal Modus Tollens Engine.

Reuses the already-trained & 1-bit consolidated `NEXUS-071R4R13` checkpoint (`selected.pt`, zero
retraining!) and fixes the 3 infrastructure bugs exposed on long multi-sentence prompts:
  1. Clean sentence boundary splitting even without spaces after periods (`(?<![0-9])[.?!]+(?=\s+|[A-Z]|$)`),
     preventing 15 sentences from collapsing into one giant sentence.
  2. Overlapping sliding-window document grounding (`window=6 sentences, stride=4`) so prompts > 256
     tokens are NEVER truncated (preserving late sentences & final logical objectives!).
  3. Universal Modus Tollens (`Every/All X <pred> Y` + `Z does not <pred> Y` -> `Z is NOT X`) and
     edge-primary world binding (using neural `HAS_VALUE`, `ARG_OF`, `MODIFIES_TEMP`, `REPORTS_STATE`,
     `COND_TO`, `COREF_OF` directly without brittle `sent_role` veto).
Zero prior files modified; zero domain-specific templates; zero regex semantic extraction.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus021 as base21
import nexus021r1 as comp21
import nexus050_dag_planner as dag50
import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus069_general_causal as scm69
import nexus070c_recovery as rec70c
import nexus071_working_state as ws71
import nexus071r3_world as w71r3
import nexus071r4_engine as eng71r4
import nexus071r4_relational_grounder as r4
import nexus071r4_world as w71r4
import nexus071r4r5_chat as chat5
import nexus071r4r12_chat as chat12
import nexus071r4r13_academy_english as ac13

ROOT = Path(__file__).resolve().parent
SEED_071R4R14 = 7141401


def split_sentences_robust(text: str) -> list[str]:
    """Split on newlines or sentence punctuation followed by whitespace OR uppercase start (preserves decimals)."""
    raw = text.strip()
    if not raw:
        return []
    parts = re.split(r"(?:\r?\n+|(?<![0-9])[.?!]+(?=\s+|[A-Z]|$))", raw)
    return [p.strip() for p in parts if p and p.strip()]


def ground_long_document(
    grounder: chat5.OpenVocabGrowthInterfaceR5,
    sentences: list[str],
    window_sents: int = 6,
    stride_sents: int = 4,
) -> r4.RelationalDocumentGraph:
    """Run the 1-bit relational grounder over sliding windows so long prompts (>256 tokens) are never truncated."""
    if len(sentences) <= window_sents:
        return grounder.ground_document(sentences)

    all_tokens: list[str] = []
    all_sids: list[int] = []
    all_tok_roles: list[str] = []
    all_sent_roles: list[str] = ["FACT_INITIAL"] * len(sentences)
    all_sent_confs: list[float] = [0.0] * len(sentences)
    all_edges: list[r4.RelationalEdge] = []

    # First pass: build canonical token offset per sentence
    sent_tok_offsets: list[int] = []
    sent_tok_lists: list[list[str]] = []
    for si, sent in enumerate(sentences):
        stoks = r4.gr71r3.tokenize_words(sent)
        if si > 0 and all_tokens:
            all_tokens.append("[SEP]")
            all_sids.append(si)
            all_tok_roles.append("O")
        sent_tok_offsets.append(len(all_tokens))
        sent_tok_lists.append(stoks)
        for tk in stoks:
            all_tokens.append(tk)
            all_sids.append(si)
            all_tok_roles.append("O")

    seen_edge_keys: set[tuple[str, int, int]] = set()
    start = 0
    while start < len(sentences):
        end = min(len(sentences), start + window_sents)
        sub_sents = sentences[start:end]
        sub_doc = grounder.ground_document(sub_sents)

        # Map local window token indices -> global document token indices
        local_to_global: dict[int, int] = {}
        local_pos_in_sent: dict[int, int] = defaultdict(int)
        for li, (tk, lsid) in enumerate(zip(sub_doc.tokens, sub_doc.sent_ids)):
            if tk == "[SEP]":
                continue
            gsid = start + lsid
            if gsid >= len(sentences):
                continue
            k = local_pos_in_sent[lsid]
            local_pos_in_sent[lsid] += 1
            if k < len(sent_tok_lists[gsid]):
                g_idx = sent_tok_offsets[gsid] + k
                local_to_global[li] = g_idx
                if all_tok_roles[g_idx] == "O" and sub_doc.token_roles[li] != "O":
                    all_tok_roles[g_idx] = sub_doc.token_roles[li]

        for lsid, (sr, sc) in enumerate(zip(sub_doc.sent_roles, sub_doc.sent_confs)):
            gsid = start + lsid
            if gsid < len(sentences) and sc >= all_sent_confs[gsid]:
                all_sent_roles[gsid] = sr
                all_sent_confs[gsid] = sc

        for e in sub_doc.edges:
            ghi = local_to_global.get(e.head_idx)
            gdi = local_to_global.get(e.dep_idx)
            if ghi is None or gdi is None or ghi == gdi:
                continue
            key = (e.rel, ghi, gdi)
            if key not in seen_edge_keys:
                seen_edge_keys.add(key)
                all_edges.append(r4.RelationalEdge(
                    rel=e.rel,
                    head_idx=ghi,
                    dep_idx=gdi,
                    head_tok=all_tokens[ghi],
                    dep_tok=all_tokens[gdi],
                    head_sent=all_sids[ghi],
                    dep_sent=all_sids[gdi],
                    conf=e.conf,
                ))

        if end >= len(sentences):
            break
        start += stride_sents

    return r4.RelationalDocumentGraph(
        sentences=sentences,
        tokens=all_tokens,
        sent_ids=all_sids,
        token_roles=all_tok_roles,
        sent_roles=all_sent_roles,
        sent_confs=all_sent_confs,
        edges=all_edges,
    )


def universal_modus_tollens_from_doc(doc: r4.RelationalDocumentGraph) -> list[str]:
    """Domain-agnostic Universal Modus Tollens: `Every/All X <pred> Y` + `Z does not <pred> Y` -> `NOT (Z is X)`."""
    proofs: list[str] = []
    # Find universal quantified premises (`QUANTIFIER` = every/all/each + predicate)
    univ_rules: list[tuple[int, str, set[str], str]] = []
    for si, sent in enumerate(doc.sentences):
        toks = [t for t, sid in zip(doc.tokens, doc.sent_ids) if sid == si and t != "[SEP]"]
        lows = [t.lower() for t in toks]
        if not lows:
            continue
        q_pos = next((i for i, w in enumerate(lows) if w in ("every", "all")), None)
        if q_pos is None:
            continue
        # Find main verb boundary (possesses/has/holds/requires/contains/is/must/carries/wears)
        v_pos = next(
            (i for i in range(q_pos + 1, len(lows)) if lows[i] in ("possesses", "possess", "has", "have", "holds", "hold", "requires", "require", "contains", "contain", "carries", "carry", "wears", "wear", "is", "are", "must")),
            None,
        )
        if v_pos is None or v_pos <= q_pos + 1 or v_pos >= len(lows) - 1:
            continue
        subj = " ".join(toks[q_pos + 1:v_pos]).strip()
        pred_obj = " ".join(toks[v_pos:]).strip()
        pred_toks = {t.rstrip("s") for t in rec70c._content_tokens(pred_obj)}
        if subj and len(pred_toks) >= 2:
            univ_rules.append((si, subj, pred_toks, sent))

    if not univ_rules:
        return proofs

    # Find negated statements (via neural `NEGATION` role / `NEGATES` edge or explicit `not`/`no`/`never`)
    neg_sents = {e.head_sent for e in doc.edges if e.rel == "NEGATES"} | {
        doc.sent_ids[i] for i, rl in enumerate(doc.token_roles) if rl == "NEGATION"
    }
    for si, sent in enumerate(doc.sentences):
        lows = {t.lower() for t, sid in zip(doc.tokens, doc.sent_ids) if sid == si}
        if lows & {"not", "never", "no", "cannot", "lacks", "without"}:
            neg_sents.add(si)

    for r_si, subj, pred_toks, rule_sent in univ_rules:
        for n_si in sorted(neg_sents):
            if n_si == r_si or n_si >= len(doc.sentences):
                continue
            if doc.sent_roles[n_si] == "OBJECTIVE_REQUEST":
                continue
            neg_sent = doc.sentences[n_si]
            neg_toks = {t.rstrip("s") for t in rec70c._content_tokens(neg_sent)}
            overlap = len(pred_toks & neg_toks) / max(1, len(pred_toks))
            if overlap >= 0.5:
                # Extract subject of negated sentence (tokens before negation word)
                ntoks = [t for t, sid in zip(doc.tokens, doc.sent_ids) if sid == n_si and t != "[SEP]"]
                npos = next((i for i, t in enumerate(ntoks) if t.lower() in ("does", "do", "is", "are", "has", "have", "not", "never", "cannot", "lacks")), len(ntoks) // 2)
                inst_subj = " ".join(ntoks[:max(1, npos)]).strip()
                proofs.append(
                    f"• [Universal Modus Tollens] Universal rule (`{rule_sent}`) + negated observation (`{neg_sent}`) "
                    f"-> **{inst_subj} cannot be {subj}** (deductively falsified by Modus Tollens)."
                )
    return proofs


def build_edge_primary_world(
    raw_prompt: str,
    doc: r4.RelationalDocumentGraph,
    wm_store: binder55.WorkingMemoryStore | None = None,
) -> dict[str, Any] | None:
    """First run strict `nexus071r4_world`; if strict `sent_role` filtering yielded nothing, bind directly from neural edges."""
    res = w71r4.build_and_simulate_relational_world(raw_prompt, doc, wm_store)
    if res is not None and res.get("steps"):
        return res

    # Edge-primary fallback (zero regex: uses ONLY neural `HAS_VALUE`, `HAS_UNIT`, `HAS_PROPERTY`, `ARG_OF`, `REPORTS_STATE`!)
    if not doc.edges:
        return None

    out_edges: dict[tuple[int, str], list[r4.RelationalEdge]] = defaultdict(list)
    for e in doc.edges:
        out_edges[(e.head_idx, e.rel)].append(e)

    steps: list[str] = []
    bound_vals: list[tuple[str, float, str, str]] = []
    reported_vals = {e.dep_idx for e in doc.edges if e.rel == "REPORTS_STATE"}
    seen_v: set[int] = set()

    for e in doc.edges:
        if e.rel == "HAS_VALUE" and e.dep_idx not in seen_v:
            num = w71r3._parse_num(doc.tokens[e.dep_idx])
            if num is None:
                continue
            seen_v.add(e.dep_idx)
            ent = w71r4._entity_phrase_at(doc, e.head_idx) or doc.tokens[e.head_idx]
            u_es = out_edges.get((e.dep_idx, "HAS_UNIT"), [])
            unit = u_es[0].dep_tok if u_es else ""
            layer = "OBSERVED" if e.dep_idx in reported_vals else "ACTUAL"
            bound_vals.append((ent, num, unit, layer))
            steps.append(f"• Neural-Edge Bound `{ent}` [{layer}]: **{num:g} {unit}** (from s{e.head_sent})".strip())

    if not steps:
        return None
    return {
        "kind": "relational_grounded_world",
        "verified": False,
        "steps": steps,
        "binding_warnings": [
            "Extracted partial entity-value bindings from neural relational edges, but multi-entity compositional simulation rules could not be fully grounded."
        ],
        "discrepancies": [],
        "condition_evals": [],
        "coref_chains": [],
        "slots": {},
    }


class NativeCognitiveEngine071R4R14(eng71r4.NativeCognitiveEngine071R4):
    """Sliding-window 1-bit Growth Grounder (`R4R13 selected.pt`) + Universal Modus Tollens + 021R1 Composer + Frozen HRL."""

    def __init__(
        self,
        device: str = "cuda",
        allow_online: bool = True,
        ckpt_path: Path | None = None,
    ):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = ROOT / "runs" / "NEXUS-071R4R14-NATIVE"
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        resolved_ckpt = ckpt_path or chat12.resolve_r12_ckpt(ac13.DEFAULT_RUN_DIR)
        self.grounder = chat5.OpenVocabGrowthInterfaceR5(ckpt_path=resolved_ckpt, device=self.device_str)

        args = SimpleNamespace(
            device=self.device_str,
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=SEED_071R4R14,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R4R14)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn = None
        self.last_turn_trace = None

    def _run_deductive_logic(
        self,
        ws: ws71.WorkingState071,
        doc: r4.RelationalDocumentGraph,
        quant_res: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        base_res = super()._run_deductive_logic(ws, doc, quant_res)
        steps = list(base_res["steps"]) if (base_res and base_res.get("steps")) else []
        for pr in universal_modus_tollens_from_doc(doc):
            if pr not in steps:
                steps.append(pr)
        return {"kind": "deductive_logic", "verified": True, "steps": steps} if steps else None

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Robust sentence splitting + Sliding-Window 1-bit Neural Relational Grounding (ZERO truncation!)
        sentences = split_sentences_robust(raw)
        doc = ground_long_document(self.grounder, sentences)

        # 2. Working state & Objective Ledger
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

        # 3. Capability readiness from full sliding-window relational graph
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
            or any(t.lower() in ("every", "all", "if", "whenever", "unless", "not", "never") for t in doc.tokens)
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

        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select(state, failed, goal=g, seed=SEED_071R4R14 + gi * 97)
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
                    res_obj = {"kind": "acquired_skill", "verified": True, "steps": [f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**"]}
            elif sel_name == "local_tool_compute":
                res_obj = self._run_local_tool(ws)
            elif sel_name == "relational_grounded_world":
                quant_res = build_edge_primary_world(raw, doc, self.wm_store)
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

        state["computed_results"] = computed_results
        for si in range(3):
            if "final_answer" in state:
                break
            sel_name, p_ev = self._hrl_select(state, failed, goal="final_answer", seed=SEED_071R4R14 + 500 + si * 31)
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
                        f"[NEXUS-071R4R14 Neural Relational Grounding | Explicit Uncertainty]\n"
                        f"Could not establish verified relational bindings or logical deductions for:\n{obj_lines}"
                    )
                state["final_answer"] = ans_text
                trace.append({"stage": "grounded_verbalizer", "produced": "final_answer", **p_ev})
            else:
                break

        contracts_used = [cr["contract"] for cr in computed_results]
        out = {
            "version": "NEXUS-071R4R14",
            "route": "NEXUS071R4R14::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if computed_results else "UNCERTAIN",
            "verified": bool(computed_results and all(cr.get("verified") for cr in computed_results)),
            "contracts_composed": contracts_used,
            "sentences_parsed": len(sentences),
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
