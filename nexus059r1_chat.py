"""NEXUS-059R1: Natural-Language TRIL-LAM & Project Audit Routing + Typo Tolerance.

Reuses NEXUS-059 without modifying any prior delivered files (zero foreign LLMs, strictly read-only
on user projects, zero internet bytes persisted to disk):
  - Understands natural multi-clause phrasing in ANY word order with typos, e.g.:
      'analazy project F:\\Trance VST\\src and plan fixes. do not write code'
      'inspect F:\\Trance VST and prepare a fix plan'
  - Extracts local Windows/relative paths cleanly even when followed by 'and plan fixes...' or
    extra instructions (like 'do not write code').
  - Prevents prompts referencing local drive paths (`F:\\...`, `C:\\...`) from ever being sent to
    `ACADEMY_DEEPEN_DOMAIN` on Brave Search.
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
import nexus058r1_auditor as aud58r1
import nexus059_chat as base059
import nexus059_lam_chainer as lam59

ROOT = Path(__file__).resolve().parent

AUDIT_TYPOS = (
    (r"\banalazy\b", "analyze"),
    (r"\banalize\b", "analyze"),
    (r"\banalyse\b", "analyze"),
    (r"\bproiect\b", "project"),
    (r"\bfixs\b", "fixes"),
)
WIN_PATH_RE = re.compile(
    r"[\"']([A-Za-z]:\\[^\"'\n]+)[\"']|"
    r"([A-Za-z]:\\[^\n\"']+?)(?=\s+(?:and\s+|then\s+|to\s+|for\s+|without\s+|do\s+not\b|don'?t\b)|[.;,?!]|$)",
    re.I,
)
PLAN_FIX_INTENT_RE = re.compile(r"\b(?:plan\s+fix(?:es)?|fix(?:es)?\s+plan|prepare\s+(?:a\s+)?fix|suggest\s+fix(?:es)?|lam)\b", re.I)
AUDIT_INTENT_RE = re.compile(r"\b(?:analyze|audit|inspect|review|scan)\b", re.I)


def _normalize_audit_typos(raw: str) -> str:
    s = raw.strip()
    for pat, rep in AUDIT_TYPOS:
        s = re.sub(pat, rep, s, flags=re.I)
    return s


def extract_target_path_natural(raw: str) -> str | None:
    """Extract a local Windows path or explicit '.' / 'nexus' target from natural multi-clause text."""
    norm = _normalize_audit_typos(raw)
    m_win = WIN_PATH_RE.search(norm)
    if m_win:
        cand = (m_win.group(1) or m_win.group(2) or "").strip(" .\"'")
        if cand:
            return cand
    # Fallback: relative folder right after 'project' / 'folder' / 'file'
    m_rel = re.search(
        r"\b(?:project|folder|dir|directory|file)\s+[\"']?(\.\.?|[A-Za-z0-9_./\\-]+\.[A-Za-z0-9]+|nexus)[\"']?",
        norm,
        re.I,
    )
    if m_rel:
        return m_rel.group(1).strip()
    return None


def _build_unified_tril_059r1(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base059._build_unified_tril_059(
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
        norm = _normalize_audit_typos(text)
        target = extract_target_path_natural(norm)

        if target is not None and (PLAN_FIX_INTENT_RE.search(norm) or AUDIT_INTENT_RE.search(norm)):
            if PLAN_FIX_INTENT_RE.search(norm):
                res = lam59.run_lam_action_chain(target, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
                if not _is_retry:
                    base_tril.prev_user_turn = norm
                return {
                    "route": "TRIL_LAM_ACTION_CHAIN",
                    "verdict": f"PLANNED_{len(res.get('fix_tasks', []))}_TASKS" if res.get("ok") else "ERROR",
                    "report": res,
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                    "answer": base059._format_lam_answer(res),
                }
            rep = aud58r1.inspect_project_r1(target, max_files=1000)
            if rep.get("ok"):
                base_tril.last_audit_report = rep
            if not _is_retry:
                base_tril.prev_user_turn = norm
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

        return orig_handle(norm, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-059R1 (Natural-Language TRIL-LAM + Precision Auditor + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lam-plan", type=str, default=None)
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-059R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.lam_plan is not None:
        res = lam59.run_lam_action_chain(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-059R1", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = aud58r1.inspect_project_r1(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-059R1", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R1", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-059R1", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-059R1", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-059R1 (Natural-Language TRIL-LAM + Precision Auditor + OpenCode CLI + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_059r1(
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
                "version": "NEXUS-059R1",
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
