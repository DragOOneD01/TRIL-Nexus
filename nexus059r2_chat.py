"""NEXUS-059R2: True Header-Only C++ Include Cycle Detection + Natural 'plan a fix' LAM Routing.

Reuses NEXUS-059R1 without modifying any prior delivered files (zero foreign LLMs, strictly
read-only on user projects, zero internet bytes persisted to disk):
  1. Fixes C++ `#include` cycle detection so cycles are computed strictly over header-to-header
     edges (`.h`/`.hpp`/`.hh` keyed by filename) instead of merging `.cpp` and `.hpp` by stem
     (eliminates false `.cpp -> *Internal.hpp -> .hpp` cycles!).
  2. Fixes `PLAN_FIX_INTENT_RE` to match natural phrasing with articles (`plan a fix`,
     `plan the fixes`, `prepare a fix`, `analize F:\\Trance VST\\src and plan a fix`).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

import nexus051_project_inspector as insp51
import nexus057_chat as base057
import nexus057_logic_auditor as logic57
import nexus058_chat as base058
import nexus058_dynamic_auditor as dyn58
import nexus058r1_auditor as aud58r1
import nexus059_chat as base059
import nexus059_lam_chainer as lam59
import nexus059r1_chat as base059r1

ROOT = Path(__file__).resolve().parent

PLAN_FIX_INTENT_RE_R2 = re.compile(
    r"\b(?:plan\s+(?:a\s+|the\s+|some\s+)?fix(?:es)?|fix(?:es)?\s+plan|"
    r"prepare\s+(?:a\s+|the\s+)?fix(?:es)?|suggest\s+(?:a\s+)?fix(?:es)?|lam)\b",
    re.I,
)
CPP_HEADER_EXTS = {".h", ".hpp", ".hh"}


def inspect_project_r2(target_str: str, max_files: int = 1000) -> dict[str, Any]:
    """High-precision project audit with TRUE header-only C++ include cycle detection."""
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}
    if p.is_file():
        return aud58r1.inspect_project_r1(str(p), max_files=max_files)

    all_matched: list[Path] = []
    for root_dir, dirs, filenames in os.walk(p):
        dirs[:] = sorted(d for d in dirs if d not in aud58r1.SKIP_DIRS_R1 and not d.startswith(".venv"))
        for fname in filenames:
            fp = Path(root_dir) / fname
            if fp.suffix.lower() in insp51.SUPPORTED_EXTS or fname == "CMakeLists.txt":
                all_matched.append(fp)

    all_matched.sort(key=lambda fp: (aud58r1._is_test_path(str(fp.relative_to(p))), -fp.stat().st_mtime))
    total_discovered = len(all_matched)
    matched = all_matched[:max_files]
    untracked_beyond_cap = max(0, total_discovered - len(matched))

    reports = [aud58r1.inspect_single_file_r1(f) for f in matched]
    total_lines = sum(r.get("lines", 0) for r in reports)
    ext_counts: dict[str, int] = {}
    tagged_findings: list[tuple[int, bool, str]] = []
    sev = {"HIGH": 0, "MED": 0, "INFO": 0}

    # Separate C++ header graph (by exact filename!) from Python module graph (by stem!)
    cpp_headers = {f.name for f in matched if f.suffix.lower() in CPP_HEADER_EXTS}
    py_stems = {f.stem for f in matched if f.suffix.lower() == ".py"}
    cpp_hdr_graph: dict[str, list[str]] = {}
    py_graph: dict[str, list[str]] = {}
    fan_in: dict[str, int] = defaultdict(int)

    for f, r in zip(matched, reports):
        ext = f.suffix.lower() or f.name
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
        rel = str(f.relative_to(p))
        is_test = aud58r1._is_test_path(rel)

        if f.suffix.lower() in CPP_HEADER_EXTS:
            hdr_edges = [Path(d).name for d in r.get("local_deps", []) if Path(d).name in cpp_headers and Path(d).name != f.name]
            cpp_hdr_graph[f.name] = hdr_edges
            for d in hdr_edges:
                fan_in[Path(d).stem] += 1
        elif f.suffix.lower() in (".cpp", ".cc", ".cxx", ".c"):
            # Count fan-in from .cpp files for hotspots, but NEVER add .cpp to header cycle graph!
            for d in r.get("local_deps", []):
                if Path(d).name in cpp_headers:
                    fan_in[Path(d).stem] += 1
        elif f.suffix.lower() == ".py":
            py_edges = [d for d in r.get("local_deps", []) if d in py_stems and d != f.stem]
            py_graph[f.stem] = py_edges
            for d in py_edges:
                fan_in[d] += 1

        for fn in r.get("findings", []):
            rk = aud58r1._severity_rank(fn)
            sev["HIGH" if rk == 0 else ("MED" if rk == 1 else "INFO")] += 1
            tagged_findings.append((rk, is_test, f"{rel}: {fn}"))

    cycles = logic57._detect_local_cycles(cpp_hdr_graph) + logic57._detect_local_cycles(py_graph)
    for cyc in cycles:
        tagged_findings.append((0, False, f"[HIGH][CYCLE] Circular header/module dependency: {' -> '.join(cyc)}"))
        sev["HIGH"] += 1

    tagged_findings.sort(key=lambda x: (x[0], x[1], x[2]))
    sorted_findings = [msg for _, _, msg in tagged_findings]
    hotspots = sorted(fan_in.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "ok": True,
        "mode": "directory",
        "root": str(p),
        "files_scanned": len(reports),
        "total_discovered": total_discovered,
        "untracked_beyond_cap": untracked_beyond_cap,
        "total_lines": total_lines,
        "by_extension": ext_counts,
        "severity_counts": sev,
        "cycles_found": len(cycles),
        "top_depended_modules": [{"module": m, "imported_by": c} for m, c in hotspots],
        "total_findings": len(sorted_findings),
        "findings": sorted_findings[:30],
    }


def run_lam_action_chain_r2(target_str: str, save_dir: Path | None = None, max_files: int = 1000) -> dict[str, Any]:
    """Run 4-step TRIL-LAM using the upgraded header-only C++ cycle auditor."""
    orig_fn = aud58r1.inspect_project_r1
    aud58r1.inspect_project_r1 = inspect_project_r2
    try:
        return lam59.run_lam_action_chain(target_str, save_dir=save_dir, max_files=max_files)
    finally:
        aud58r1.inspect_project_r1 = orig_fn


def _build_unified_tril_059r2(
    router_ckpt: Path | None,
    code_ckpt: Path | None,
    hlr_ckpt: Path | None,
    device: str,
    journal_path: Path,
    profile_path: Path,
    allow_online: bool,
):
    base_tril = base059r1._build_unified_tril_059r1(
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
        norm = base059r1._normalize_audit_typos(text)
        target = base059r1.extract_target_path_natural(norm)

        if target is not None and (PLAN_FIX_INTENT_RE_R2.search(norm) or base059r1.AUDIT_INTENT_RE.search(norm)):
            if PLAN_FIX_INTENT_RE_R2.search(norm):
                res = run_lam_action_chain_r2(target, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
                if not _is_retry:
                    base_tril.prev_user_turn = norm
                return {
                    "route": "TRIL_LAM_ACTION_CHAIN",
                    "verdict": f"PLANNED_{len(res.get('fix_tasks', []))}_TASKS" if res.get("ok") else "ERROR",
                    "report": res,
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                    "answer": base059._format_lam_answer(res),
                }
            rep = inspect_project_r2(target, max_files=1000)
            if rep.get("ok"):
                base_tril.last_audit_report = rep
            if not _is_retry:
                base_tril.prev_user_turn = norm
            ans = base057.format_logic_audit(rep)
            if rep.get("mode") == "directory":
                ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
            return {
                "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2",
                "verdict": "AUDITED" if rep.get("ok") else "NOT_FOUND",
                "report": rep,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
                "answer": ans,
            }

        return orig_handle(norm, allow_web=allow_web, _is_retry=_is_retry)

    base_tril.handle_turn = _patched_handle
    return base_tril


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-059R2 (Header-Only Cycle Auditor + Natural 'plan a fix' TRIL-LAM)")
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-059R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    if args.lam_plan is not None:
        res = run_lam_action_chain_r2(args.lam_plan, save_dir=base059.LAM_PLANS_DIR, max_files=1000)
        ans = base059._format_lam_answer(res)
        print(json.dumps({"version": "NEXUS-059R2", "route": "TRIL_LAM_ACTION_CHAIN", "report": res, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fast_audit is not None:
        t0 = time.perf_counter()
        rep = inspect_project_r2(args.fast_audit, max_files=1000)
        ans = base057.format_logic_audit(rep)
        if rep.get("mode") == "directory":
            ans += f"\n  Coverage: {rep['files_scanned']}/{rep['total_discovered']} owner files scanned (src-first; untracked={rep['untracked_beyond_cap']})."
        print(json.dumps({"version": "NEXUS-059R2", "route": "LOCAL_PROJECT_PRECISION_AUDITOR_R2", "elapsed_seconds": round(time.perf_counter() - t0, 4), "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.dynamic_check is not None:
        rep = dyn58.run_dynamic_verification(args.dynamic_check)
        ans = base058._format_dynamic_report(rep)
        print(json.dumps({"version": "NEXUS-059R2", "route": "DYNAMIC_VERIFICATION_RUNNER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    if args.fuzz is not None:
        rep = dyn58.fuzz_python_file_edges(args.fuzz)
        ans = base058._format_fuzz_report(rep)
        print(json.dumps({"version": "NEXUS-059R2", "route": "EDGE_CASE_PROPERTY_FUZZER", "report": rep, "answer": ans}, ensure_ascii=False) if args.json else ans)
        return

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-059R2 (Header-Only Cycle Auditor + Natural TRIL-LAM + OpenCode CLI + 1-Bit HLR)...", file=log_stream, flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    test_profiles = args.out_root / f"test_profiles_{time.time_ns()}.jsonl"
    live_profiles = args.out_root / "project_profiles.jsonl"

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        tril = _build_unified_tril_059r2(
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
                "version": "NEXUS-059R2",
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
