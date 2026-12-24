"""NEXUS-056: Unified 100% Native TRIL-Nexus + Fast Deep Project Auditor + OpenCode CLI/JSON Bridge.

Reuses NEXUS-055 without modifying any prior delivered files (zero foreign LLMs, zero edits to
user source files, zero internet bytes persisted to disk):
  1. Upgrades `LOCAL_PROJECT_INSPECTOR` to `nexus056_deep_inspector` (pruned `os.walk` < 0.1s even
     on huge repos with `.venv`/build/runs + deep C++/VST3/SDK/Python architectural diagnostics).
  2. Adds OpenCode / Automation CLI modes:
       - `--once "<prompt>" [--json]`: single-turn execution with clean JSON on stdout (startup
         logs routed to stderr when `--json` is enabled so tools/OpenCode parse stdout cleanly).
       - `--fast-audit <path> [--json]`: 50ms zero-GPU read-only project/file static audit!
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus056_deep_inspector as deep56

ROOT = Path(__file__).resolve().parent

INSPECT_CMD_RE_56 = re.compile(
    r"^\s*(?:inspect|analyze|review|audit|scan)\s+(?:file|folder|dir|directory|project|code)?\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)


def _format_deep_inspection(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Inspection error: {rep.get('error', 'unknown')}"
    if rep.get("mode") == "file":
        r = rep["report"]
        lines = [f"Deep read-only audit of `{r['path']}` ({r['lines']} lines):"]
        if r.get("includes"):
            lines.append(f"  Includes ({len(r['includes'])}): {', '.join(r['includes'][:10])}")
        if r.get("symbols"):
            lines.append(f"  Symbols: {', '.join(r['symbols'][:12])}")
        if r.get("findings"):
            lines.append(f"  Diagnostics ({len(r['findings'])}):")
            for fn in r["findings"]:
                lines.append(f"    • {fn}")
        else:
            lines.append("  Diagnostics: 0 static issues detected.")
        return "\n".join(lines)

    ext_str = ", ".join(f"{k}:{v}" for k, v in sorted((rep.get("by_extension") or {}).items()))
    lines = [
        f"Deep read-only project audit of `{rep['root']}` "
        f"({rep['files_scanned']} files, {rep['total_lines']} lines | {ext_str}):"
    ]
    if rep.get("findings"):
        lines.append(f"  Findings ({rep.get('total_findings', len(rep['findings']))} total; showing top {len(rep['findings'])}):")
        for fn in rep["findings"][:18]:
            lines.append(f"    • {fn}")
    else:
        lines.append("  Diagnostics: 0 static issues detected across scanned files.")
    return "\n".join(lines)


def _build_unified_tril_056(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    import nexus034_ephemeral_graph as r34
    import nexus041_router_train as r41_train
    import nexus042_code_train as r42_train
    import nexus054r1_chat as base054r1
    import nexus055_chat as base055

    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=device)
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=device)
    if hlr_ckpt is None:
        hlr_ckpt = r34.DEFAULT_HLR_CKPT

    class UnifiedTRIL056(base055.UnifiedTRIL055):
        def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
            t0 = time.perf_counter()
            raw = base054r1._fix_typos_54r1(text)

            m_insp = INSPECT_CMD_RE_56.match(raw)
            if m_insp:
                target = m_insp.group(1).strip()
                if target in (".", "..") or ("\\" in target) or ("/" in target) or ("." in target) or (Path(target).exists()):
                    rep = deep56.inspect_local_target_deep(target)
                    return {
                        "route": "LOCAL_PROJECT_INSPECTOR_DEEP",
                        "verdict": "INSPECTED" if rep.get("ok") else "NOT_FOUND",
                        "report": rep,
                        "elapsed_seconds": round(time.perf_counter() - t0, 4),
                        "answer": _format_deep_inspection(rep),
                    }

            return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)

    return UnifiedTRIL056(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        journal_path=journal_path,
        profile_path=profile_path,
        device=device,
        allow_online=allow_online,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-056 (Interactive + OpenCode CLI/JSON + Fast Audit)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None, help="Run a single prompt non-interactively (ideal for OpenCode/scripts).")
    ap.add_argument("--json", action="store_true", help="Emit clean machine-parseable JSON to stdout.")
    ap.add_argument("--fast-audit", type=str, default=None, help="Run 50ms zero-GPU read-only deep static audit on a file or folder.")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-056-UNIFIED-NATIVE")
    args = ap.parse_args()

    # Ultra-fast zero-GPU, zero-PyTorch-import path for OpenCode static auditing!
    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = deep56.inspect_local_target_deep(args.fast_audit)
        payload = {
            "version": "NEXUS-056",
            "route": "LOCAL_PROJECT_INSPECTOR_DEEP",
            "verdict": "INSPECTED" if rep.get("ok") else "NOT_FOUND",
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "report": rep,
            "answer": _format_deep_inspection(rep),
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(payload["answer"])
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-056 (Deep Auditor + OpenCode CLI/JSON + Structured Data + Working Memory + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_056(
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
                "version": "NEXUS-056",
                "route": res.get("route"),
                "verdict": res.get("verdict"),
                "verified": res.get("verified"),
                "elapsed_seconds": res.get("elapsed_seconds"),
                "answer": res.get("answer"),
                "providers_used": res.get("providers_used", []),
            }
            if "report" in res:
                clean["report"] = res["report"]
            if "schedule" in res:
                clean["schedule"] = res["schedule"]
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
