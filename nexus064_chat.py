"""NEXUS-064: Unified 100% Native TRIL-Nexus + Parallel Filtered CTest + 5000-File Large-Repo Scale + OpenCode Brief Bridge.

Reuses NEXUS-063R1 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user source files, zero internet bytes persisted to disk):
  - Parallel & Filtered CTest (`-j 4`, `-R <regex>`, `--ctest-timeout <sec>`, `--list-ctest <dir>`):
      `nexus064_chat.py --list-ctest "F:\\Trance VST"`
      `nexus064_chat.py --run-ctest "F:\\Trance VST" --ctest-filter "PatternEventTests" --ctest-jobs 4 --ctest-timeout 300`
  - Large-Repo Scale (Anvil Engine / Trance VST):
      `--max-files 5000` default across `--fast-audit`, `--lam-plan`, `--symbol-impact`, `--opencode-brief`.
  - TRIL <-> OpenCode Task Brief Builder:
      `nexus064_chat.py --opencode-brief "F:\\Trance VST" "refactor MidiSequence quantization without breaking HarmonyEngine"`
      Interactive: `opencode brief F:\\Trance VST: <task>` / `list ctest F:\\Trance VST` / `run ctest F:\\Trance VST filter <regex>`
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
import nexus063r1_chat as base063r1
import nexus063r1_toolchain as tc63r1
import nexus064_scale_bridge as sc64

ROOT = Path(__file__).resolve().parent

LIST_CTEST_RE = re.compile(r"^\s*(?:list|show)\s+(?:ctest|cpp\s+tests?|c\+\+\s+tests?)\b", re.I)
CTEST_FILTER_RE = re.compile(r"\b(?:filter|-R)\s+[\"']?([A-Za-z0-9_|.*\-]+)[\"']?", re.I)
OPENCODE_BRIEF_RE = re.compile(r"\b(?:opencode\s+brief|brief\s+opencode|plan\s+for\s+opencode)\b", re.I)


def format_ctest_list(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"CTest list error: {rep.get('error', 'unknown')}"
    if not rep.get("found"):
        return f"CTest list ({rep['elapsed_seconds']}s): {rep.get('note', 'not found')}"
    lines = [
        f"CTest Targets in `{rep['build_dir']}` ({rep['total_tests']} test(s) | config={rep['config']} | {rep['elapsed_seconds']}s):"
    ]
    for i, t in enumerate(rep.get("tests", []), 1):
        lines.append(f"  {i:2d}. {t}")
    return "\n".join(lines)


def format_ctest_064(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"CTest runner error: {rep.get('error', 'unknown')}"
    if not rep.get("ran"):
        return f"CTest skipped honestly ({rep.get('elapsed_seconds')}s): {rep.get('note')}"
    status = "PASS" if rep.get("passed") else f"FAIL (exit {rep.get('returncode')})"
    hdr = (
        f"CMake/CTest Run in `{rep['build_dir']}` ({status} | config={rep.get('config', '?')} | "
        f"jobs={rep.get('jobs', 4)} | filter={rep.get('filter', '*')} | {rep['elapsed_seconds']}s):"
    )
    body = rep.get("output_tail") or rep.get("error", "")
    return f"{hdr}\n{body}"


def format_opencode_brief(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"OpenCode brief error: {rep.get('error', 'unknown')}"
    lines = [
        f"[TRIL -> OpenCode Execution Brief | {rep['elapsed_seconds']}s]",
        f"  • Project: `{rep['project_root']}` ({rep['files_indexed']}/{rep['total_discovered']} owner files indexed)",
        f"  • Task: {rep['task']}",
        f"  • Relevant Files ({len(rep['relevant_files'])}):",
    ]
    for rf in rep["relevant_files"][:8]:
        lines.append(f"      - `{rf['file']}` ({rf['lines']} lines)")
    if rep.get("symbol_impacts"):
        lines.append("  • Symbol Impact Radius:")
        for si in rep["symbol_impacts"]:
            lines.append(f"      - `{si['symbol']}`: **{si['risk']}** ({si['total_files']} files: {si['src_files']} src, {si['test_files']} tests)")
    if rep.get("matched_ctests"):
        lines.append(f"  • Matching CTest Targets ({len(rep['matched_ctests'])}/{rep['ctest_total']}): {', '.join(rep['matched_ctests'][:6])}")
    if rep.get("saved_md"):
        lines.append(f"  • Saved Brief (MD): `{rep['saved_md']}`")
    if rep.get("verify_commands"):
        lines.append("  • Post-Edit TRIL Verification Commands for OpenCode:")
        for cmd in rep["verify_commands"]:
            lines.append(f"      - `{cmd}`")
    return "\n".join(lines)


def _build_unified_tril_064(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base063r1._build_unified_tril_063r1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        device=device,
        journal_path=journal_path,
        profile_path=profile_path,
        allow_online=allow_online,
    )
    orig_handle = base_tril.handle_turn

    def _patched_handle(text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        norm = base059r1._normalize_audit_typos(raw)
        paths = gap61.extract_all_paths_fuzzy(norm)

        # 1. List CTest targets (`list ctest F:\Trance VST`)
        if LIST_CTEST_RE.match(raw):
            target = str(paths[0]) if paths else "."
            rep = sc64.list_cmake_ctests(target)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_CTEST_LIST",
                "verdict": f"FOUND_{rep.get('total_tests', 0)}" if rep.get("found") else "SKIP",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": format_ctest_list(rep),
            }

        # 2. Parallel + Filtered CTest (`run ctest F:\Trance VST filter PatternEventTests`)
        if base062.CTEST_CMD_RE.match(raw):
            target = str(paths[0]) if paths else "."
            m_flt = CTEST_FILTER_RE.search(raw)
            flt = m_flt.group(1) if m_flt else None
            rep = sc64.run_cmake_ctest_064(target, filter_regex=flt, jobs=4, timeout_sec=300.0)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_CMAKE_CTEST_PARALLEL_064",
                "verdict": "PASS" if rep.get("passed") else ("SKIP" if rep.get("ok") and not rep.get("ran") else "FAIL"),
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": format_ctest_064(rep),
            }

        # 3. TRIL -> OpenCode Execution Brief (`opencode brief F:\Trance VST: add legato quantization`)
        if paths and OPENCODE_BRIEF_RE.search(raw):
            target = str(paths[0])
            task_part = raw.split(":", 2)[-1].strip() if ":" in raw[3:] else raw
            rep = sc64.build_opencode_task_brief(target, task_part, max_files=5000)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_OPENCODE_BRIEF_064",
                "verdict": "BRIEF_READY" if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": format_opencode_brief(rep),
            }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-064 (Parallel Filtered CTest + 5000-File Engine Scale + OpenCode Brief Bridge)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-files", type=int, default=5000, help="Max owner files scanned (default 5000 for Anvil Engine scale).")
    ap.add_argument("--list-ctest", type=str, default=None, help="Zero-GPU instant CTest target listing (`ctest -N`).")
    ap.add_argument("--run-ctest", type=str, default=None, help="Zero-GPU parallel CTest runner.")
    ap.add_argument("--ctest-filter", type=str, default=None, help="Optional regex filter passed to `ctest -R`.")
    ap.add_argument("--ctest-jobs", type=int, default=4, help="Parallel CTest workers (`-j`, default 4).")
    ap.add_argument("--ctest-timeout", type=float, default=300.0, help="CTest timeout in seconds (default 300s).")
    ap.add_argument("--opencode-brief", nargs=2, metavar=("PATH", "TASK"), default=None, help="Generate a verified TRIL->OpenCode Execution Brief.")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-064-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.list_ctest is not None:
        rep = sc64.list_cmake_ctests(args.list_ctest)
        ans = format_ctest_list(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_CTEST_LIST", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_ctest is not None:
        rep = sc64.run_cmake_ctest_064(
            args.run_ctest,
            filter_regex=args.ctest_filter,
            jobs=args.ctest_jobs,
            timeout_sec=args.ctest_timeout,
        )
        ans = format_ctest_064(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_CMAKE_CTEST_PARALLEL_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.opencode_brief is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.opencode_brief[0])
        target_str = str(p_res) if p_res is not None else args.opencode_brief[0]
        rep = sc64.build_opencode_task_brief(target_str, args.opencode_brief[1], max_files=args.max_files)
        ans = format_opencode_brief(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_OPENCODE_BRIEF_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.gap_analysis is not None:
        t_p = gap61.resolve_fuzzy_windows_path(args.gap_analysis[0]) or Path(args.gap_analysis[0])
        tr_p = (gap61.resolve_fuzzy_windows_path(args.gap_analysis[1]) or Path(args.gap_analysis[1])) if len(args.gap_analysis) >= 2 else (ROOT / "nexus064_chat.py")
        rep = tc63r1.analyze_capability_gap_063r1(t_p, tr_p)
        ans = base061.format_gap_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "CAPABILITY_GAP_ANALYZER_064", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.sandbox_patch is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.sandbox_patch)
        target_str = str(p_res) if p_res is not None else args.sandbox_patch
        rep = patch63.propose_and_verify_cpp_patch(target_str)
        ans = base063.format_sandbox_patch_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_SANDBOX_CPP_PATCH_PROVER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.symbol_impact is not None:
        rep = cpp62.query_cpp_symbol_impact(args.symbol_impact[0], args.symbol_impact[1], max_files=args.max_files)
        ans = base062.format_symbol_impact(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_CPP_SYMBOL_IMPACT", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_midi is not None:
        rep = cpp62.compare_midi_files(args.compare_midi[0], args.compare_midi[1])
        ans = base062.format_midi_compare(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_MIDI_REGRESSION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_midi is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_midi)
        ans = base060r2.format_midi_report_r2(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_MIDI_MUSICAL_ANALYZER_R2", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_audio) if args.fast_audio.strip().lower().endswith((".mid", ".midi")) else midi60r1.inspect_audio_any(args.fast_audio)
        ans = base060r2.format_midi_report_r2(rep) if rep.get("format", "").startswith("SMF ") else base060._format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=args.max_files)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-064", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=args.max_files)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-064", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-064", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-064 (Parallel Filtered CTest + 5000-File Scale + OpenCode Brief Bridge + Multimodal + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_064(
            router_ckpt=args.router_ckpt,
            code_ckpt=args.code_ckpt,
            hlr_ckpt=args.hlr_ckpt,
            device=args.device,
            journal_path=test_journal if args.test else live_journal,
            profile_path=test_profiles if args.test else live_profiles,
            allow_online=not args.offline,
        )
    finally:
        sys.stdout = orig_stdout

    if args.once is not None:
        res = tril.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            clean = {
                "version": "NEXUS-064",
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
