"""NEXUS-060: Unified 100% Native TRIL-Nexus + Multimodal Vision UI & Audio WAV DSP/FFT Inspector.

Reuses NEXUS-059R2 without modifying any prior delivered files (zero new pip dependencies, zero
foreign LLMs, strictly read-only on user files, zero internet bytes persisted to disk):
  - Interactive commands:
      `inspect image F:\\Trance VST\\screenshot.png`
      `compare images "a.png" "b.png"`
      `inspect audio F:\\Trance VST\\export.wav`
  - Instant Zero-GPU OpenCode CLI:
      `nexus060_chat.py --fast-vision <img.png|bmp> [--json]`
      `nexus060_chat.py --compare-images <imgA> <imgB> [--json]`
      `nexus060_chat.py --fast-audio <audio.wav> [--json]`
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
import nexus060_multimodal as mm60

ROOT = Path(__file__).resolve().parent

VISION_CMD_RE = re.compile(
    r"^\s*(?:inspect|analyze|analize|analazy|check|audit)\s+(?:image|img|ui|screenshot|frame)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)
AUDIO_CMD_RE = re.compile(
    r"^\s*(?:inspect|analyze|analize|analazy|check|audit)\s+(?:audio|wav|sound|dsp)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)
COMPARE_IMG_RE = re.compile(
    r"^\s*compare\s+images?\s+[\"']([^\"']+)[\"']\s+(?:and\s+|vs\s+)?[\"']([^\"']+)[\"']\s*$",
    re.I,
)


def _format_vision_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Vision inspection error: {rep.get('error', 'unknown')}"
    lines = [
        f"Native Vision UI/Frame Audit of `{rep['path']}` ({rep['elapsed_seconds']}s):",
        f"  • Resolution: {rep['width']}x{rep['height']} (aspect {rep['aspect_ratio']})",
        f"  • Luminance: mean={rep['mean_luminance']}/255, std={rep['std_luminance']} | WCAG Contrast={rep['wcag_contrast_ratio']}:1",
        f"  • Border clipping edges: {', '.join(rep['clipped_edges']) if rep['clipped_edges'] else 'none'}",
    ]
    if rep.get("findings"):
        lines.append("  Diagnostics:")
        for fn in rep["findings"]:
            lines.append(f"    • {fn}")
    else:
        lines.append("  Diagnostics: 0 visual/UI issues detected.")
    return "\n".join(lines)


def _format_diff_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Visual diff error: {rep.get('error', 'unknown')}"
    return (
        f"Visual Regression Diff ({rep['resolution']} | {rep['elapsed_seconds']}s):\n"
        f"  • Identical: {rep['identical']} | Changed pixels: {rep['changed_pixels_pct']}%\n"
        f"  • MAE: {rep['mae']} | PSNR: {rep['psnr_db']} dB | Changed bbox (xyxy): {rep['changed_bbox_xyxy']}"
    )


def _format_audio_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Audio DSP inspection error: {rep.get('error', 'unknown')}"
    b = rep["spectral_bands"]
    lines = [
        f"Native Audio WAV DSP & FFT Audit of `{rep['path']}` ({rep['elapsed_seconds']}s):",
        f"  • Format: {rep['sample_rate_hz']} Hz, {rep['channels']}ch, {rep['bit_depth']}-bit PCM, {rep['duration_sec']}s",
        f"  • Levels: Peak={rep['peak_dbfs']} dBFS | RMS={rep['rms_dbfs']} dBFS | Crest={rep['crest_factor_db']} dB | Clipped={rep['clipped_samples']}",
        f"  • Signal hygiene: DC offset={rep['dc_offset']} | Stereo correlation={rep['stereo_correlation']}",
        f"  • FFT Spectrum: Sub(20-60Hz)={b['sub_20_60hz_pct']}% | Bass(60-250Hz)={b['bass_60_250hz_pct']}% | Mids(250-2kHz)={b['mids_250_2khz_pct']}% | Highs(2k-20kHz)={b['highs_2k_20khz_pct']}%",
    ]
    if rep.get("findings"):
        lines.append("  Diagnostics:")
        for fn in rep["findings"]:
            lines.append(f"    • {fn}")
    else:
        lines.append("  Diagnostics: 0 DSP/clipping/phase issues detected.")
    return "\n".join(lines)


def _build_unified_tril_060(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base059r2._build_unified_tril_059r2(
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

        m_cmp = COMPARE_IMG_RE.match(raw)
        if m_cmp:
            rep = mm60.compare_images_visual_diff(m_cmp.group(1), m_cmp.group(2))
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_VISION_DIFF",
                "verdict": "IDENTICAL" if rep.get("identical") else ("DIFF_FOUND" if rep.get("ok") else "ERROR"),
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": _format_diff_report(rep),
            }

        m_vis = VISION_CMD_RE.match(raw)
        if m_vis:
            rep = mm60.inspect_image_ui(m_vis.group(1).strip())
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_VISION_UI_INSPECTOR",
                "verdict": "INSPECTED" if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": _format_vision_report(rep),
            }

        m_aud = AUDIO_CMD_RE.match(raw)
        if m_aud:
            rep = mm60.inspect_audio_wav(m_aud.group(1).strip())
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_AUDIO_DSP_INSPECTOR",
                "verdict": "INSPECTED" if rep.get("ok") else "ERROR",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": _format_audio_report(rep),
            }

        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-060 (Multimodal Vision UI + WAV DSP/FFT + TRIL-LAM + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fast-vision", type=str, default=None, help="Zero-GPU PNG/BMP UI & clipping audit.")
    ap.add_argument("--compare-images", nargs=2, metavar=("IMG_A", "IMG_B"), default=None, help="Zero-GPU visual regression diff.")
    ap.add_argument("--fast-audio", type=str, default=None, help="Zero-GPU WAV DSP & FFT spectrum audit.")
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-060-UNIFIED-NATIVE")
    args = ap.parse_args()

    # Instant Zero-GPU Multimodal & LAM CLI modes for OpenCode
    if args.fast_vision is not None:
        rep = mm60.inspect_image_ui(args.fast_vision)
        ans = _format_vision_report(rep)
        print(json.dumps({"version": "NEXUS-060", "route": "TRIL_VISION_UI_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.compare_images is not None:
        rep = mm60.compare_images_visual_diff(args.compare_images[0], args.compare_images[1])
        ans = _format_diff_report(rep)
        print(json.dumps({"version": "NEXUS-060", "route": "TRIL_VISION_DIFF", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audio is not None:
        rep = mm60.inspect_audio_wav(args.fast_audio)
        ans = _format_audio_report(rep)
        print(json.dumps({"version": "NEXUS-060", "route": "TRIL_AUDIO_DSP_INSPECTOR", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.lam_plan is not None:
        res = base059r2.run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-060", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = base059r2.inspect_project_r2(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-060", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-060", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-060", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-060 (Multimodal Vision UI + WAV DSP/FFT + TRIL-LAM + Precision Auditor + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_060(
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
                "version": "NEXUS-060",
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
