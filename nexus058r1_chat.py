"""NEXUS-058R1: High-Precision Zero-Comment-False-Positive Auditor + Severity Sorting + External SDK Skip.

Reuses NEXUS-058 without modifying any prior delivered files (zero foreign LLMs, zero edits to
user files, zero internet bytes persisted to disk):
  - Strips C++ comments & strings before every check (zero `// new ...` false positives!).
  - Ignores exact IEEE-754 `0.0`/`0.0f` checks (flags only non-zero float literal equality).
  - Skips vendored SDK folders (`third_party`, `external`, `_deps`, `JUCE`, `vst3sdk`) and scans
    up to 1,000 owner source files (`src\` first, newest first).
  - Sorts findings strictly `HIGH -> MED -> INFO` and production code before `tests\`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import nexus056_chat as base056
import nexus057_chat as base057
import nexus058_chat as base058
import nexus058_dynamic_auditor as dyn58
import nexus058r1_auditor as aud58r1

ROOT = Path(__file__).resolve().parent


def _build_unified_tril_058r1(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base058._build_unified_tril_058(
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
        import nexus054r1_chat as base054r1
        t0 = time.perf_counter()
        raw = base054r1._fix_typos_54r1(text)
        m_insp = base056.INSPECT_CMD_RE_56.match(raw)
        if m_insp:
            target = m_insp.group(1).strip()
            if target in (".", "..") or ("\\" in target) or ("/" in target) or ("." in target) or (Path(target).exists()):
                rep = aud58r1.inspect_project_r1(target, max_files=1000)
                if rep.get("ok"):
                    base_tril.last_audit_report = rep
                if not _is_retry:
                    base_tril.prev_user_turn = raw
                ans = base057.format_logic_audit(rep)
                if rep.get("mode") == "directory":
                    ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
                return {
                    "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R1",
                    "verdict": "AUDITED" if rep.get("ok") else "NOT_FOUND",
                    "report": rep,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": ans,
                }
        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-058R1 (Precision C++/Python Auditor + Dynamic Runner + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-058R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = aud58r1.inspect_project_r1(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        payload = {"version": "NEXUS-058R1", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R1", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        payload = {"version": "NEXUS-058R1", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        payload = {"version": "NEXUS-058R1", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-058R1 (Precision C++/Python Auditor + Dynamic Runner + Edge Fuzzer + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_058r1(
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
                "version": "NEXUS-058R1",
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
