"""NEXUS-065: Unified 100% Native TRIL-Nexus + Autonomous Gap-Driven Competence Acquisition (015G/H + HRL Frontier).

Reuses NEXUS-064 without modifying any prior delivered files (zero foreign LLMs, zero brute-force SFT,
zero `eval`/`exec` of downloaded code, zero raw web bytes persisted to disk):
  - Interactive commands:
      `acquire skill midi note to frequency hz`
      `acquire skill decibels to linear amplitude`
      `list skills`
      (Then ask offline/online: `what is midi note 69 to frequency hz, and if I increase note does it increase?`)
  - Instant CLI:
      `nexus065_chat.py --acquire-skill "midi note to frequency hz" [--json]`
      `nexus065_chat.py --acquire-audit-rule "NoRawMalloc" "\\bmalloc\\s*\\(" "Raw malloc in C++" "Use std::vector or std::make_unique"`
      `nexus065_chat.py --list-skills [--json]`
      `nexus065_chat.py --run-skill "midi note 69 to frequency hz" [--json]` (100% OFFLINE!)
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
import nexus059r1_chat as base059r1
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
import nexus065_skill_acquisition as acq65

ROOT = Path(__file__).resolve().parent

ACQUIRE_SKILL_RE = re.compile(
    r"^\s*(?:acquire\s+skill|auto[\s-]?learn|learn\s+competence|acquire\s+competence)\s*[:,-]?\s*(.+)$",
    re.I,
)
LIST_SKILLS_RE = re.compile(r"^\s*(?:list\s+skills|acquired\s+skills|show\s+skills)\s*$", re.I)


def format_acquisition_report(rep: dict[str, Any]) -> str:
    st = rep.get("status", "ERROR")
    if st == "ALREADY_ACQUIRED":
        sk = rep["skill"]
        return (
            f"Skill already acquired and verified (`{sk['name']}` | sha={sk.get('sha256', '')} | {rep['elapsed_seconds']}s):\n"
            f"  • Inert AST: `{sk['lhs']} = {sk['expression']}` (vars={sk['variables']}, monotonicity={sk['monotonicity']})"
        )
    if st != "PROMOTED":
        return (
            f"Autonomous Competence Acquisition: **{st}** ({rep.get('hrl_mode', 'HRL_FRONTIER')} | {rep.get('elapsed_seconds', 0)}s)\n"
            f"  • Reason: {rep.get('reason', 'Verification gate rejected promotion.')}"
        )
    sk = rep["skill"]
    if sk.get("kind") == "AUDIT_RULE":
        return (
            f"Autonomous Audit-Rule Skill **PROMOTED** via {rep.get('hrl_mode')} (`{sk['name']}` | sha={sk['sha256']} | {rep['elapsed_seconds']}s):\n"
            f"  • Pattern: `{sk['pattern']}` | Severity: `{sk['severity']}`\n"
            f"  • Message: {sk['message']}\n"
            f"  • Fix Action: {sk['fix_action']}"
        )
    lines = [
        f"Autonomous Competence **PROMOTED** via {rep.get('hrl_mode')} (`{sk['name']}` | sha={sk['sha256']} | {rep['elapsed_seconds']}s):",
        f"  • Distilled Inert AST (0 eval/exec): `{sk['lhs']} = {sk['expression']}`",
        f"  • Variables: {sk['variables']} | Counterfactual Monotonicity: {sk['monotonicity']}",
        f"  • Verification Probes Passed: {sk['probes_passed']} | Sample: {sk['sample_evals'][:2]}",
    ]
    if sk.get("sources"):
        lines.append(f"  • Grounded Source: {sk['sources'][0]}")
    lines.append("  • Status: Persisted in `AcquiredSkillStore` — now executable **100% OFFLINE** in `<0.001s`!")
    return "\n".join(lines)


def format_skill_list(store: acq65.AcquiredSkillStore) -> str:
    if not store.skills:
        return "AcquiredSkillStore is empty (0 promoted skills). Use `acquire skill <topic>` to learn autonomously!"
    lines = [f"AcquiredSkillStore ({len(store.skills)} HRL-verified skill(s) in `{store.store_path.name}`):"]
    for i, sk in enumerate(store.skills, 1):
        if sk.get("kind") == "FORMULA":
            lines.append(f"  {i}. [FORMULA] `{sk['name']}` -> `{sk['lhs']} = {sk['expression']}` (sha={sk.get('sha256', '')}, {sk.get('hrl_mode', '')})")
        else:
            lines.append(f"  {i}. [AUDIT_RULE] `{sk['name']}` -> `{sk.get('pattern', '')}` [{sk.get('severity', 'MED')}] (sha={sk.get('sha256', '')})")
    return "\n".join(lines)


def format_offline_skill_execution(res: dict[str, Any]) -> str:
    b_str = ", ".join(f"{k}={v:g}" for k, v in res["bindings"].items())
    lines = [
        f"Native Offline Execution of Acquired Skill `{res['skill_name']}` (sim={res['similarity']} | sha={res['skill_sha256']} | {res['elapsed_seconds']}s):",
        f"  • Inert AST Formula: `{res['lhs']} = {res['expression']}`",
        f"  • Evaluation ({b_str}): **{res['lhs']} = {res['result']}**",
    ]
    if res.get("counterfactual"):
        lines.append(f"  • {res['counterfactual']}")
    return "\n".join(lines)


def _build_unified_tril_065(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
    skills_store_path: Path = acq65.SKILLS_STORE_PATH,
):
    base_tril = base064._build_unified_tril_064(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
    )
    skill_store = acq65.AcquiredSkillStore(skills_store_path)
    base_tril.skill_store = skill_store
    orig_handle = base_tril.handle_turn

    def _patched_handle(text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()

        # 1. List acquired skills
        if LIST_SKILLS_RE.match(raw):
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "ACQUIRED_SKILL_INVENTORY",
                "verdict": f"SKILLS_{len(skill_store.skills)}",
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": format_skill_list(skill_store),
            }

        # 2. Autonomous Gap-Driven Skill Acquisition (`acquire skill <topic>` or `acquire skill <name>: <lhs> = <rhs>`)
        m_acq = ACQUIRE_SKILL_RE.match(raw)
        if m_acq:
            frontier_ref = getattr(base_tril, "frontier", None)
            payload = m_acq.group(1).strip()
            if ":" in payload and "=" in payload.split(":", 1)[1]:
                sk_name, sk_eq = [x.strip() for x in payload.split(":", 1)]
                rep = acq65.acquire_grounded_formula_skill(sk_name, sk_eq, skill_store, frontier=frontier_ref)
            else:
                rep = acq65.acquire_formula_skill_autonomous(payload, skill_store, frontier=frontier_ref)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "AUTONOMOUS_SKILL_ACQUISITION_065",
                "verdict": rep.get("status", "ERROR"),
                "verified": rep.get("status") in ("PROMOTED", "ALREADY_ACQUIRED"),
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": format_acquisition_report(rep),
            }

        # 3. Try native OFFLINE execution of any previously acquired & HRL-verified formula skill!
        if skill_store.skills:
            exec_res = acq65.execute_acquired_formula_offline(raw, skill_store)
            if exec_res is not None:
                if not _is_retry:
                    base_tril.prev_user_turn = raw
                return {
                    "route": "ACQUIRED_SKILL_OFFLINE_EXECUTION",
                    "verdict": "SOLVED_OFFLINE",
                    "verified": True,
                    "report": exec_res,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": format_offline_skill_execution(exec_res),
                }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-065 (Autonomous Gap-Driven Competence Acquisition + Frozen HRL Frontier)")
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
    ap.add_argument("--acquire-skill", type=str, default=None, help="Autonomously acquire & verify a missing formula competence from live public web.")
    ap.add_argument("--acquire-formula", nargs=2, metavar=("NAME", "EQUATION"), default=None, help="Verify & promote a grounded formula (`lhs = rhs`) via Inert AST + Frozen HRL Frontier.")
    ap.add_argument("--acquire-audit-rule", nargs=4, metavar=("NAME", "REGEX", "MSG", "FIX"), default=None, help="Verify & promote a new C++/Python audit rule.")
    ap.add_argument("--list-skills", action="store_true", help="List all HRL-verified acquired skills.")
    ap.add_argument("--run-skill", type=str, default=None, help="Execute an acquired skill 100% OFFLINE on a query.")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-065-UNIFIED-NATIVE")
    args = ap.parse_args()

    store = acq65.AcquiredSkillStore(args.skills_store)

    if args.list_skills:
        ans = format_skill_list(store)
        print(json.dumps({"version": "NEXUS-065", "route": "ACQUIRED_SKILL_INVENTORY", "skills": store.skills, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_skill is not None:
        # Load TRIL's real Frozen HRL Frontier on GPU/CPU so the neural gate decides PROMOTE vs REJECT!
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_formula_skill_autonomous(args.acquire_skill, store, frontier=frontier)
        ans = format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "AUTONOMOUS_SKILL_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_formula is not None:
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_grounded_formula_skill(args.acquire_formula[0], args.acquire_formula[1], store, frontier=frontier)
        ans = format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "AUTONOMOUS_SKILL_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.acquire_audit_rule is not None:
        frontier = None
        try:
            from nexus039_frontier_core import FrozenFrontierEngine
            frontier = FrozenFrontierEngine(device=args.device)
        except Exception:
            frontier = None
        rep = acq65.acquire_audit_rule_skill(
            name=args.acquire_audit_rule[0],
            pattern=args.acquire_audit_rule[1],
            message=args.acquire_audit_rule[2],
            fix_action=args.acquire_audit_rule[3],
            store=store,
            frontier=frontier,
        )
        ans = format_acquisition_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "AUTONOMOUS_AUDIT_RULE_ACQUISITION_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_skill is not None:
        res = acq65.execute_acquired_formula_offline(args.run_skill, store)
        if res is None:
            ans = f"No acquired skill matched offline for: `{args.run_skill}` (acquired skills: {len(store.skills)})."
            print(json.dumps({"version": "NEXUS-065", "route": "ACQUIRED_SKILL_MISS", "matched": False, "answer": ans}, ensure_ascii=False) if args.json else ans)
        else:
            ans = format_offline_skill_execution(res)
            print(json.dumps({"version": "NEXUS-065", "route": "ACQUIRED_SKILL_OFFLINE_EXECUTION", "matched": True, "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    # Pass through all NEXUS-064 instant CLI flags
    if args.list_ctest is not None:
        rep = sc64.list_cmake_ctests(args.list_ctest)
        ans = base064.format_ctest_list(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_CTEST_LIST", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_ctest is not None:
        rep = sc64.run_cmake_ctest_064(args.run_ctest, filter_regex=args.ctest_filter, jobs=args.ctest_jobs, timeout_sec=args.ctest_timeout)
        ans = base064.format_ctest_064(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_CMAKE_CTEST_PARALLEL_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.opencode_brief is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.opencode_brief[0])
        target_str = str(p_res) if p_res is not None else args.opencode_brief[0]
        rep = sc64.build_opencode_task_brief(target_str, args.opencode_brief[1], max_files=args.max_files)
        ans = base064.format_opencode_brief(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_OPENCODE_BRIEF_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.gap_analysis is not None:
        t_p = gap61.resolve_fuzzy_windows_path(args.gap_analysis[0]) or Path(args.gap_analysis[0])
        tr_p = (gap61.resolve_fuzzy_windows_path(args.gap_analysis[1]) or Path(args.gap_analysis[1])) if len(args.gap_analysis) >= 2 else (ROOT / "nexus065_chat.py")
        rep = tc63r1.analyze_capability_gap_063r1(t_p, tr_p)
        ans = base061.format_gap_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "CAPABILITY_GAP_ANALYZER_065", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.sandbox_patch is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.sandbox_patch)
        target_str = str(p_res) if p_res is not None else args.sandbox_patch
        rep = patch63.propose_and_verify_cpp_patch(target_str)
        ans = base063.format_sandbox_patch_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_SANDBOX_CPP_PATCH_PROVER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.symbol_impact is not None:
        rep = cpp62.query_cpp_symbol_impact(args.symbol_impact[0], args.symbol_impact[1], max_files=args.max_files)
        ans = base062.format_symbol_impact(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_CPP_SYMBOL_IMPACT", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_midi is not None:
        rep = cpp62.compare_midi_files(args.compare_midi[0], args.compare_midi[1])
        ans = base062.format_midi_compare(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_MIDI_REGRESSION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_midi is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_midi)
        ans = base060r2.format_midi_report_r2(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_MIDI_MUSICAL_ANALYZER_R2", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_audio) if args.fast_audio.strip().lower().endswith((".mid", ".midi")) else midi60r1.inspect_audio_any(args.fast_audio)
        ans = base060r2.format_midi_report_r2(rep) if rep.get("format", "").startswith("SMF ") else base060._format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=args.max_files)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-065", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=args.max_files)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-065", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-065", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-065 (Autonomous Gap-Driven Competence Acquisition + Frozen HRL Frontier + Parallel CTest + OpenCode Bridge)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_065(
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
                "version": "NEXUS-065",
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
