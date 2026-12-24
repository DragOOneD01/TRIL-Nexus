"""NEXUS-070B: Native Cognitive Control & Objective Preservation (Restored NEXUS-021R1 HRL Contract Loop).

Reuses NEXUS-069, NEXUS-021R1 (`graph()`), and Frozen `HRL Frontier` (`006`/`007`/`009`) without
modifying any prior delivered files (zero foreign LLMs, zero prompt-specific fixes, zero new
specialized reasoning engines, zero retraining):
  - Every turn passes through:
      1. `ObjectiveLedger` (preserves original prompt + all explicit/implicit objectives).
      2. 5-State Epistemic Evidence Extraction (`POSITIVE`, `NEGATIVE`, `MISSING`, `PARSER_UNCERTAIN`,
         `UNSUPPORTED_REPRESENTATION` — parser never vetoes!).
      3. `ContractPlanner021R1` driven by Frozen `HRL Frontier` on CUDA (`HRL_FRONTIER_021R1_NEURAL`)
         with explicit 16-node capacity check and `failed`-set exclusion for autonomous replanning.
      4. `authorize_final_response()` — single final-answer authority; no legacy executor
         (`MULTI_QUESTION_NATIVE`, `HRL_FRONTIER_ALGOIR_CODE`, etc.) may self-authorize!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import nexus065_skill_acquisition as acq65
import nexus067_chat as base067
import nexus069_chat as base069
import nexus069_general_causal as scm69
import nexus070b_control as ctrl70b

ROOT = Path(__file__).resolve().parent


def _format_dynamic_causal_limitation(ledger: ctrl70b.ObjectiveLedger, ev_bundle: dict[str, Any]) -> str:
    """Honest, structured explanation of representational limitations for dynamic/feedback causal prompts."""
    feats = ev_bundle.get("unsupported_features", [])
    lines = [
        "[NEXUS-070B HRL Cognitive Controller | Epistemic Boundary: UNSUPPORTED_REPRESENTATION]",
        "I preserved all of your requested objectives and detected a **dynamic causal reasoning problem** that "
        "exceeds my current static monotonic SCM engine (`NEXUS-069`).",
        "",
        "• **Detected Unsupported Representational Primitives**:",
    ]
    desc_map = {
        "signed_negative_feedback_loop": "Signed negative feedback loop (inhibitory causal edges such as active cooling reducing temperature & equilibrium/hysteresis).",
        "multi_timestep_temporal_intervention_t0_t1": "Multi-timestep temporal state transitions (`t0` initial observation jointly constraining worlds with `t1` post-intervention observation).",
        "physical_vs_measured_state_and_sensor_reliability": "Separation of latent physical state vs measured/reported states and sensor-reliability counterfactuals.",
    }
    for f in feats:
        lines.append(f"  - `{f}`: {desc_map.get(f, f)}")

    lines.append(f"\n• **Preserved Objective Ledger ({len(ledger.objectives)} objectives — 0 silently omitted)**:")
    for o in ledger.objectives:
        lines.append(f"  - [{o.obj_id}] ({o.kind}): {o.text} -> **UNRESOLVED (UNSUPPORTED_REPRESENTATION)**")

    lines.append(
        "\n• **Why I refused to delegate to `MULTI_QUESTION_NATIVE`**: Legacy subquestion splitting would drop "
        "imperative objectives and produce ungrounded surface spans. Answering all objectives faithfully requires "
        "the planned Signed Dynamic/Feedback Causal Engine (`NEXUS-070D`)."
    )
    return "\n".join(lines)


def _format_parser_uncertain_report(ledger: ctrl70b.ObjectiveLedger, ev_bundle: dict[str, Any]) -> str:
    ev_c = ev_bundle["evidence"]["causal_model"]
    lines = [
        "[NEXUS-070B HRL Cognitive Controller | Epistemic State: PARSER_UNCERTAIN (No Silent Veto)]",
        f"• Detected causal reasoning cues (`{ev_c.detail}`), but my current static SCM parser could not extract a complete formal graph.",
        f"• **Preserved Objective Ledger ({len(ledger.objectives)} objectives)**:",
    ]
    for o in ledger.objectives:
        lines.append(f"  - [{o.obj_id}]: {o.text} -> **UNRESOLVED (PARSER_UNCERTAIN)**")
    lines.append(
        "• Rather than silently falling back to `MULTI_QUESTION_NATIVE`, I am reporting this parsing uncertainty explicitly. "
        "Restating the entities, causal links (`Whenever X ..., Y ...`), and observations explicitly enables native SCM deduction."
    )
    return "\n".join(lines)


def _build_unified_tril_070b(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
    selection_mode: str = "hrl_frontier",
):
    base_tril = base069._build_unified_tril_069(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
        skills_store_path=skills_store_path,
    )
    planner = ctrl70b.ContractPlanner021R1(frontier=getattr(base_tril, "frontier", None))
    base_tril.contract_planner = planner
    prev_069_handle = base_tril.handle_turn

    def _execute_contract(
        contract_name: str,
        raw: str,
        ledger: ctrl70b.ObjectiveLedger,
        ev_bundle: dict[str, Any],
        allow_web: bool | None,
        _is_retry: bool,
    ) -> dict[str, Any]:
        if contract_name == "dynamic_causal_gap_reporter":
            return {
                "route": "NEXUS070B::DYNAMIC_CAUSAL_LIMITATION",
                "verdict": "UNSUPPORTED_REPRESENTATION",
                "verified": False,
                "answer": _format_dynamic_causal_limitation(ledger, ev_bundle),
            }

        if contract_name == "parser_uncertain_recovery":
            return {
                "route": "NEXUS070B::PARSER_UNCERTAIN_REPORT",
                "verdict": "PARSER_UNCERTAIN",
                "verified": False,
                "answer": _format_parser_uncertain_report(ledger, ev_bundle),
            }

        if contract_name == "static_scm_reasoner" and ev_bundle.get("scm_spec") is not None:
            spec = ev_bundle["scm_spec"]
            sol = scm69.solve_general_scm(spec, frontier=getattr(base_tril, "frontier", None))
            return {
                "route": "NEXUS070B::STATIC_SCM_REASONER",
                "verdict": "PROVEN" if (sol.get("refuted") or sol.get("proven_faulty")) else "CONSISTENT",
                "verified": True,
                "report": sol,
                "answer": scm69.format_general_scm_answer(sol, spec),
            }

        # Reuse validated downstream executors from NEXUS-069 / 067 / 065 / 064 / 060R2 / 055 / 050
        return prev_069_handle(raw, allow_web=allow_web, _is_retry=_is_retry)

    def _cognitive_control_070b(
        text: str,
        allow_web: bool | None = None,
        _is_retry: bool = False,
        forced_failed: set[str] | None = None,
        mode_override: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        eff_mode = mode_override or selection_mode

        # Step 1: Build Immutable Objective Ledger (preserves ALL explicit & implicit objectives)
        ledger = ctrl70b.build_objective_ledger(raw)

        # Step 2: Extract 5-State Epistemic Evidence (NO parser veto!)
        ev_bundle = ctrl70b.extract_epistemic_evidence(
            raw,
            ledger=ledger,
            last_turn_trace=getattr(base_tril, "last_turn_trace", None),
            skill_store=getattr(base_tril, "skill_store", None),
        )

        # Step 3: Build initial 021R1 WorkingState & loop HRL Frontier contract planning with `failed` tracking
        state = planner.build_initial_working_state(ev_bundle, ledger)
        failed: set[str] = set(forced_failed or set())
        execution_trace: list[dict[str, Any]] = []
        final_candidate: dict[str, Any] | None = None
        final_auth: dict[str, Any] | None = None
        chosen_contract: str | None = None

        for step_idx in range(4):  # Bounded cognitive loop (max 3 replans)
            plan_step = planner.plan_next_step(
                state=state,
                failed=failed,
                goal="authorized_response",
                seed=700201 + step_idx,
                selection_mode=eff_mode,
            )
            sel_name = plan_step["selected"]
            if sel_name is None:
                execution_trace.append({"step": step_idx + 1, "planner": plan_step, "action": "NO_REACHABLE_CONTRACT"})
                break

            if sel_name == "objective_authorizer":
                # Second hop of 021R1 composition: authorize candidate_answer against ObjectiveLedger!
                auth = ctrl70b.authorize_final_response(ledger, final_candidate or {}, ev_bundle, chosen_contract or "unknown")
                execution_trace.append({
                    "step": step_idx + 1,
                    "planner": plan_step,
                    "contract": "objective_authorizer",
                    "authorization": auth,
                })
                if auth["authorized"]:
                    final_auth = auth
                    state["authorized_response"] = True
                    break
                # Authorization REJECTED the candidate! Mark the producing contract as FAILED and replan!
                if chosen_contract:
                    failed.add(chosen_contract)
                state.pop("candidate_answer", None)
                final_auth = auth
                continue

            # Execute selected capability contract
            chosen_contract = sel_name
            cand_res = _execute_contract(sel_name, raw, ledger, ev_bundle, allow_web=allow_web, _is_retry=_is_retry)
            final_candidate = cand_res
            state["candidate_answer"] = cand_res
            execution_trace.append({
                "step": step_idx + 1,
                "planner": plan_step,
                "contract": sel_name,
                "candidate_route": cand_res.get("route"),
                "candidate_verdict": cand_res.get("verdict"),
            })

        # Step 4: If all reachable contracts failed authorization, emit explicit epistemic abstention preserving partial verified conclusions
        if not state.get("authorized_response"):
            partial_note = ""
            if final_candidate and final_candidate.get("answer") and final_auth and final_auth.get("covered_count", 0) > 0:
                partial_note = f"\n• **Preserved Partial Output (Unverified)**: {str(final_candidate['answer'])[:280]}"
            unresolved_lines = "\n".join(f"  - [{o.obj_id}]: {o.text} ({o.status})" for o in ledger.objectives)
            ans = (
                f"[NEXUS-070B Cognitive Controller | Explicit Epistemic Abstention | failed={sorted(failed)}]\n"
                f"• Authorization gate rejected incomplete/legacy output: `{final_auth.get('reason') if final_auth else 'no reachable contract'}`.\n"
                f"• **Preserved Objectives ({len(ledger.objectives)})**:\n{unresolved_lines}{partial_note}"
            )
            out = {
                "route": "NEXUS070B::EXPLICIT_EPISTEMIC_ABSTENTION",
                "verdict": "ABSTAINED_OBJECTIVE_UNMET",
                "verified": False,
                "selected_contract": chosen_contract,
                "failed_contracts": sorted(failed),
                "objective_ledger": ledger.to_dict(),
                "epistemic_evidence": {k: v.to_dict() for k, v in ev_bundle["evidence"].items()},
                "authorization": final_auth,
                "execution_trace": execution_trace,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }
        else:
            out = dict(final_candidate or {})
            out["selected_contract"] = chosen_contract
            out["failed_contracts"] = sorted(failed)
            out["objective_ledger"] = ledger.to_dict()
            out["epistemic_evidence"] = {k: v.to_dict() for k, v in ev_bundle["evidence"].items()}
            out["authorization"] = final_auth
            out["execution_trace"] = execution_trace
            out["elapsed_seconds"] = round(time.perf_counter() - t0, 4)

        if not _is_retry:
            base_tril.prev_user_turn = raw
            base_tril.last_turn_trace = {
                "question": raw,
                "route": str(out.get("route", "UNKNOWN")),
                "competence": str(chosen_contract or "UNKNOWN"),
                "verdict": str(out.get("verdict", "")),
            }
        return out

    base_tril.handle_turn = _cognitive_control_070b
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-070B (Native 021R1 HRL Cognitive Control & Objective Preservation)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--skills-store", type=Path, default=acq65.SKILLS_STORE_PATH)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-070B-NATIVE-CONTROL")
    args, unknown = ap.parse_known_args()

    if unknown:
        base067.main()
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-070B (Restored 021R1 HRL Contract Planner + Objective Ledger + 5-State Epistemic Control)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_070b(
            router_ckpt=args.router_ckpt,
            code_ckpt=args.code_ckpt,
            hlr_ckpt=args.hlr_ckpt,
            device=args.device,
            journal_path=test_journal if args.test else live_journal,
            profile_path=test_profiles if args.test else live_profiles,
            allow_online=not args.offline,
            skills_store_path=args.skills_store,
        )
    finally:
        sys.stdout = orig_stdout

    if args.once is not None:
        res = tril.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            clean = {
                "version": "NEXUS-070B",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "selected_contract": res.get("selected_contract"),
                "failed_contracts": res.get("failed_contracts"),
                "objective_ledger": res.get("objective_ledger"),
                "authorization": res.get("authorization"),
                "execution_trace": res.get("execution_trace"),
                "elapsed_seconds": res.get("elapsed_seconds"),
                "answer": res.get("answer"),
            }
            print(json.dumps(clean, ensure_ascii=False))
        else:
            print(res.get("answer", ""))
        return

    import nexus040_unified_native as base040
    import nexus051_project_inspector as insp51
    import nexus055_chat as base055

    if args.test or not args.interactive:
        base055.run_tests_055(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        tril.profile_store = insp51.ProjectProfileStore(live_profiles)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
