"""NEXUS-059: Unified 100% Native TRIL-Nexus + TRIL-LAM Autonomous Action Chainer & OpenCode Fix-Plan Generator.

Reuses NEXUS-058R1 without modifying any prior delivered files (zero foreign LLMs, strictly
read-only on user source projects, zero internet bytes persisted to disk):
  - Interactive commands:
      `fix plan F:\\Trance VST`
      `audit and prepare fix plan for F:\\Trance VST`
      `lam .`
  - Instant Zero-GPU OpenCode CLI:
      `nexus059_chat.py --lam-plan "F:\\Trance VST" [--json]`
  - Executes 4 autonomous steps: Precision Audit -> Exact-Line Drill-Down -> Dynamic Verify ->
    OpenCode-ready Markdown + JSON Fix Plan (saved under `runs/NEXUS-059-LAM-PLANS/`).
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
import nexus058r1_chat as base058r1
import nexus059_lam_chainer as lam59

ROOT = Path(__file__).resolve().parent
LAM_PLANS_DIR = ROOT / "runs" / "NEXUS-059-LAM-PLANS"

LAM_CMD_RE = re.compile(
    r"^\s*(?:(?:audit\s+and\s+)?(?:prepare|generate|build|create)?\s*fix\s+plan(?:\s+for)?|lam(?:\s+plan)?(?:\s+for)?)\s*[:,-]?\s*[\"']?([^\n\"']+)[\"']?\s*$",
    re.I,
)


def _format_lam_answer(res: dict[str, Any]) -> str:
    if not res.get("ok"):
        return f"TRIL-LAM error: {res.get('error', 'unknown')}"
    lines = [f"[TRIL-LAM 4-Step Autonomous Action Chain | {res['elapsed_seconds']}s]"]
    for step in res.get("trace", []):
        lines.append(f"  {step}")
    tasks = res.get("fix_tasks") or []
    lines.append(f"\nTop Prioritized Fix Tasks ({len(tasks)} total; ready for OpenCode):")
    for i, t in enumerate(tasks[:8], 1):
        lines.append(f"  {i}. [{t['priority']}] `{t['file']}` — {t['issue']}")
        for ln in t.get("lines", [])[:2]:
            lines.append(f"     L{ln['line']}: `{ln['code']}`")
        lines.append(f"     -> Action: {t['recommended_action']}")
    if res.get("saved_plan_path"):
        lines.append(f"\nSaved OpenCode Fix Plan (MD + JSON): {res['saved_plan_path']}")
    return "\n".join(lines)


def _build_unified_tril_059(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base058r1._build_unified_tril_058r1(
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
        m_lam = LAM_CMD_RE.match(raw)
        if m_lam:
            target = m_lam.group(1).strip()
            res = lam59.run_lam_action_chain(target, save_dir=LAM_PLANS_DIR, max_files=1000)
            if not _is_retry:
                base_tril.prev_user_turn = raw
            return {
                "route": "TRIL_LAM_ACTION_CHAIN",
                "verdict": f"PLANNED_{len(res.get('fix_tasks', []))}_TASKS" if res.get("ok") else "ERROR",
                "report": res,
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
                "answer": _format_lam_answer(res),
            }
        return orig_handle(text, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-059 (TRIL-LAM Action Chainer + Precision Auditor + OpenCode CLI)")
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=None)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lam-plan", type=str, default=None, help="Run 4-step zero-GPU TRIL-LAM Action Chain & emit OpenCode Fix Plan.")
    ap.add_argument("--fast-audit", type=str, default=None)
    ap.add_argument("--dynamic-check", type=str, default=None)
    ap.add_argument("--fuzz", type=str, default=None)
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-059-UNIFIED-NATIVE")
    args = ap.parse_args()

    # Zero-GPU instant OpenCode CLI modes
    if args.lam_plan is not None:
        res = lam59.run_lam_action_chain(args.lam_plan, save_dir=LAM_PLANS_DIR, max_files=1000)
        ans = _format_lam_answer(res)
        payload = {"version": "NEXUS-059", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = aud58r1.inspect_project_r1(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        payload = {"version": "NEXUS-059", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R1", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}
        print(json.dumps(payload, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-059", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-059", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-059 (TRIL-LAM Action Chainer + Precision Auditor + OpenCode CLI + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_059(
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
                "version": "NEXUS-059",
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
