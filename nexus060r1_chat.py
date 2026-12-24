"""NEXUS-060R1: Unified 100% Native TRIL-Nexus + Native MIDI Note/Key Analyzer + Universal Audio (MP3/WAV/FLAC/OGG) + Vision UI.

Reuses NEXUS-060 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user files, zero temp files written to disk):
  - Interactive commands:
      `inspect midi F:\\Trance VST\\melody.mid`
      `analyze audio F:\\Trance VST\\track.mp3`
      `inspect image F:\\Trance VST\\ui.png`
  - Instant Zero-GPU OpenCode CLI:
      `nexus060r1_chat.py --fast-midi <file.mid> [--json]`
      `nexus060r1_chat.py --fast-audio <file.mp3|wav|flac|ogg> [--json]`
      `nexus060r1_chat.py --fast-vision <file.png|bmp> [--json]`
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
import nexus060r1_midi_audio as midi60

ROOT = Path(__file__).resolve().parent

MIDI_CMD_RE = re.compile(
    r"^\s*(?:inspect|analyze|analize|analazy|check|audit)\s+(?:midi|mid|notes)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)
AUDIO_ANY_CMD_RE = re.compile(
    r"^\s*(?:inspect|analyze|analize|analazy|check|audit)\s+(?:audio|mp3|wav|flac|ogg|sound|dsp)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)


def _format_midi_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"MIDI inspection error: {rep.get('error', 'unknown')}"
    lines = [
        f"Native MIDI Musical & Hygiene Audit of `{rep['path']}` ({rep['elapsed_seconds']}s):",
        f"  • Format: {rep['format']} | Tracks: {rep['tracks']} | PPQ: {rep['ppq']} | BPM: {rep['bpm']} ({rep['tempo_changes']} tempo event(s)) | Time Sig: {rep['time_signature']}",
        f"  • Notes: {rep['total_notes']} total | Range: {rep['pitch_range']} | Mean Velocity: {rep['mean_velocity']} | Max Polyphony: {rep['max_polyphony']} | Length: {rep['duration_beats']} beats ({rep['duration_sec']}s)",
        f"  • Key Estimate (Krumhansl-Schmuckler): **{rep['estimated_key']}** (r={rep['key_confidence_r']}) | Out-of-scale: {rep['off_key_notes_count']} ({rep['off_key_notes_pct']}%)",
    ]
    if rep.get("note_preview"):
        lines.append(f"  • First notes: {' '.join(rep['note_preview'][:12])}")
    if rep.get("findings"):
        lines.append("  Diagnostics:")
        for fn in rep["findings"]:
            lines.append(f"    • {fn}")
    else:
        lines.append("  Diagnostics: 0 MIDI hygiene issues detected (no stuck notes, overlaps, or micro-glitches).")
    return "\n".join(lines)


def _format_audio_or_midi(rep: dict[str, Any]) -> str:
    if rep.get("format", "").startswith("SMF "):
        return _format_midi_report(rep)
    return base060._format_audio_report(rep)


def _build_unified_tril_060r1(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base060._build_unified_tril_060(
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

        m_midi = MIDI_CMD_RE.match(raw)
        if m_midi:
            rep = midi60.inspect_midi_file(m_midi.group(1).strip())
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_MIDI_MUSICAL_ANALYZER",
                "verdict": rep.get("estimated_key", "ERROR") if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": _format_midi_report(rep),
            }

        m_aud = AUDIO_ANY_CMD_RE.match(raw)
        if m_aud:
            rep = midi60.inspect_audio_any(m_aud.group(1).strip())
            if not _is_retry:
                base_tril.prev_user_turn = raw
            is_midi = rep.get("format", "").startswith("SMF ")
            return {
                "route": "TRIL_MIDI_MUSICAL_ANALYZER" if is_midi else "TRIL_AUDIO_DSP_INSPECTOR",
                "verdict": rep.get("estimated_key", "INSPECTED") if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": _format_audio_or_midi(rep),
            }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-060R1 (MIDI + MP3/WAV/FLAC/OGG + Vision UI + TRIL-LAM + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fast-midi", type=str, default=None, help="Zero-GPU MIDI note/key/hygiene analyzer.")
    ap.add_argument("--fast-audio", type=str, default=None, help="Zero-GPU MP3/WAV/FLAC/OGG DSP & FFT analyzer.")
    ap.add_argument("--fast-vision", type=str, default=None)
    ap.add_argument("--compare-images", nargs=2, metavar=("IMG_A", "IMG_B"), default=None)
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-060R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.fast_midi is not None:
        rep = midi60.inspect_midi_file(args.fast_midi)
        ans = _format_midi_report(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "TRIL_MIDI_MUSICAL_ANALYZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = midi60.inspect_audio_any(args.fast_audio)
        ans = _format_audio_or_midi(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = base060._format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = base060._format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-060R1", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-060R1", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-060R1", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-060R1 (MIDI + MP3/WAV/FLAC/OGG + Vision UI + TRIL-LAM + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_060r1(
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
                "version": "NEXUS-060R1",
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
