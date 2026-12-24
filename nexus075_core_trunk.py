"""NEXUS-075: Main Cognitive Trunk Rebuilt Around 015IR3 + 021R1 + 019R1.

Architectural Inversion (Owner-Approved):
  - CORE TRUNK: `NEXUS-015IR3` (`EvidenceMemory` on `010` Journal + exact `Index`,
    contradiction quarantine, `POS / NEG / UNKNOWN` logical aggregation, `formal_memory`
    + `notation_map` VM driven by Frozen HRL Frontier).
  - CANDIDATE EXTENSION 1: `NEXUS-021R1` (`graph()` + `Composer.paths()` over Frozen
    `006/007/008/009` HRL Frontier). Plans over a bounded 12-contract catalog (`size <= 16`,
    zero silent truncation) with automatic `Blocked -> failed` replanning.
  - CANDIDATE EXTENSION 2: `NEXUS-019R1` (Compositional Neural Cartography over Frozen
    `005R6` relation memory — verifies factorial rectangle composition `bank[a,v]+bank[u,b]-bank[u,v]`).
  - LATER NUCLEI BUILT AROUND THE TRUNK AS DECLARATIVE `021R1` CONTRACTS (ZERO VETO!):
      * `dag_planner_050`       (050 DAG constraint planner)
      * `causal_scm_069`        (069 general SCM + 015L signed states)
      * `typed_world_073a`      (073A typed-state quantitative & deductive world)
      * `modus_tollens_deduce`  (independent logical deduction — reachable even if grounder fails!)
      * `domain_midi_audio_060r2` (060R2 MIDI/Audio/Vision auditor)
      * `domain_cpp_064`        (064 C++ / Symbol-Impact / CTest bridge)
      * `skill_store_065`       (065 acquired skill store)
      * `advisory_grounder`     (073B / 074R5 strictly advisory — NEVER a dispatcher or veto!)

Zero new weights. Zero retraining. Preserves all frozen historical artifacts untouched.
"""
from __future__ import annotations

import json
from pathlib import Path
import random
import re
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus010 as mem010
import nexus015ir3 as ir3
import nexus019r1 as c19
import nexus021 as base021
import nexus021r1 as c21

# Later nuclei imported strictly as pluggable capabilities AROUND 015IR3 + 021R1
import nexus050_dag_planner as dag050
import nexus055_data_binder as binder55
import nexus069_general_causal as scm069
import nexus071_working_state as ws71
import nexus073a_world as world73a

ROOT = Path(__file__).resolve().parent

# Bounded 12-capability catalog (12 + 2 = 14 <= 16 -> fits natively in 021R1 HRL Frontier size=16!)
# Tuple format: (capability_name, required_state_fields, produced_field)
TRUNK_CATALOG_075: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("evidence_lookup_015ir3", ("scope", "sources"), "certified_evidence"),
    ("epistemic_aggregate_015ir3", ("certified_evidence",), "epistemic_verdict"),
    ("formal_vm_015ir3", ("expression",), "formal_answer"),
    ("cartography_probe_019r1", ("cartography_seed",), "cartography_report"),
    ("advisory_grounder", ("raw_text",), "semantic_hypothesis"),
    ("typed_world_073a", ("raw_text", "semantic_hypothesis"), "world_state_answer"),
    ("modus_tollens_deduce", ("raw_text",), "logical_verdict"),
    ("dag_planner_050", ("raw_text",), "dag_schedule"),
    ("causal_scm_069", ("raw_text",), "causal_verdict"),
    ("domain_midi_audio_060r2", ("media_path",), "media_audit"),
    ("domain_cpp_064", ("cpp_query",), "cpp_audit"),
    ("skill_store_065", ("skill_query",), "skill_answer"),
)


