"""NEXUS-068: Closed-Loop HRL Frontier Cognitive Controller (`SELECT -> EXECUTE -> VERIFY_OBJECTIVE -> REPLAN`).

Reuses NEXUS-067 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
domain vocabularies, zero brute-force training, strictly read-only on user source files):
  1. Soft Structural Evidence (`nexus068_cognitive_loop.extract_soft_evidence_068`):
       Eliminates the parser-as-silent-veto (Rule 5) so Frozen `HRL Frontier` receives domain-agnostic
       propositional/causal structure (`Laboratory`, `Factory`, `Power Grid`, `Network Servers`, etc.).
  2. Independent Objective Alignment Verifier (`verify_objective_alignment`):
       Evaluates every candidate answer against the ORIGINAL user prompt objective — rejecting shallow
       legacy `MULTI_QUESTION_NATIVE` fragmentation or unrelated `HRL_FRONTIER_ALGOIR_CODE` misfires!
  3. In-Turn Autonomous Re-Planning (`REPLAN`):
       If verification fails, HRL Frontier blocks the rejected path inside the SAME turn and either
       re-routes to `CAUSAL_WORLD_LOGIC` or emits an honest epistemic gap report (never leaking
       broken SQuAD2 subquestion fragments to the user).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import nexus065_skill_acquisition as acq65
import nexus066_causal_logic as logic66
import nexus066_chat as base066
import nexus067_chat as base067
import nexus067_frontier_selector as sel67
import nexus068_cognitive_loop as loop68

ROOT = Path(__file__).resolve().parent


def _build_unified_tril_068(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base067._build_unified_tril_067(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
        skills_store_path=skills_store_path,
    )
    selector: sel67.FrontierCompetenceSelector = base_tril.frontier_selector
    prev_frontier_handle = base_tril.handle_turn

    def _cognitive_loop_handle(
        text: str,
        allow_web: bool | None = None,
        _is_retry: bool = False,
        _blocked: set[str] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        blocked = set(_blocked or set())

        # Stage 1: Soft Structural Evidence Extraction (NO parser veto!)
        adv = loop68.extract_soft_evidence_068(
            raw,
            last_turn_trace=getattr(base_tril, "last_turn_trace", None),
            skill_store=getattr(base_tril, "skill_store", None),
        )

        # Stage 2: Frozen HRL Frontier Selection (`HRL_FRONTIER_NEURAL` on CUDA)
        sel = selector.select(adv["signals"], blocked=blocked)
        plan: list[str] = sel["plan"]

        # Stage 3: Execute selected competence (use general structural causal spec if CAUSAL_WORLD_LOGIC selected!)
        if plan == ["CAUSAL_WORLD_LOGIC"] and adv.get("causal_spec") is not None:
            spec = adv["causal_spec"]
            sol = logic66.solve_causal_world_model(spec, frontier=getattr(base_tril, "frontier", None))
            ans = (
                f"[HRL Frontier Selected: `CAUSAL_WORLD_LOGIC` | {sel['mode']} | "
                f"parser={spec.get('parser_mode', 'GENERAL')} | {sel['elapsed_seconds']}s]\n"
                + logic66.format_causal_logic_answer(sol, spec)
            )
            res: dict[str, Any] = {
                "route": "FRONTIER::CAUSAL_WORLD_LOGIC",
                "verdict": "PROVEN" if sol.get("refuted") else "CONSISTENT",
                "verified": True,
                "frontier_mode": sel["mode"],
                "frontier_plan": plan,
                "report": sol,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }
        else:
            res = prev_frontier_handle(raw, allow_web=allow_web, _is_retry=_is_retry, _blocked=blocked)
            res["frontier_mode"] = sel["mode"]
            if "frontier_plan" not in res:
                res["frontier_plan"] = plan or ["LEGACY_UNIFIED_FALLBACK"]

        # Stage 4: Independent Objective Alignment Verification (against ORIGINAL user prompt!)
        obj_ver = loop68.verify_objective_alignment(raw, res, adv)
        res["objective_verification"] = obj_ver
        res["replanned"] = False

        # Stage 5: In-Turn Autonomous Re-Planning if Objective Verification REJECTED the result!
        if not obj_ver["objective_ok"]:
            rejected_route = str(res.get("route", "UNKNOWN"))
            reason = obj_ver["reason"]

            # Attempt recovery via general structural causal solver if causal structure was detected
            if adv.get("causal_spec") is not None and "CAUSAL_WORLD_LOGIC" not in blocked:
                spec = adv["causal_spec"]
                sol = logic66.solve_causal_world_model(spec, frontier=getattr(base_tril, "frontier", None))
                ans = (
                    f"[HRL Frontier In-Turn Replan | rejected `{rejected_route}` ({reason}) -> `CAUSAL_WORLD_LOGIC` | {sel['mode']}]\n"
                    + logic66.format_causal_logic_answer(sol, spec)
                )
                res = {
                    "route": "FRONTIER::CAUSAL_WORLD_LOGIC",
                    "verdict": "PROVEN" if sol.get("refuted") else "CONSISTENT",
                    "verified": True,
                    "frontier_mode": sel["mode"],
                    "frontier_plan": ["CAUSAL_WORLD_LOGIC"],
                    "replanned": True,
                    "rejected_route": rejected_route,
                    "report": sol,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": ans,
                }
                res["objective_verification"] = loop68.verify_objective_alignment(raw, res, adv)
            else:
                # Honest epistemic boundary: suppress broken MULTI_QUESTION_NATIVE / code misfire!
                res = {
                    "route": "HRL_FRONTIER_EPISTEMIC_BOUNDARY",
                    "verdict": "REJECTED_SHALLOW_FALLBACK",
                    "verified": False,
                    "frontier_mode": sel["mode"],
                    "frontier_plan": ["HRL_FRONTIER_EPISTEMIC_BOUNDARY"],
                    "replanned": True,
                    "rejected_route": rejected_route,
                    "objective_verification": obj_ver,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": (
                        f"[HRL Frontier Objective Verifier | rejected `{rejected_route}` ({reason}) | {sel['mode']}]\n"
                        "I intercepted and rejected a shallow fallback decomposition (`MULTI_QUESTION_NATIVE` / unrelated code) "
                        "because it failed to satisfy your original multi-part / analytical objective.\n"
                        f"• Detected structural signals: conditional_clauses={adv.get('cond_count', 0)}, "
                        f"numbered_parts={adv.get('numbered_parts', 0)}, causal_intent={adv.get('has_causal_reasoning_intent')}.\n"
                        "• Missing competence: I could not extract a complete formal world graph from this phrasing yet. "
                        "Please state the entities, causal rules (`Whenever X ..., Y ...`), and initial observations explicitly."
                    ),
                }

        if not _is_retry:
            base_tril.prev_user_turn = raw
            base_tril.last_turn_trace = {
                "question": raw,
                "route": str(res.get("route", "UNKNOWN")),
                "competence": (res.get("frontier_plan") or [str(res.get("route", "UNKNOWN"))])[0],
                "verdict": str(res.get("verdict", "")),
            }
        return res

    base_tril.handle_turn = _cognitive_loop_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-068 (Closed-Loop HRL Frontier Cognitive Controller)")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-068-UNIFIED-NATIVE")
    args, unknown = ap.parse_known_args()

    # Forward any zero-GPU CLI flags cleanly to NEXUS-067/066
    if unknown:
        base067.main()
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-068 (Closed-Loop HRL Frontier: SELECT -> EXECUTE -> VERIFY_OBJECTIVE -> REPLAN)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_068(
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
                "version": "NEXUS-068",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "frontier_mode": res.get("frontier_mode"),
                "frontier_plan": res.get("frontier_plan"),
                "objective_verification": res.get("objective_verification"),
                "replanned": res.get("replanned"),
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
