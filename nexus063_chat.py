"""NEXUS-063: Unified 100% Native TRIL-Nexus + Sandboxed C++ Patch Prover + Self-Aware Capability-Gap Analyzer.

Reuses NEXUS-062 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user source files, zero internet bytes persisted to disk):
  - Sandboxed Copy-on-Write C++ Patch Prover:
      Interactive: `propose patch F:\\Trance VST\\src\\core\\PhraseEditTransaction.cpp`
                   `sandbox patch F:\\Trance VST\\src\\core\\PhraseEditTransaction.cpp`
      Zero-GPU CLI: `nexus063_chat.py --sandbox-patch "F:\\Trance VST\\src\\core\\PhraseEditTransaction.cpp" [--json]`
  - Self-Aware Cross-Project Capability-Gap Analyzer:
      Actually inspects the target TRIL entry point (`nexus062_chat.py`, `nexus063_chat.py`, etc.)
      for implemented capabilities (`--symbol-impact`, `--run-ctest`, `--compare-midi`, `--sandbox-patch`)
      so TRIL accurately knows what it can already do natively vs what is still missing.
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
import nexus063_sandbox_patcher as patch63

ROOT = Path(__file__).resolve().parent

PATCH_CMD_RE = re.compile(
    r"\b(?:propose\s+patch|sandbox\s+patch|generate\s+patch|patch\s+file|fix\s+in\s+sandbox|verify\s+patch)\b",
    re.I,
)


def format_sandbox_patch_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Sandboxed C++ patch error: {rep.get('error', 'unknown')}"
    if not rep.get("patched"):
        return (
            f"Sandboxed C++ Patch Check for `{rep['file']}` ({rep['elapsed_seconds']}s | 0 edits to original):\n"
            f"  • Status: NO_PATCH_NEEDED (before={rep['before_findings']}, after={rep['after_findings']})\n"
            f"  • Note: {rep.get('note', '')}"
        )
    status = "VERIFIED_PASS" if rep.get("verified") else "UNVERIFIED_ROLLBACK"
    lines = [
        f"Sandboxed Copy-on-Write C++ Patch Prover for `{rep['file']}` ({status} | {rep['elapsed_seconds']}s | 0 bytes modified in user file):",
        f"  • Static/DSP findings: {rep['before_findings']} -> {rep['after_findings']} | Brace & Paren Balance: {'OK' if rep.get('verified') else 'CHECK'}",
    ]
    for ch in rep.get("changes", []):
        lines.append(f"  • Change: {ch}")
    if rep.get("saved_diff_path"):
        lines.append(f"  • Saved Unified Diff: `{rep['saved_diff_path']}`")
    diff_txt = rep.get("unified_diff", "").strip()
    if diff_txt:
        diff_lines = diff_txt.splitlines()
        preview = "\n".join(diff_lines[:40])
        if len(diff_lines) > 40:
            preview += f"\n... ({len(diff_lines) - 40} more diff lines saved in file)"
        lines.append("```diff\n" + preview + "\n```")
    return "\n".join(lines)


def _build_unified_tril_063(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base062._build_unified_tril_062(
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

        # 1. Sandboxed Copy-on-Write C++ Patch Prover (`propose patch F:\Trance VST\src\core\PhraseEditTransaction.cpp`)
        if paths and PATCH_CMD_RE.search(raw):
            rep = patch63.propose_and_verify_cpp_patch(str(paths[0]))
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_SANDBOX_CPP_PATCH_PROVER",
                "verdict": "VERIFIED" if rep.get("verified") else ("NO_OP" if rep.get("ok") and not rep.get("patched") else "ERROR"),
                "verified": bool(rep.get("verified")),
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": format_sandbox_patch_report(rep),
            }

        # 2. Self-Aware Cross-Project Capability-Gap Analyzer (overrides NEXUS-061's static gap report!)
        if paths and gap61.GAP_INTENT_RE.search(norm):
            target_p = paths[0]
            tril_p = paths[1] if len(paths) >= 2 else (ROOT / "nexus063_chat.py")
            if len(paths) >= 2 and "tril-nexus" in str(target_p).lower() and "tril-nexus" not in str(tril_p).lower():
                target_p, tril_p = tril_p, target_p
            rep = patch63.analyze_capability_gap_063(target_p, tril_p)
            if not _is_retry:
                base_tril.prev_user_turn = norm
            return {
                "route": "CAPABILITY_GAP_ANALYZER_063",
                "verdict": f"GAPS_{len(rep.get('missing_skills_and_arch', []))}" if rep.get("ok") else "ERROR",
                "resolved_paths": [str(p) for p in paths],
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": base061.format_gap_report(rep),
            }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-063 (Sandboxed C++ Patch Prover + Self-Aware Gap Analyzer + C++ Symbol/CTest/MIDI Bridge)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--sandbox-patch", type=str, default=None, help="Zero-GPU isolated Copy-on-Write C++ patch proposal & verifier.")
    ap.add_argument("--symbol-impact", nargs=2, metavar=("PATH", "SYMBOL"), default=None)
    ap.add_argument("--run-ctest", type=str, default=None)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-063-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.sandbox_patch is not None:
        p_res = gap61.resolve_fuzzy_windows_path(args.sandbox_patch)
        target_str = str(p_res) if p_res is not None else args.sandbox_patch
        rep = patch63.propose_and_verify_cpp_patch(target_str)
        ans = format_sandbox_patch_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_SANDBOX_CPP_PATCH_PROVER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.gap_analysis is not None:
        t_p = gap61.resolve_fuzzy_windows_path(args.gap_analysis[0]) or Path(args.gap_analysis[0])
        tr_p = (gap61.resolve_fuzzy_windows_path(args.gap_analysis[1]) or Path(args.gap_analysis[1])) if len(args.gap_analysis) >= 2 else (ROOT / "nexus063_chat.py")
        rep = patch63.analyze_capability_gap_063(t_p, tr_p)
        ans = base061.format_gap_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "CAPABILITY_GAP_ANALYZER_063", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.symbol_impact is not None:
        rep = cpp62.query_cpp_symbol_impact(args.symbol_impact[0], args.symbol_impact[1])
        ans = base062.format_symbol_impact(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_CPP_SYMBOL_IMPACT", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_ctest is not None:
        rep = cpp62.run_cmake_ctest(args.run_ctest)
        ans = base062.format_ctest_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_CMAKE_CTEST_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_midi is not None:
        rep = cpp62.compare_midi_files(args.compare_midi[0], args.compare_midi[1])
        ans = base062.format_midi_compare(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_MIDI_REGRESSION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_midi is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_midi)
        ans = base060r2.format_midi_report_r2(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_MIDI_MUSICAL_ANALYZER_R2", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_audio) if args.fast_audio.strip().lower().endswith((".mid", ".midi")) else midi60r1.inspect_audio_any(args.fast_audio)
        ans = base060r2.format_midi_report_r2(rep) if rep.get("format", "").startswith("SMF ") else base060._format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-063", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-063", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-063", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-063 (Sandboxed C++ Patch Prover + Self-Aware Gap Analyzer + Symbol/CTest/MIDI Bridge + Multimodal + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_063(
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
                "version": "NEXUS-063",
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
