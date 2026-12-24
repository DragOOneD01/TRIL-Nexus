"""NEXUS-058: Full Recency-First Logic Audit + Bounded Dynamic Test Runner + Edge-Case Fuzzer + OpenCode CLI.

Reuses NEXUS-057 without modifying any prior delivered files (zero foreign LLMs, zero edits to user
source files, zero internet bytes persisted to disk):
  1. `analyze project <dir>` / `--fast-audit <dir>`: scans up to 500 files sorted newest-first
     (`mtime` descending) so active code is always audited first.
  2. `run checks <path>` / `dynamic test <path>` / `--dynamic-check <path> [--json]`: bounded
     dynamic verification (`py_compile` + `pytest` + C++ `-fsyntax-only` if compiler on PATH).
  3. `fuzz file <path>` / `edge test <path>` / `--fuzz <path> [--json]`: isolated subprocess
     edge-case fuzzer (`0`, `-1`, `[]`, `""`, `None`, `NaN`, `INT_MAX/MIN`) for pure functions.
  4. Audit-aware Working Memory tracks static + dynamic + fuzz results and reflects honestly.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus056_chat as base056
import nexus057_chat as base057
import nexus058_dynamic_auditor as dyn58

ROOT = Path(__file__).resolve().parent

DYNAMIC_CMD_RE = re.compile(
    r"^\s*(?:run\s+checks?|dynamic\s+(?:test|check|audit)|test\s+project)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)
FUZZ_CMD_RE = re.compile(
    r"^\s*(?:fuzz\s+(?:file)?|edge\s+test)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)


def _format_dynamic_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Dynamic verification error: {rep.get('error', 'unknown')}"
    status = "PASS" if rep.get("all_passed") else "ISSUES_FOUND"
    lines = [f"Dynamic verification of `{rep['target']}` ({status} | {rep.get('elapsed_seconds')}s):"]
    for c in rep.get("checks", []):
        tag = "PASS" if c.get("passed") is True else ("SKIP" if c.get("passed") is None else "FAIL")
        lines.append(f"  [{tag}] {c['check']}: {c['details']}")
    return "\n".join(lines)


def _format_fuzz_report(rep: dict[str, Any]) -> str:
    if not rep.get("ok"):
        return f"Edge-case fuzzer error: {rep.get('error', 'unknown')}"
    crashes = rep.get("crashes") or []
    lines = [
        f"Isolated edge-case fuzzing of `{rep['file']}` "
        f"(tested {rep.get('functions_tested', 0)} pure function(s) in {rep.get('elapsed_seconds')}s):"
    ]
    if rep.get("note"):
        lines.append(f"  Note: {rep['note']}")
    if crashes:
        lines.append(f"  Edge-case crashes found ({len(crashes)}):")
        for cr in crashes:
            lines.append(f"    • `{cr['function']}({cr['input']})` -> {cr['error']}")
    else:
        lines.append("  Result: 0 unhandled edge-case crashes (`0`, `-1`, `[]`, `''`, `None`, `NaN`, `INT_MAX/MIN`).")
    return "\n".join(lines)


def _answer_full_reflection(
    audit_rep: dict[str, Any] | None,
    dyn_rep: dict[str, Any] | None,
    fuzz_rep: dict[str, Any] | None,
    raw: str,
) -> str:
    if audit_rep is None:
        return "No project audit has been run yet in this session."
    base_txt = base057.answer_audit_followup(audit_rep, raw)
    extras: list[str] = []
    if audit_rep.get("mode") == "directory":
        untracked = audit_rep.get("untracked_beyond_cap", 0)
        extras.append(
            f"  4. Coverage status: scanned {audit_rep.get('files_scanned')}/{audit_rep.get('total_discovered', audit_rep.get('files_scanned'))} "
            f"files (newest-first; untracked beyond cap = {untracked})."
        )
    if dyn_rep is not None:
        extras.append(f"  5. Dynamic checks ALREADY run in this session: all_passed={dyn_rep.get('all_passed')} ({len(dyn_rep.get('checks', []))} check(s)).")
    else:
        extras.append("  5. Dynamic checks NOT yet run — type `run checks .` to execute bytecode/pytest/compiler checks.")
    if fuzz_rep is not None:
        extras.append(f"  6. Edge-case fuzzing ALREADY run: {fuzz_rep.get('functions_tested', 0)} function(s), {len(fuzz_rep.get('crashes', []))} crash(es).")
    else:
        extras.append("  6. Edge-case fuzzing NOT yet run — type `fuzz file <file.py>` to test boundary inputs.")
    return base_txt + "\n" + "\n".join(extras)


def _build_unified_tril_058(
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

    class UnifiedTRIL058(base055.UnifiedTRIL055):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.last_audit_report: dict[str, Any] | None = None
            self.last_dynamic_report: dict[str, Any] | None = None
            self.last_fuzz_report: dict[str, Any] | None = None

        def reset_dialog_state(self, new_journal_path: Path | None = None) -> None:
            super().reset_dialog_state(new_journal_path)
            self.last_audit_report = None
            self.last_dynamic_report = None
            self.last_fuzz_report = None

        def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
            t0 = time.perf_counter()
            raw = base054r1._fix_typos_54r1(text)

            # 1. Dynamic verification runner (`run checks .` / `dynamic test path`)
            m_dyn = DYNAMIC_CMD_RE.match(raw)
            if m_dyn:
                rep = dyn58.run_dynamic_verification(m_dyn.group(1).strip())
                if rep.get("ok"):
                    self.last_dynamic_report = rep
                if not _is_retry:
                    self.prev_user_turn = raw
                return {
                    "route": "DYNAMIC_VERIFICATION_RUNNER",
                    "verdict": "PASS" if rep.get("all_passed") else "ISSUES_FOUND",
                    "report": rep,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": _format_dynamic_report(rep),
                }

            # 2. Isolated edge-case fuzzer (`fuzz file nexus055_data_binder.py`)
            m_fz = FUZZ_CMD_RE.match(raw)
            if m_fz:
                rep = dyn58.fuzz_python_file_edges(m_fz.group(1).strip())
                if rep.get("ok"):
                    self.last_fuzz_report = rep
                if not _is_retry:
                    self.prev_user_turn = raw
                return {
                    "route": "EDGE_CASE_PROPERTY_FUZZER",
                    "verdict": f"CRASHES_{len(rep.get('crashes', []))}" if rep.get("ok") else "ERROR",
                    "report": rep,
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": _format_fuzz_report(rep),
                }

            # 3. Full Recency-First Static + Logic Audit (up to 500 files, newest first!)
            m_insp = base056.INSPECT_CMD_RE_56.match(raw)
            if m_insp:
                target = m_insp.group(1).strip()
                if target in (".", "..") or ("\\" in target) or ("/" in target) or ("." in target) or (Path(target).exists()):
                    rep = dyn58.inspect_project_full(target, max_files=500)
                    if rep.get("ok"):
                        self.last_audit_report = rep
                    if not _is_retry:
                        self.prev_user_turn = raw
                    ans = base057.format_logic_audit(rep)
                    if rep.get("mode") == "directory":
                        ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} files scanned (newest-first; untracked={rep['untracked_beyond_cap']})."
                    return {
                        "route": "LOCAL_PROJECT_FULL_LOGIC_AUDITOR",
                        "verdict": "AUDITED" if rep.get("ok") else "NOT_FOUND",
                        "report": rep,
                        "elapsed_seconds": round(time.perf_counter() - t0, 4),
                        "answer": ans,
                    }

            # 4. Audit-Aware Working Memory Reflection (tracks static + dynamic + fuzz status!)
            if self.last_audit_report is not None and base057.AUDIT_FOLLOWUP_RE.search(raw):
                if not _is_retry:
                    self.prev_user_turn = raw
                return {
                    "route": "WORKING_MEMORY_AUDIT_REFLECTION",
                    "verdict": "AUDIT_REFLECTED",
                    "elapsed_seconds": round(time.perf_counter() - t0, 4),
                    "answer": _answer_full_reflection(self.last_audit_report, self.last_dynamic_report, self.last_fuzz_report, raw),
                }

            return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)

    return UnifiedTRIL058(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=hlr_ckpt,
        journal_path=journal_path,
        profile_path=profile_path,
        device=device,
        allow_online=allow_online,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-058 (Full Logic Audit + Dynamic Runner + Edge Fuzzer + OpenCode CLI)")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-058-UNIFIED-NATIVE")
    args = ap.parse_args()

    # Zero-GPU instant CLI modes for OpenCode!
    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = dyn58.inspect_project_full(args.fast_audit, max_files=500)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} files scanned (newest-first; untracked={rep['untracked_beyond_cap']})."
        payload = {"version": "NEXUS-058", "route": "LOCAL_PROJECT_FULL_LOGIC_AUDITOR", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = _format_dynamic_report(rep)
        payload = {"version": "NEXUS-058", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = _format_fuzz_report(rep)
        payload = {"version": "NEXUS-058", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-058 (Full Logic Audit + Dynamic Runner + Edge Fuzzer + OpenCode CLI + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_058(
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
                "version": "NEXUS-058",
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
