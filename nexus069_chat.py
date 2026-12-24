"""NEXUS-069: Unified 100% Native TRIL-Nexus + General Structural Causal Model (SCM) + Closed-Loop HRL Frontier.

Reuses NEXUS-068 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
domain vocabularies, zero brute-force training, strictly read-only on user source files):
  - Upgrades `CAUSAL_WORLD_LOGIC` inside the Closed-Loop HRL Frontier Controller (`SELECT -> EXECUTE ->
    VERIFY_OBJECTIVE -> REPLAN`) to `nexus069_general_causal.solve_general_scm()`:
      • Multi-cause `AND` / `OR` causal rules (e.g., `(Press AND Welder) -> Cooling`!)
      • Multi-fault cardinality (`exactly one`, `at most one`, `exactly two`, `at most two`, `multi-fault`)
      • Latent confounders / external electrical noise + Pearl `do(disable)` intervention analysis
      • Exact per-entity deductive classification (`PROVEN_FAULTY`, `PROVEN_HEALTHY`, `POSSIBLE`)
        verified through Frozen `HRL Frontier` on CUDA (`HRL_FRONTIER_NEURAL`)!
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
import nexus067_frontier_selector as sel67
import nexus068_chat as base068
import nexus068_cognitive_loop as loop68
import nexus069_general_causal as scm69

ROOT = Path(__file__).resolve().parent


def _build_unified_tril_069(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base068._build_unified_tril_068(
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
    prev_loop_handle = base_tril.handle_turn

    def _scm_cognitive_loop_handle(
        text: str,
        allow_web: bool | None = None,
        _is_retry: bool = False,
        _blocked: set[str] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        blocked = set(_blocked or set())

        # Stage 1: Soft Structural Evidence + General SCM Parser (supports AND/OR, multi-fault, confounders)
        adv = loop68.extract_soft_evidence_068(
            raw,
            last_turn_trace=getattr(base_tril, "last_turn_trace", None),
            skill_store=getattr(base_tril, "skill_store", None),
        )
        scm_spec = scm69.parse_general_scm(raw)
        if scm_spec is not None:
            adv["signals"]["has_causal_model"] = "1"
            adv["scm_spec"] = scm_spec
            adv["has_causal_reasoning_intent"] = True
        else:
            adv["scm_spec"] = None

        # Stage 2: Frozen HRL Frontier Selection (`HRL_FRONTIER_NEURAL` on CUDA)
        sel = selector.select(adv["signals"], blocked=blocked)
        plan: list[str] = sel["plan"]

        # Stage 3: Execute General SCM if HRL Frontier activated CAUSAL_WORLD_LOGIC
        if plan == ["CAUSAL_WORLD_LOGIC"] and adv.get("scm_spec") is not None:
            spec = adv["scm_spec"]
            sol = scm69.solve_general_scm(spec, frontier=getattr(base_tril, "frontier", None))
            ans = (
                f"[HRL Frontier Selected: `CAUSAL_WORLD_LOGIC` | {sel['mode']} | "
                f"parser={spec.get('parser_mode', 'GENERAL_SCM_069')} | {sel['elapsed_seconds']}s]\n"
                + scm69.format_general_scm_answer(sol, spec)
            )
            res: dict[str, Any] = {
                "route": "FRONTIER::CAUSAL_WORLD_LOGIC",
                "verdict": "PROVEN" if (sol.get("refuted") or sol.get("proven_faulty")) else "CONSISTENT",
                "verified": True,
                "frontier_mode": sel["mode"],
                "frontier_plan": plan,
                "report": sol,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }
            res["objective_verification"] = loop68.verify_objective_alignment(raw, res, adv)
            res["replanned"] = False
            if not _is_retry:
                base_tril.prev_user_turn = raw
                base_tril.last_turn_trace = {
                    "question": raw,
                    "route": res["route"],
                    "competence": "CAUSAL_WORLD_LOGIC",
                    "verdict": res["verdict"],
                }
            return res

        # Otherwise delegate to NEXUS-068 closed-loop controller (preserving objective verification & replanning!)
        return prev_loop_handle(raw, allow_web=allow_web, _is_retry=_is_retry, _blocked=blocked)

    base_tril.handle_turn = _scm_cognitive_loop_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-069 (General SCM AND/OR Multi-Fault + Closed-Loop HRL Frontier)")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-069-UNIFIED-NATIVE")
    args, unknown = ap.parse_known_args()

    if unknown:
        base067.main()
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-069 (General SCM AND/OR Multi-Fault + Closed-Loop HRL Frontier + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_069(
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
                "version": "NEXUS-069",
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
