"""NEXUS-066: Unified 100% Native TRIL-Nexus + Causal-World/Modus-Tollens Reasoner + Metacognitive Self-Correction.

Reuses NEXUS-065 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded
answers, strictly read-only on user source files):
  1. General Propositional / Causal-World & Intervention Reasoner (`CAUSAL_WORLD_LOGIC_REASONER`):
       Solves arbitrary finite diagnostic systems (`A, B, C` or `P, Q, R, S` etc.) with Modus Tollens,
       consistent world enumeration, optimal experiments, and exhaustive indistinguishability proofs.
  2. Metacognitive Self-Correction (`METACOGNITIVE_SELF_CORRECTION`):
       Tracks `last_turn_trace` (`question`, `route`, `verdict`); when the user reports an unrelated or
       wrong answer and asks TRIL to diagnose why & reconsider, TRIL inspects its own trace, blocks the
       misfired route, and re-solves the original question natively (never searching the web for the complaint!).
  3. Code-Router Guard:
       Prevents `HRL_FRONTIER_ALGOIR_CODE` from hijacking non-programming logic/reasoning prompts that
       merely contain English words like `minimum` or `distinct`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus057_chat as base057
import nexus058_chat as base058
import nexus058_dynamic_auditor as dyn58
import nexus059_chat as base059
import nexus059r2_chat as base059r2
import nexus060_chat as base060
import nexus060_multimodal as mm60
import nexus060r1_midi_audio as midi60r1
import nexus060r2_chat as base060r2
import nexus060r2_midi as midi60r2
import nexus061_chat as base061
import nexus061_gap_analyzer as gap61
import nexus062_chat as base062
import nexus062_cpp_bridge as cpp62
import nexus063_chat as base063
import nexus063_sandbox_patcher as patch63
import nexus063r1_toolchain as tc63r1
import nexus064_chat as base064
import nexus064_scale_bridge as sc64
import nexus065_chat as base065
import nexus065_skill_acquisition as acq65
import nexus066_causal_logic as logic66

ROOT = Path(__file__).resolve().parent

META_CORRECTION_RE = re.compile(
    r"\b(?:"
    r"(?:previous|last)\s+answer\s+(?:is|was)\s+(?:unrelated|wrong|incorrect|off[\s-]?topic)"
    r"|unrelated\s+to\s+my\s+question"
    r"|reconsider\s+(?:my|the)\s+original\s+question"
    r"|identify\s+why\s+you\s+(?:selected|chose|picked|gave)"
    r"|why\s+did\s+you\s+(?:select|choose|pick|give)\s+that\s+(?:algorithm|code|answer)"
    r"|do\s+not\s+generate\s+unrelated\s+code"
    r"|nu\s+are\s+legatura|raspuns(?:ul)?\s+(?:anterior|tau)\s+(?:e|este)\s+gresit|reconsidera\s+intrebarea"
    r")\b",
    re.I,
)

EXPLICIT_CODE_INTENT_RE = re.compile(
    r"\b(?:code|python|c\+\+|cpp|javascript|powershell|function|script|algorithm|implement|write\s+a\s+(?:program|func|loop|class)|sort\s+a\s+list|array|dedup|deduplicate)\b",
    re.I,
)


def _build_unified_tril_066(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base065._build_unified_tril_065(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
        skills_store_path=skills_store_path,
    )
    base_tril.last_turn_trace = None
    orig_handle = base_tril.handle_turn

    def _solve_internal(
        raw: str,
        allow_web: bool | None,
        _is_retry: bool,
        blocked_routes: set[str] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        blocked = blocked_routes or set()

        # 1. General Propositional / Causal-World & Intervention Logic Reasoner
        if "CAUSAL_WORLD_LOGIC_REASONER" not in blocked:
            spec = logic66.parse_causal_diagnostic_problem(raw)
            if spec is not None:
                frontier_ref = getattr(base_tril, "frontier", None)
                sol = logic66.solve_causal_world_model(spec, frontier=frontier_ref)
                ans = logic66.format_causal_logic_answer(sol, spec)
                return {
                    "route": "CAUSAL_WORLD_LOGIC_REASONER",
                    "verdict": "PROVEN" if sol.get("refuted") else "CONSISTENT",
                    "verified": True,
                    "report": sol,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": ans,
                }

        # 2. Delegate to NEXUS-065 pipeline
        res = orig_handle(raw, allow_web=allow_web, _is_retry=_is_retry)
        route = str(res.get("route", ""))

        # 3. Code-Router Guard: block unrelated HRL_FRONTIER_ALGOIR_CODE misfires on non-code questions!
        if route == "HRL_FRONTIER_ALGOIR_CODE" and (
            "HRL_FRONTIER_ALGOIR_CODE" in blocked or not EXPLICIT_CODE_INTENT_RE.search(raw)
        ):
            return {
                "route": "EPISTEMIC_HONEST_GAP",
                "verdict": "UNCERTAIN_GAP",
                "verified": False,
                "blocked_misfire": route,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": (
                    "I detected a router misfire (`HRL_FRONTIER_ALGOIR_CODE` triggered on words like 'minimum'/'distinct' "
                    "even though you did not ask for code) and suppressed the unrelated code output.\n"
                    "However, I do not yet have a verified native solver for this exact problem structure. "
                    "Please clarify the formal constraints or teach/acquire the missing competence."
                ),
            }
        return res

    def _patched_handle(text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()

        # 0. Metacognitive Self-Correction (`Your previous answer is unrelated... reconsider my original question`)
        if META_CORRECTION_RE.search(raw) and base_tril.last_turn_trace is not None:
            prev = base_tril.last_turn_trace
            prev_q = prev["question"]
            prev_route = prev["route"]
            why_map = {
                "HRL_FRONTIER_ALGOIR_CODE": (
                    "My legacy code-intent router misfired on general English keywords (such as `distinct` / `minimum`) "
                    "and routed a non-programming reasoning prompt to the algorithm synthesizer."
                ),
                "EPISTEMIC_WEB_ESCALATION": (
                    "No native reasoning module claimed the prompt, so it fell back to public web search instead of local deduction."
                ),
                "EPISTEMIC_HLR": (
                    "The prompt was sent to web-evidence epistemic verification instead of closed-world logical deduction."
                ),
            }
            diagnosis = why_map.get(
                prev_route,
                f"Previous route `{prev_route}` was selected by the router even though it did not match your logical/domain intent.",
            )
            retry_res = _solve_internal(
                prev_q,
                allow_web=False,  # Reconsider natively first without web spam!
                _is_retry=True,
                blocked_routes={prev_route},
            )
            answer = (
                f"[Metacognitive Self-Correction | blocked `{prev_route}` | {round(time.perf_counter() - t0, 4)}s]\n"
                f"• **Why the previous answer failed**: {diagnosis}\n"
                f"• **Reconsidering your original question natively** (`{prev_q[:120]}{'...' if len(prev_q) > 120 else ''}`):\n\n"
                f"{retry_res.get('answer', '')}"
            )
            out = {
                "route": "METACOGNITIVE_SELF_CORRECTION",
                "verdict": f"RECOVERED_VIA_{retry_res.get('route', 'NONE')}",
                "verified": bool(retry_res.get("verified")),
                "previous_route": prev_route,
                "recovered_route": retry_res.get("route"),
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": answer,
            }
            base_tril.last_turn_trace = {"question": prev_q, "route": retry_res.get("route", "UNKNOWN"), "verdict": out["verdict"]}
            return out

        res = _solve_internal(raw, allow_web=allow_web, _is_retry=_is_retry)
        if not _is_retry:
            base_tril.prev_user_turn = raw
            base_tril.last_turn_trace = {
                "question": raw,
                "route": str(res.get("route", "UNKNOWN")),
                "verdict": str(res.get("verdict", "")),
            }
        return res

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-066 (Causal-World Logic + Metacognitive Self-Correction + Autonomous Skill Acquisition)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--causal-logic", type=str, default=None, help="Solve a propositional/causal-world diagnostic problem directly.")
    ap.add_argument("--skills-store", type=Path, default=acq65.SKILLS_STORE_PATH)
    ap.add_argument("--acquire-skill", type=str, default=None)
    ap.add_argument("--acquire-formula", nargs=2, metavar=("NAME", "EQUATION"), default=None)
    ap.add_argument("--acquire-audit-rule", nargs=4, metavar=("NAME", "REGEX", "MSG", "FIX"), default=None)
    ap.add_argument("--list-skills", action="store_true")
    ap.add_argument("--run-skill", type=str, default=None)
    ap.add_argument("--max-files", type=int, default=5000)
    ap.add_argument("--list-ctest", type=str, default=None)
    ap.add_argument("--run-ctest", type=str, default=None)
    ap.add_argument("--ctest-filter", type=str, default=None)
    ap.add_argument("--ctest-jobs", type=int, default=4)
    ap.add_argument("--ctest-timeout", type=float, default=300.0)
    ap.add_argument("--opencode-brief", nargs=2, metavar=("PATH", "TASK"), default=None)
    ap.add_argument("--sandbox-patch", type=str, default=None)
    ap.add_argument("--symbol-impact", nargs=2, metavar=("PATH", "SYMBOL"), default=None)
    ap.add_argument("--compare-midi", nargs=2, metavar=("BEFORE_MID", "AFTER_MID"), default=None)
    ap.add_argument("--gap-analysis", nargs="+", metavar="PATH", default=None)
    ap.add_argument("--fast-midi", type=str, default=None)
    ap.add_argument("--fast-audio", type=str, default=None)
    ap.add_argument("--fast-vision", type=str, default=None)
    ap.add_argument("--compare-images", nargs=2, metavar=("IMG_A", "IMG_B"), default=None)
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-066-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.causal_logic is not None:
        spec = logic66.parse_causal_diagnostic_problem(args.causal_logic)
        if spec is None:
            ans = "Could not parse a formal causal-world diagnostic specification from this prompt."
            print(json.dumps({"version": "NEXUS-066", "route": "CAUSAL_WORLD_LOGIC_REASONER", "ok": False, "answer": ans}, ensure_ascii=False) if args.json else ans)
            return
        sol = logic66.solve_causal_world_model(spec, frontier=None)
        ans = logic66.format_causal_logic_answer(sol, spec)
        print(json.dumps({"version": "NEXUS-066", "route": "CAUSAL_WORLD_LOGIC_REASONER", "report": sol, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    store = acq65.AcquiredSkillStore(args.skills_store)

    if args.list_skills:
        ans = base065.format_skill_list(store)
        print(json.dumps({"version": "NEXUS-066", "route": "ACQUIRED_SKILL_INVENTORY", "skills": store.skills, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_skill is not None:
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_formula_skill_autonomous(args.acquire_skill, store, frontier=frontier)
        ans = base065.format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "AUTONOMOUS_SKILL_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_formula is not None:
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_grounded_formula_skill(args.acquire_formula[0], args.acquire_formula[1], store, frontier=frontier)
        ans = base065.format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "AUTONOMOUS_SKILL_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_audit_rule is not None:
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_audit_rule_skill(args.acquire_audit_rule[0], args.acquire_audit_rule[1], args.acquire_audit_rule[2], args.acquire_audit_rule[3], store, frontier=frontier)
        ans = base065.format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "AUTONOMOUS_AUDIT_RULE_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_skill is not None:
        res = acq65.execute_acquired_formula_offline(args.run_skill, store)
        if res is None:
            ans = f"No acquired skill matched offline for: `{args.run_skill}` (acquired skills: {len(store.skills)})."
            print(json.dumps({"version": "NEXUS-066", "route": "ACQUIRED_SKILL_MISS", "matched": False, "answer": ans}, ensure_ascii=False) if args.json else ans)
        else:
            ans = base065.format_offline_skill_execution(res)
            print(json.dumps({"version": "NEXUS-066", "route": "ACQUIRED_SKILL_OFFLINE_EXECUTION", "matched": True, "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.list_ctest is not None:
        rep = sc64.list_cmake_ctests(args.list_ctest)
        ans = base064.format_ctest_list(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_CTEST_LIST", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_ctest is not None:
        rep = sc64.run_cmake_ctest_064(args.run_ctest, filter_regex=args.ctest_filter, jobs=args.ctest_jobs, timeout_sec=args.ctest_timeout)
        ans = base064.format_ctest_064(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_CMAKE_CTEST_PARALLEL_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.opencode_brief is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.opencode_brief[0])
        target_str = str(p_res) if p_res is not None else args.opencode_brief[0]
        rep = sc64.build_opencode_task_brief(target_str, args.opencode_brief[1], max_files=args.max_files)
        ans = base064.format_opencode_brief(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_OPENCODE_BRIEF_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.gap_analysis is not None:
        t_p = gap61.resolve_fuzzy_windows_path(args.gap_analysis[0]) or Path(args.gap_analysis[0])
        tr_p = (gap61.resolve_fuzzy_windows_path(args.gap_analysis[1]) or Path(args.gap_analysis[1])) if len(args.gap_analysis) >= 2 else (ROOT / "nexus066_chat.py")
        rep = tc63r1.analyze_capability_gap_063r1(t_p, tr_p)
        ans = base061.format_gap_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "CAPABILITY_GAP_ANALYZER_066", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.sandbox_patch is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.sandbox_patch)
        target_str = str(p_res) if p_res is not None else args.sandbox_patch
        rep = patch63.propose_and_verify_cpp_patch(target_str)
        ans = base063.format_sandbox_patch_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_SANDBOX_CPP_PATCH_PROVER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.symbol_impact is not None:
        rep = cpp62.query_cpp_symbol_impact(args.symbol_impact[0], args.symbol_impact[1], max_files=args.max_files)
        ans = base062.format_symbol_impact(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_CPP_SYMBOL_IMPACT", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_midi is not None:
        rep = cpp62.compare_midi_files(args.compare_midi[0], args.compare_midi[1])
        ans = base062.format_midi_compare(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_MIDI_REGRESSION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_midi is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_midi)
        ans = base060r2.format_midi_report_r2(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_MIDI_MUSICAL_ANALYZER_R2", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_audio) if args.fast_audio.strip().lower().endswith((".mid", ".midi")) else midi60r1.inspect_audio_any(args.fast_audio)
        ans = base060r2.format_midi_report_r2(rep) if rep.get("format", "").startswith("SMF ") else base060._format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=args.max_files)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-066", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=args.max_files)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-066", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-066", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-066 (Causal-World Logic + Metacognitive Self-Correction + Autonomous Skill Acquisition + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_066(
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
                "version": "NEXUS-066",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "elapsed_seconds": res.get("elapsed_seconds"),
                "answer": res.get("answer"),
                "providers_used": res.get("providers_used", []),
            }
            for k in ("report", "schedule"):
                if k in res:
                    clean[k] = res[k]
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