def _select_goal_for_prompt(prompt: str, state: dict[str, Any]) -> str:
    """Identify the native target field requested by the user/caller (host goal declaration, NOT a solver!)."""
    if "goal" in state:
        return str(state["goal"])
    p = prompt.strip()
    lo = p.lower()
    if lo == "skills" or re.fullmatch(r"(?:what\s+is\s+)?[0-9]{1,7}\s*(?:mod|[+*/^\-])\s*[0-9]{1,7}\??", p, flags=re.I) or re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*\s*\(\s*[0-9]{1,7}(?:\s*,\s*[0-9]{1,7})?\s*\)", p):
        state["expression"] = p
        return "formal_answer"
    if "cartography" in lo or lo.startswith("/cartography"):
        state.setdefault("cartography_seed", 190191)
        return "cartography_report"
    if ws71.build_working_state_071(p).dag_spec is not None:
        return "dag_schedule"
    if scm069.parse_general_scm(p) is not None:
        return "causal_verdict"
    if ("every " in lo or "all " in lo) and ("does not " in lo or "doesn't " in lo or "without " in lo) and ("can " in lo or "determine whether" in lo):
        return "logical_verdict"
    return "world_state_answer"


class Nexus075CoreTrunk:
    """Unified TRIL-Nexus Main Trunk: 015IR3 Core + 021R1 Composer + 019R1 Cartography."""

    def __init__(
        self,
        device: str = "cuda",
        checkpoints_dir: Path | None = None,
        advisory_ckpt: Path | None = None,
        seed: int = 75001,
    ):
        self.device_str = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        self.checkpoints_dir = (checkpoints_dir or (ROOT / "runs")).resolve()
        self.seed = seed

        # 1. Initialize actual frozen 021R1 Runtime (loads frozen 005R6, 006, 007, 008, 009, 010, 015G formal_memory)
        self.rt_report: dict[str, Any] = {}
        args_ns = SimpleNamespace(
            device=self.device_str,
            checkpoints=self.checkpoints_dir,
            formal_memory=None,
            batch=8,
            seed=seed,
            smoke=False,
        )
        self.rt = base021.Runtime(args_ns, self.rt_report)
        self.composer = c21.Composer(self.rt)

        # 2. Initialize actual 015IR3 Persistent EvidenceMemory on 010 Journal + exact Index
        self.evidence_memory = ir3.EvidenceMemory(mem010)
        self.wm_store = binder55.WorkingMemoryStore()
        self.advisory_ckpt = advisory_ckpt
        self._advisory_grounder: Any = None
        self.last_trace: dict[str, Any] = {}

    def _get_advisory_grounder(self) -> Any:
        """Lazily load optional advisory neural grounder (073B or 074R5) — NEVER mandatory."""
        if self._advisory_grounder is not None:
            return self._advisory_grounder
        if self.advisory_ckpt is not None and self.advisory_ckpt.exists():
            try:
                import nexus074r5_recovery_model as rec74r5
                self._advisory_grounder = rec74r5.NeuralCognitiveRecoveryInterface074R5(
                    ckpt_path=self.advisory_ckpt, device=self.device_str, recovery_steps=3
                )
                return self._advisory_grounder
            except Exception:
                pass
        # Fallback to validated R4R13 1-bit Academy grounder (073A baseline) or 073B if present
        for rel_p in (
            Path("NEXUS-071R4R13-ACADEMY") / "selected.pt",
            Path("NEXUS-073B-IDENTITY") / "selected_073b.pt",
        ):
            cand = self.checkpoints_dir / rel_p
            if cand.exists():
                import nexus071r4r3_growth_grounder as g3
                self._advisory_grounder = g3.NeuralGrowthRelationalInterfaceR3(ckpt_path=cand, device=self.device_str)
                break
        return self._advisory_grounder

    def record_evidence(self, scope: str, source: str, value: int | None, status: str) -> None:
        """Record certified/observed evidence into 015IR3 EvidenceMemory (010 revisioned journal)."""
        self.evidence_memory.record(scope, source, value, status)

    def lookup_evidence(self, scope: str, source: str) -> tuple[list[tuple[int | None, str]], int | None, bool]:
        """Exact 015IR3 lookup returning `(events, value_or_None, is_quarantined_conflict)`."""
        return self.evidence_memory.lookup(scope, source)

    def run_019r1_cartography_probe(self, seed: int = 190191, max_pairs: int = 12) -> dict[str, Any]:
        """Extension 2 (`NEXUS-019R1`): Live compositional geometry probe over frozen `005R6` relation memory."""
        study, hold, donors, _ = c19.manifest(seed)
        sub_hold = hold[:max_pairs]
        needed_pairs = set(sub_hold)
        for a, b in sub_hold:
            u, v = donors[(a, b)]
            needed_pairs.update([(a, v), (u, b), (u, v)])
        bank = c19.encode(self.rt.r6, sorted(needed_pairs), self.rt.d, bs=8)
        rect_last = c19.rectangles(bank["last"], sub_hold, donors)
        cosines, rel_errs = [], []
        for a, b in sub_hold:
            u, v = donors[(a, b)]
            g = c19.geom(rect_last[(a, b)], bank["last"][(a, b)], bank["last"][(u, v)])
            cosines.append(g["cosine"])
            rel_errs.append(g["relative_to_base"])
        return {
            "extension": "NEXUS-019R1",
            "backbone": "frozen_005R6_soft_corrupt",
            "held_out_pairs_tested": len(sub_hold),
            "mean_rectangle_cosine": round(sum(cosines) / max(1, len(cosines)), 4),
            "mean_relative_to_base": round(sum(rel_errs) / max(1, len(rel_errs)), 4),
            "compositional_geometry_verified": (sum(cosines) / max(1, len(cosines))) >= 0.80,
        }

    def _execute_contract(
        self,
        name: str,
        state: dict[str, Any],
        ev: dict[str, Any],
        *,
        inject_grounder_failure: bool = False,
    ) -> Any:
        """Execute one declarative `021R1` contract backed by `015IR3` `EvidenceMemory`."""
        if name == "evidence_lookup_015ir3":
            scope = str(state["scope"])
            sources = list(state["sources"])
            found: dict[str, dict[str, Any]] = {}
            for src in sources:
                events, val, conflict = self.lookup_evidence(scope, src)
                found[src] = {"events": events, "value": val, "quarantined_conflict": conflict}
            ev["015ir3_lookup_count"] = len(sources)
            return found

        if name == "epistemic_aggregate_015ir3":
            cert = state["certified_evidence"]
            outcomes: list[int] = []
            quarantined: list[str] = []
            for src, info in cert.items():
                if info["quarantined_conflict"]:
                    quarantined.append(src)
                    outcomes.append(ir3.UNKNOWN)
                elif info["value"] is None:
                    outcomes.append(ir3.UNKNOWN)
                else:
                    # Map 015IR3 observed value (2=witness/positive -> POS=3, 16=negative -> NEG=16)
                    outcomes.append(ir3.POS if info["value"] == 2 else ir3.NEG)
            verdict = ir3.aggregate(outcomes)
            label = {ir3.POS: "POSITIVE", ir3.NEG: "NEGATIVE", ir3.UNKNOWN: "UNKNOWN"}[verdict]
            ev["015ir3_verdict"] = label
            ev["quarantined_sources"] = quarantined
            return {"verdict": label, "code": verdict, "quarantined_sources": quarantined, "outcomes": outcomes}

        if name == "formal_vm_015ir3":
            expr = str(state["expression"])
            res = ir3.command(expr, self.rt.mem, self.rt.nt, self.rt.select, 4000000, 15)
            ev["015ir3_vm_status"] = res.get("status")
            if res.get("status") not in ("ANSWER", "OK"):
                raise c21.Blocked(f"015IR3 formal_vm: {res.get('reason', res.get('status'))}")
            return res

        if name == "cartography_probe_019r1":
            seed = int(state.get("cartography_seed", 190191))
            rep = self.run_019r1_cartography_probe(seed=seed, max_pairs=12)
            ev["019r1_cosine"] = rep["mean_rectangle_cosine"]
            return rep

        if name == "advisory_grounder":
            if inject_grounder_failure:
                # Record contradiction/quarantine in 015IR3 EvidenceMemory and block cleanly so 021R1 replans!
                self.record_evidence("advisory_grounder", "hypothesis_check", 2, "grounder_claim_A")
                self.record_evidence("advisory_grounder", "hypothesis_check", 16, "contradicted_claim_B")
                raise c21.Blocked("advisory_grounder quarantined contradiction (zero veto -> 021R1 replan)")
            text = str(state["raw_text"])
            gr = self._get_advisory_grounder()
            if gr is None:
                raise c21.Blocked("advisory_grounder checkpoint unavailable")
            if hasattr(gr, "ground_text"):
                graph = gr.ground_text(text)
            else:
                import nexus071r4r14_engine as eng14
                graph = eng14.ground_long_document(gr, eng14.split_sentences_robust(text))
            edges_list = graph.get("edges", []) if isinstance(graph, dict) else getattr(graph, "edges", [])
            ev["advisory_edges"] = len(edges_list)
            self.record_evidence("advisory_grounder", f"turn:{hash(text) & 0xffff}", 2 if edges_list else None, "advisory_proposal")
            return graph

        if name == "typed_world_073a":
            text = str(state["raw_text"])
            hyp = state["semantic_hypothesis"]
            out = world73a.build_and_simulate_typed_world(text, hyp, self.wm_store)
            if not out:
                raise c21.Blocked("typed_world_073a could not resolve state")
            ev["073a_solved"] = True
            return out

        if name == "modus_tollens_deduce":
            text = str(state["raw_text"])
            # Independent deductive evaluation (works even when advisory_grounder failed/blocked!)
            m_rule = re.search(r"\b(?:every|all)\s+([A-Za-z0-9\s\-]+?)\s+(?:possess(?:es)?|has|have|wear(?:s)?|carry|carries|hold(?:s)?)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;]", text, flags=re.I)
            m_neg = re.search(r"\b([A-Z][a-z]+)\s+(?:does\s+not|doesn't|never)\s+(?:possess|have|wear|carry|hold)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;\?]", text)
            if m_rule and m_neg:
                subj_cls = m_rule.group(1).strip()
                prop_req = m_rule.group(2).strip().lower()
                ent = m_neg.group(1).strip()
                prop_neg = m_neg.group(2).strip().lower()
                if prop_req in prop_neg or prop_neg in prop_req:
                    self.record_evidence("deduction", f"modus_tollens:{ent}", 16, f"not_{subj_cls}")
                    return {
                        "rule": f"∀x ({subj_cls}(x) -> {prop_req}(x))",
                        "premise": f"¬{prop_req}({ent})",
                        "conclusion": f"No — by Modus Tollens, {ent} CANNOT be a {subj_cls}.",
                    }
            raise c21.Blocked("no modus tollens structure found")

        if name == "dag_planner_050":
            text = str(state["raw_text"])
            prob = ws71.build_working_state_071(text).dag_spec
            if prob is None:
                raise c21.Blocked("not a DAG scheduling problem")
            res = dag050.solve_dag_problem(prob)
            if not res or not res.get("feasible"):
                raise c21.Blocked("DAG schedule infeasible")
            return res.get("json_compact") or res

        if name == "causal_scm_069":
            text = str(state["raw_text"])
            parsed = scm069.parse_general_scm(text)
            if parsed is None:
                raise c21.Blocked("SCM representation unavailable for prompt")
            solved = scm069.solve_general_scm(parsed)
            return scm069.format_general_scm_answer(solved, parsed)

        if name == "domain_midi_audio_060r2":
            mp = Path(str(state["media_path"]))
            if not mp.exists():
                raise c21.Blocked(f"media path not found: {mp}")
            import nexus060r2_midi_audio as ma60
            return ma60.audit_midi(str(mp)) if mp.suffix.lower() in (".mid", ".midi") else ma60.audit_audio(str(mp))

        if name == "domain_cpp_064":
            raise c21.Blocked("cpp_query requires explicit project path")

        if name == "skill_store_065":
            raise c21.Blocked("skill_query not matched in local store")

        raise RuntimeError(f"Unregistered contract: {name}")

    def compose(
        self,
        goal: str,
        initial_state: dict[str, Any],
        *,
        mode: str = "neural",  # "neural" (actual 021R1 Frozen HRL Frontier) | "random" (ablation control)
        max_cycles: int = 8,
        seed: int | None = None,
        inject_grounder_failure: bool = False,
        fallback_goals: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Run actual `021R1` `Composer` (Frozen `006/007/009` HRL Frontier) over `TRUNK_CATALOG_075`."""
        t0 = time.perf_counter()
        use_seed = self.seed if seed is None else seed
        rng = random.Random(use_seed)
        r = self.rt.r9

        state = dict(initial_state)
        failed: set[str] = set()
        events: list[dict[str, Any]] = []
        total_calls = 0
        active_goal = goal
        goal_queue = [goal, *fallback_goals]
        goal_idx = 0
        stop = "budget"

        for cycle in range(max_cycles):
            active_goal = goal_queue[goal_idx]
            if active_goal in state:
                stop = "resolved"
                break

            catalog = list(TRUNK_CATALOG_075)
            rng.shuffle(catalog)
            ready, ids, target, edges, size = c21.graph(catalog, state, failed, active_goal, use_seed + 1009 * cycle)
            if not ready:
                if goal_idx + 1 < len(goal_queue):
                    goal_idx += 1
                    continue
                stop = "no_ready_capability"
                break

            # Actual 021R1 Frozen HRL Frontier (006/007/009) reachability prediction!
            predictions, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"075-{cycle}")
            total_calls += cc

            if mode == "neural":
                choices = [(x["distance"], i) for i, x in enumerate(predictions) if 0 < x["distance"] < r.r7.UNREACH]
                selected = min(choices)[1] if choices else None
            else:
                selected = rng.randrange(len(ready))

            # Ground-truth graph distance purely for diagnostic scoring (never used in selection!)
            teacher_dist = {c[0]: r.r7.teacher(edges, ids[c[0]])[r.IDX[target]] for c in ready}
            ev: dict[str, Any] = {
                "cycle": cycle,
                "goal": active_goal,
                "graph_size": size,
                "ready": [c[0] for c in ready],
                "failed": sorted(failed),
                "predictions": predictions,
                "selected": None if selected is None else ready[selected][0],
                "controller_calls": cc,
                "teacher_dist_diag": teacher_dist,
            }
            events.append(ev)

            if selected is None:
                if goal_idx + 1 < len(goal_queue):
                    goal_idx += 1
                    continue
                stop = "no_supported_plan"
                break

            cap_name, _, out_field = ready[selected]
            try:
                state[out_field] = self._execute_contract(
                    cap_name, state, ev, inject_grounder_failure=inject_grounder_failure
                )
                ev["produced"] = out_field
            except c21.Blocked as exc:
                failed.add(cap_name)
                ev["blocked"] = str(exc)

        if active_goal in state:
            stop = "resolved"

        trace = {
            "version": "NEXUS-075-TRUNK",
            "mode": mode,
            "requested_goal": goal,
            "resolved_goal": active_goal if active_goal in state else None,
            "status": stop,
            "result": state.get(active_goal),
            "failed_capabilities": sorted(failed),
            "controller_calls": total_calls,
            "events": events,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }
        self.last_trace = trace
        return trace

    def handle_prompt(self, prompt: str, *, mode: str = "neural") -> dict[str, Any]:
        """Unified interactive entry point routed strictly through `015IR3` + `021R1` HRL Frontier."""
        state: dict[str, Any] = {"raw_text": prompt}
        goal = _select_goal_for_prompt(prompt, state)
        # Always allow independent logical deduction as fallback goal if world/grounder blocks (zero parser veto!)
        fallbacks: tuple[str, ...] = ("logical_verdict",) if goal == "world_state_answer" else ()
        return self.compose(goal, state, mode=mode, fallback_goals=fallbacks)
