"""NEXUS-059A: TRIL-LAM — 100% Native Autonomous Multi-Step Action Chainer + OpenCode Fix-Plan Generator.

Strictly aligned with AGENTS.md (zero external LLMs, strictly read-only on user target projects,
saves plans only under `runs/NEXUS-059-LAM-PLANS/`):
  Step 1 [AUDIT_PROJECT]:   High-precision comment-stripped audit (`nexus058r1_auditor`, src-first).
  Step 2 [DRILLDOWN_LINES]: Opens top flagged files and extracts exact line numbers + source lines
                            for every concrete issue (cycles, float equality, RT-audio, silent except).
  Step 3 [DYNAMIC_VERIFY]:  Runs bounded dynamic checks (`py_compile`, `pytest`, C++ `-fsyntax-only`).
  Step 4 [OPENCODE_PLAN]:   Emits a prioritized, structured Fix Plan (Markdown + JSON `fix_tasks[]`)
                            ready to hand directly to OpenCode!
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import write_json
import nexus051_project_inspector as insp51
import nexus056_deep_inspector as deep56
import nexus057_logic_auditor as logic57
import nexus058_dynamic_auditor as dyn58
import nexus058r1_auditor as aud58r1

ROOT = Path(__file__).resolve().parent


def _extract_exact_line_evidence(file_path: Path, finding: str) -> list[dict[str, Any]]:
    """Locate the exact line number(s) and snippet inside `file_path` matching `finding`."""
    if not file_path.exists() or not file_path.is_file():
        return []
    raw_lines = file_path.read_bytes()[:262_144].decode("utf-8", errors="replace").splitlines()
    hits: list[dict[str, Any]] = []

    pat: re.Pattern[str] | None = None
    if "non-zero float literal" in finding:
        pat = aud58r1.NONZERO_FLOAT_EQ_RE
    elif "Raw `new`" in finding:
        pat = aud58r1.RAW_NEW_CPP_RE
    elif "Real-time audio callback" in finding:
        pat = insp51.AUDIO_CALLBACK_RE
    elif "Unsafe unbounded C string" in finding:
        pat = deep56.UNSAFE_C_STR_RE
    elif "assignment inside `if" in finding:
        pat = logic57.CPP_ASSIGN_IN_IF_RE
    elif "Raw `.lock()`" in finding:
        pat = logic57.CPP_RAW_LOCK_RE
    elif "Silent `except" in finding:
        pat = re.compile(r"\bexcept\b")

    if pat is None:
        return []

    is_cpp = file_path.suffix.lower() in (".h", ".hpp", ".hh", ".c", ".cpp", ".cc", ".cxx")
    for idx, line in enumerate(raw_lines, 1):
        check_line = aud58r1.strip_cpp_comments_and_strings(line) if is_cpp else line
        if pat.search(check_line):
            hits.append({"line": idx, "code": line.strip()[:140]})
            if len(hits) >= 3:
                break
    return hits


def _recommend_action(finding: str) -> str:
    if "[CYCLE]" in finding:
        return "Break the circular `#include` by forward-declaring types in headers and moving implementation `#include`s into `.cpp` files (or extracting shared types into a leaf header)."
    if "[VST3/RT-AUDIO]" in finding:
        return "Remove allocations/locks (`push_back`, `new`, `mutex`) from the real-time audio callback; pre-allocate in `prepareToPlay` or pass events via a lock-free SPSC ring buffer."
    if "non-zero float literal" in finding:
        return "Replace exact `==`/`!=` on non-zero float literals with an epsilon check (`std::abs(a - b) <= 1e-5f`) to avoid IEEE-754 rounding drift."
    if "[MEMORY]" in finding:
        return "Replace raw `new` with RAII smart pointers (`std::unique_ptr` / `std::shared_ptr`) or value semantics."
    if "[SDK/ABI]" in finding:
        return "Use a C-ABI opaque handle (`void*` / `struct Handle*`) or POD buffers across DLL boundaries instead of STL types."
    if "Silent `except" in finding:
        return "Catch a specific exception type and log/handle the failure instead of swallowing it silently with `pass`."
    if "[ARCH] Function" in finding:
        return "Extract cohesive helper functions so each responsibility can be unit-tested independently."
    return "Review the flagged code location and add a targeted regression unit test."


def run_lam_action_chain(
    target_str: str,
    save_dir: Path | None = None,
    max_files: int = 1000,
) -> dict[str, Any]:
    """Execute the 4-step TRIL-LAM autonomous action chain strictly read-only on `target_str`."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    trace: list[str] = []

    # Step 1: High-Precision Project Audit
    t1 = time.perf_counter()
    audit_rep = aud58r1.inspect_project_r1(str(p), max_files=max_files)
    trace.append(
        f"1. [AUDIT_PROJECT] scanned {audit_rep.get('files_scanned', 1)} files "
        f"(HIGH={audit_rep.get('severity_counts', {}).get('HIGH', 0)}, "
        f"MED={audit_rep.get('severity_counts', {}).get('MED', 0)}, "
        f"cycles={audit_rep.get('cycles_found', 0)}) in {time.perf_counter() - t1:.2f}s"
    )

    # Step 2: Exact-Line Drill-Down on Top Concrete Findings
    t2 = time.perf_counter()
    raw_findings = (
        audit_rep.get("findings", [])
        if audit_rep.get("mode") == "directory"
        else [f"{p.name}: {fn}" for fn in (audit_rep.get("report") or {}).get("findings", [])]
    )
    fix_tasks: list[dict[str, Any]] = []
    files_drilled = 0

    for fn in raw_findings[:12]:
        prio = "P0-HIGH" if "[HIGH]" in fn else ("P1-MED" if "[MED]" in fn else "P2-INFO")
        if fn.startswith("[HIGH][CYCLE]"):
            fix_tasks.append({
                "priority": prio,
                "file": "(cross-file include graph)",
                "issue": fn,
                "lines": [],
                "recommended_action": _recommend_action(fn),
            })
            continue

        rel_str, _, msg = fn.partition(": ")
        fp = (p / rel_str) if p.is_dir() else p
        ev_lines = _extract_exact_line_evidence(fp, msg)
        if ev_lines:
            files_drilled += 1
        fix_tasks.append({
            "priority": prio,
            "file": rel_str,
            "issue": msg or fn,
            "lines": ev_lines,
            "recommended_action": _recommend_action(msg or fn),
        })

    trace.append(f"2. [DRILLDOWN_LINES] extracted exact line evidence across {files_drilled} flagged file(s) in {time.perf_counter() - t2:.2f}s")

    # Step 3: Bounded Dynamic Verification
    t3 = time.perf_counter()
    dyn_rep = dyn58.run_dynamic_verification(str(p), timeout_sec=15.0)
    dyn_summary = ", ".join(
        f"{c['check']}={'PASS' if c.get('passed') is True else ('SKIP' if c.get('passed') is None else 'FAIL')}"
        for c in dyn_rep.get("checks", [])
    )
    trace.append(f"3. [DYNAMIC_VERIFY] {dyn_summary} in {time.perf_counter() - t3:.2f}s")

    # Step 4: Synthesize OpenCode-Ready Fix Plan
    plan_lines = [
        f"# TRIL-LAM OpenCode Fix Plan for `{p}`",
        f"- **Files scanned**: {audit_rep.get('files_scanned', 1)} ({audit_rep.get('total_lines', (audit_rep.get('report') or {}).get('lines', 0))} lines)",
        f"- **Severity summary**: {audit_rep.get('severity_counts', {})} | **Cycles**: {audit_rep.get('cycles_found', 0)}",
        f"- **Dynamic checks**: {dyn_summary}",
        "",
        "## Action Trace",
    ] + [f"- {t}" for t in trace] + ["", "## Prioritized Fix Tasks (Ready for OpenCode)"]

    if not fix_tasks:
        plan_lines.append("- No static/logic issues detected. Proceed to unit/integration tests.")
    else:
        for i, task in enumerate(fix_tasks[:10], 1):
            plan_lines.append(f"### {i}. [{task['priority']}] `{task['file']}`")
            plan_lines.append(f"- **Issue**: {task['issue']}")
            for ln in task["lines"]:
                plan_lines.append(f"- **Line {ln['line']}**: `{ln['code']}`")
            plan_lines.append(f"- **Action**: {task['recommended_action']}")

    plan_md = "\n".join(plan_lines)
    saved_plan_path = ""
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^A-Za-z0-9_-]+", "_", p.name).strip("_") or "project"
        ts = time.time_ns()
        md_path = save_dir / f"fix_plan_{slug}_{ts}.md"
        json_path = save_dir / f"fix_plan_{slug}_{ts}.json"
        md_path.write_text(plan_md, encoding="utf-8")
        write_json(json_path, {
            "version": "NEXUS-059-TRIL-LAM",
            "target": str(p),
            "trace": trace,
            "severity_counts": audit_rep.get("severity_counts", {}),
            "cycles_found": audit_rep.get("cycles_found", 0),
            "dynamic_checks": dyn_rep.get("checks", []),
            "fix_tasks": fix_tasks,
        })
        saved_plan_path = str(md_path)
        trace.append(f"4. [OPENCODE_PLAN] saved Markdown + JSON plan to `{md_path.name}`")
    else:
        trace.append("4. [OPENCODE_PLAN] synthesized prioritized Fix Plan in RAM")

    return {
        "ok": True,
        "target": str(p),
        "trace": trace,
        "audit_summary": {
            "files_scanned": audit_rep.get("files_scanned", 1),
            "severity_counts": audit_rep.get("severity_counts", {}),
            "cycles_found": audit_rep.get("cycles_found", 0),
            "hotspots": audit_rep.get("top_depended_modules", []),
        },
        "dynamic_checks": dyn_rep.get("checks", []),
        "fix_tasks": fix_tasks,
        "saved_plan_path": saved_plan_path,
        "plan_markdown": plan_md,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }
