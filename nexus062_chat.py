"""NEXUS-062: Unified 100% Native TRIL-Nexus + C++ Symbol Impact Indexer + CTest Bridge + MIDI Regression Comparator.

Reuses NEXUS-061 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user source files, zero internet bytes persisted to disk):
  - Interactive commands:
      `where is MidiSequence used in F:\\Trance VST\\src`
      `impact of HarmonyEngine in F:\\Trance VST`
      `run ctest F:\\Trance VST`
      `compare midi "before.mid" "after.mid"`
  - Instant Zero-GPU OpenCode CLI:
      `nexus062_chat.py --symbol-impact "F:\\Trance VST" MidiSequence [--json]`
      `nexus062_chat.py --run-ctest "F:\\Trance VST" [--json]`
      `nexus062_chat.py --compare-midi "a.mid" "b.mid" [--json]`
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
import nexus062_cpp_bridge as cpp62

ROOT = Path(__file__).resolve().parent

SYMBOL_CMD_RE = re.compile(
    r"\b(?:where\s+is|impact\s+of|symbol|references?\s+(?:to|of)|callers?\s+of)\s+`?([A-Za-z_][A-Za-z0-9_:]*)`?",
    re.I,
)
CTEST_CMD_RE = re.compile(r"^\s*(?:run\s+(?:ctest|cpp\s+tests?|c\+\+\s+tests?)|ctest)\b", re.I)
COMPARE_MIDI_RE = re.compile(
    r"^\s*compare\s+midi\s+[\"']([^\"']+)[\"']\s+(?:and\s+|vs\s+)?[\"']([^\"']+)[\"']\s*$",
    re.I,
)


def format_symbol_impact(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"C++ symbol impact error: {rep.get('error', 'unknown')}"
    lines = [
        f"C++ Cross-File Symbol & Call-Graph Impact for `{rep['symbol']}` in `{rep['root']}` ({rep['elapsed_seconds']}s):",
        f"  • Impact Risk: **{rep['impact_risk']}** | Affected: {rep['total_files_affected']} file(s) "
        f"({rep['src_files_affected']} in src, {rep['test_files_affected']} in tests; scanned {rep['files_scanned']} C++ files)",
    ]
    if rep.get("definitions"):
        lines.append("  • Definitions:")
        for d in rep["definitions"][:5]:
            lines.append(f"      - {d['file']}:{d['line']}: `{d['code']}`")
    if rep.get("src_references"):
        lines.append(f"  • Top Production References (showing {min(8, len(rep['src_references']))}):")
        for r in rep["src_references"][:8]:
            lines.append(f"      - {r['file']}:{r['line']}: `{r['code']}`")
    if rep.get("test_references"):
        lines.append(f"  • Top Test References (showing {min(4, len(rep['test_references']))}):")
        for r in rep["test_references"][:4]:
            lines.append(f"      - {r['file']}:{r['line']}: `{r['code']}`")
    return "\n".join(lines)


def format_ctest_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"CTest runner error: {rep.get('error', 'unknown')}"
    if not rep.get("ran"):
        return f"CTest skipped honestly ({rep.get('elapsed_seconds')}s): {rep.get('note')}"
    status = "PASS" if rep.get("passed") else f"FAIL (exit {rep.get('returncode')})"
    return (
        f"CMake/CTest Run in `{rep['build_dir']}` ({status} | {rep['elapsed_seconds']}s):\n"
        f"{rep.get('output_tail', '')}"
    )


def format_midi_compare(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"MIDI regression compare error: {rep.get('error', 'unknown')}"
    lines = [
        f"MIDI Musical Regression Diff ({rep['status']} | {rep['elapsed_seconds']}s):",
        f"  • Key: {rep['key_change']} | BPM: {rep['bpm_change']} | Polyphony: {rep['polyphony_change']}",
        f"  • Notes delta: total={rep['total_notes_delta']:+d} (pitched={rep['pitched_notes_delta']:+d}, drums={rep['drum_hits_delta']:+d}) | Out-of-scale: {rep['off_key_pct_change']}",
    ]
    if rep.get("track_note_deltas"):
        td = ", ".join(f"{k}:{v:+d}" for k, v in rep["track_note_deltas"].items())
        lines.append(f"  • Track deltas: {td}")
    if rep.get("regressions"):
        lines.append("  Regressions flagged:")
        for rg in rep["regressions"]:
            lines.append(f"    • {rg}")
    else:
        lines.append("  Regressions: 0 musical or MIDI hygiene regressions detected.")
    return "\n".join(lines)


def _build_unified_tril_062(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base061._build_unified_tril_061(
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

        # 1. MIDI-vs-MIDI Regression Comparator
        m_cm = COMPARE_MIDI_RE.match(raw)
        if m_cm:
            rep = cpp62.compare_midi_files(m_cm.group(1), m_cm.group(2))
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_MIDI_REGRESSION_DIFF",
                "verdict": rep.get("status", "ERROR") if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": format_midi_compare(rep),
            }

        # 2. CMake/CTest Runner (`run ctest F:\Trance VST`)
        if CTEST_CMD_RE.match(raw):
            paths = gap61.extract_all_paths_fuzzy(raw)
            target = str(paths[0]) if paths else "."
            rep = cpp62.run_cmake_ctest(target)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_CMAKE_CTEST_RUNNER",
                "verdict": "PASS" if rep.get("passed") else ("SKIP" if rep.get("ok") and not rep.get("ran") else "FAIL"),
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": format_ctest_report(rep),
            }

        # 3. C++ Cross-File Symbol & Call-Graph Impact (`where is MidiSequence used in F:\Trance VST\src`)
        m_sym = SYMBOL_CMD_RE.search(raw)
        if m_sym:
            paths = gap61.extract_all_paths_fuzzy(raw)
            if paths:
                rep = cpp62.query_cpp_symbol_impact(str(paths[0]), m_sym.group(1))
                if not _is_retry:
                    base_tril.prev_user_turn = raw
                return {
                    "route": "TRIL_CPP_SYMBOL_IMPACT",
                    "verdict": f"RISK_{rep.get('impact_risk', 'ERR')}_{rep.get('total_files_affected', 0)}_FILES" if rep.get("ok") else "ERROR",
                    "report": rep,
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                    "answer": format_symbol_impact(rep),
                }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-062 (C++ Symbol Impact + CTest Bridge + MIDI Diff + Multimodal + TRIL-LAM)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--symbol-impact", nargs=2, metavar=("PATH", "SYMBOL"), default=None, help="Zero-GPU C++ cross-file symbol impact.")
    ap.add_argument("--run-ctest", type=str, default=None, help="Zero-GPU CMake/CTest runner.")
    ap.add_argument("--compare-midi", nargs=2, metavar=("BEFORE_MID", "AFTER_MID"), default=None, help="Zero-GPU MIDI regression comparator.")
    ap.add_argument("--gap-analysis", nargs="+", metavar="PATH", default=None)
    ap.add_argument("--fast-midi", type=str, default=None)
    ap.add_argument("--fast-audio", type=str, default=None)
    ap.add_argument("--fast-vision", type=str, default=None)
    ap.add_argument("--compare-images", nargs=2, metavar=("IMG_A", "IMG_B"), default=None)
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-062-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.symbol_impact is not None:
        rep = cpp62.query_cpp_symbol_impact(args.symbol_impact[0], args.symbol_impact[1])
        ans = format_symbol_impact(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_CPP_SYMBOL_IMPACT", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.run_ctest is not None:
        rep = cpp62.run_cmake_ctest(args.run_ctest)
        ans = format_ctest_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_CMAKE_CTEST_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_midi is not None:
        rep = cpp62.compare_midi_files(args.compare_midi[0], args.compare_midi[1])
        ans = format_midi_compare(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_MIDI_REGRESSION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.gap_analysis is not None:
        t_p = gap61.resolve_fuzzy_windows_path(args.gap_analysis[0]) or Path(args.gap_analysis[0])
        tr_p = (gap61.resolve_fuzzy_windows_path(args.gap_analysis[1]) or Path(args.gap_analysis[1])) if len(args.gap_analysis) >= 2 else None
        rep = gap61.analyze_capability_gap(t_p, tr_p)
        ans = base061.format_gap_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "CAPABILITY_GAP_ANALYZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_midi is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_midi)
        ans = base060r2.format_midi_report_r2(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_MIDI_MUSICAL_ANALYZER_R2", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60r2.inspect_midi_file_r2(args.fast_audio) if args.fast_audio.strip().lower().endswith((".mid", ".midi")) else midi60r1.inspect_audio_any(args.fast_audio)
        ans = base060r2.format_midi_report_r2(rep) if rep.get("format", "").startswith("SMF ") else base060._format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-062", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-062", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-062", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-062 (C++ Symbol Impact + CTest Bridge + MIDI Diff + Gap Analyzer + Multimodal + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_062(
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
                "version": "NEXUS-062",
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
