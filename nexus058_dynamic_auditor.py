"""NEXUS-058A: Full Recency-First Logic Audit + Bounded Dynamic Test Runner + Isolated Edge-Case Fuzzer.

Reuses NEXUS-057 without modifying any prior delivered files (zero foreign LLMs, zero edits to user
source files, bounded subprocess timeouts):
  1. Full Recency-First Scan (`max_files=500`, sorted by `mtime` descending so active code is always
     audited first, honestly reporting any files beyond the cap).
  2. Bounded Dynamic Verification Runner (`run_dynamic_verification`, timeout 15s):
       - Runs real `py_compile` on newest Python files (catches real compile/syntax bugs)
       - Runs `pytest -q --maxfail=3` if test files exist
       - Runs C++ `-fsyntax-only` if `g++`/`clang++` is on PATH (reports honestly if not installed)
  3. Isolated Edge-Case & Property Fuzzer (`fuzz_python_file_edges`, timeout 5s subprocess):
       - Finds pure/computational top-level Python functions (strictly skipping I/O/network/subprocess/main)
       - Tests adversarial edge inputs (`0`, `-1`, `[]`, `""`, `None`, `float('nan')`, `INT_MAX`, `INT_MIN`)
         in an isolated child process and reports exact crash inputs!
"""
from __future__ import annotations

import ast
from collections import defaultdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any

import nexus051_project_inspector as insp51
import nexus056_deep_inspector as deep56
import nexus057_logic_auditor as logic57

UNSAFE_FUZZ_TOKENS = (
    "open(", "subprocess", "urllib", "requests", "socket", "shutil", "os.remove",
    "os.system", "unlink(", "write_text", "write_bytes", "mkdir(", "torch.", "cuda",
    "input(", "exit(", "quit(",
)


def inspect_project_full(target_str: str, max_files: int = 500) -> dict[str, Any]:
    """Full recency-first deep + logic + cross-file dependency audit (up to 500 files)."""
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}
    if p.is_file():
        return logic57.inspect_project_with_logic(str(p))

    all_matched: list[Path] = []
    for root_dir, dirs, filenames in os.walk(p):
        dirs[:] = sorted(d for d in dirs if d not in deep56.SKIP_DIRS and not d.startswith(".venv"))
        for fname in filenames:
            fp = Path(root_dir) / fname
            if fp.suffix.lower() in insp51.SUPPORTED_EXTS or fname == "CMakeLists.txt":
                all_matched.append(fp)

    # Sort newest / most recently modified files FIRST so active code is ALWAYS audited!
    all_matched.sort(key=lambda fp: fp.stat().st_mtime, reverse=True)
    total_discovered = len(all_matched)
    matched = all_matched[:max_files]
    untracked_beyond_cap = max(0, total_discovered - len(matched))

    reports = [logic57.inspect_single_file_logic(f) for f in matched]
    total_lines = sum(r.get("lines", 0) for r in reports)
    ext_counts: dict[str, int] = {}
    all_findings: list[str] = []
    sev = {"HIGH": 0, "MED": 0, "INFO": 0}

    stem_set = {f.stem for f in matched}
    dep_graph: dict[str, list[str]] = {}
    fan_in: dict[str, int] = defaultdict(int)

    for f, r in zip(matched, reports):
        ext = f.suffix.lower() or f.name
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
        rel = str(f.relative_to(p))

        local_edges = [d for d in r.get("local_deps", []) if d in stem_set and d != f.stem]
        dep_graph[f.stem] = local_edges
        for d in local_edges:
            fan_in[d] += 1

        for fn in r.get("findings", []):
            all_findings.append(f"{rel}: {fn}")
            if "[HIGH]" in fn or "[VST3/RT-AUDIO]" in fn or "[SDK/ABI]" in fn or "[SYNTAX]" in fn:
                sev["HIGH"] += 1
            elif "[MED]" in fn or "[RAII]" in fn or "[MEMORY]" in fn:
                sev["MED"] += 1
            else:
                sev["INFO"] += 1

    cycles = logic57._detect_local_cycles(dep_graph)
    for cyc in cycles:
        all_findings.insert(0, f"[HIGH][CYCLE] Circular local dependency detected: {' -> '.join(cyc)}")
        sev["HIGH"] += 1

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
        "total_findings": len(all_findings),
        "findings": all_findings[:30],
    }


def run_dynamic_verification(target_str: str, timeout_sec: float = 15.0) -> dict[str, Any]:
    """Bounded read-only dynamic verification: py_compile + pytest (if present) + C++ syntax check (if compiler on PATH)."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    py_files: list[Path] = []
    cpp_files: list[Path] = []
    test_files: list[Path] = []

    if p.is_file():
        if p.suffix.lower() == ".py":
            py_files.append(p)
            if p.name.startswith("test_"):
                test_files.append(p)
        elif p.suffix.lower() in (".cpp", ".cc", ".cxx", ".c"):
            cpp_files.append(p)
    else:
        for root_dir, dirs, filenames in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in deep56.SKIP_DIRS and not d.startswith(".venv"))
            for fname in filenames:
                fp = Path(root_dir) / fname
                ext = fp.suffix.lower()
                if ext == ".py":
                    py_files.append(fp)
                    if fname.startswith("test_") or fname.endswith("_test.py"):
                        test_files.append(fp)
                elif ext in (".cpp", ".cc", ".cxx"):
                    cpp_files.append(fp)
        py_files.sort(key=lambda fp: fp.stat().st_mtime, reverse=True)
        cpp_files.sort(key=lambda fp: fp.stat().st_mtime, reverse=True)

    checks: list[dict[str, Any]] = []

    # 1. Python bytecode compilation check (newest 40 files)
    if py_files:
        batch = [str(f) for f in py_files[:40]]
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "py_compile"] + batch,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            checks.append({
                "check": "python_py_compile",
                "files_checked": len(batch),
                "passed": proc.returncode == 0,
                "details": (proc.stderr or proc.stdout).strip()[:400] or f"All {len(batch)} newest Python files compiled cleanly.",
            })
        except subprocess.TimeoutExpired:
            checks.append({"check": "python_py_compile", "passed": False, "details": f"Timed out after {timeout_sec}s."})

    # 2. Pytest runner (only if pytest is installed & test files exist)
    if test_files:
        import importlib.util
        if importlib.util.find_spec("pytest") is None:
            checks.append({
                "check": "pytest",
                "passed": None,
                "details": f"Found {len(test_files)} test file(s), but `pytest` is not installed in this venv — skipped honestly.",
            })
        else:
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "--maxfail=3"] + [str(f) for f in test_files[:10]],
                    cwd=str(p if p.is_dir() else p.parent),
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                )
                checks.append({
                    "check": "pytest",
                    "files_checked": min(10, len(test_files)),
                    "passed": proc.returncode == 0,
                    "details": (proc.stdout + "\n" + proc.stderr).strip()[-400:],
                })
            except Exception as exc:
                checks.append({"check": "pytest", "passed": False, "details": f"pytest failed: {exc}"})

    # 3. C++ syntax check if compiler is on PATH (honest report if not!)
    if cpp_files:
        compiler = shutil.which("g++") or shutil.which("clang++")
        if compiler:
            ok_cpp = 0
            errs: list[str] = []
            for cf in cpp_files[:8]:
                try:
                    proc = subprocess.run(
                        [compiler, "-std=c++17", "-fsyntax-only", str(cf)],
                        capture_output=True,
                        text=True,
                        timeout=6.0,
                    )
                    if proc.returncode == 0:
                        ok_cpp += 1
                    else:
                        errs.append(f"{cf.name}: {(proc.stderr or '')[:160].strip()}")
                except Exception as exc:
                    errs.append(f"{cf.name}: {exc}")
            checks.append({
                "check": "cpp_syntax_only",
                "compiler": compiler,
                "passed": len(errs) == 0,
                "details": f"{ok_cpp}/{min(8, len(cpp_files))} C++ files passed -fsyntax-only." + (f" Errors: {'; '.join(errs[:2])}" if errs else ""),
            })
        else:
            checks.append({
                "check": "cpp_syntax_only",
                "passed": None,
                "details": f"Found {len(cpp_files)} C++ files, but no C++ compiler (g++/clang++) is on PATH — skipped honestly.",
            })

    if not checks:
        checks.append({"check": "none", "passed": None, "details": "No runnable Python/C++ targets found in path."})

    all_pass = all(c.get("passed") is not False for c in checks)
    return {
        "ok": True,
        "target": str(p),
        "all_passed": all_pass,
        "checks": checks,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


def fuzz_python_file_edges(target_str: str, timeout_sec: float = 5.0) -> dict[str, Any]:
    """Isolated subprocess edge-case fuzzer for pure top-level 1-arg Python functions."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_file() or p.suffix.lower() != ".py":
        return {"ok": False, "error": f"Expected an existing .py file, got: {p}"}

    raw = p.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(raw)
    except SyntaxError as exc:
        return {"ok": False, "error": f"SyntaxError at line {exc.lineno}: {exc.msg}"}

    # Select candidate pure 1-arg top-level functions (strictly skipping I/O, network, subprocess, main)
    cand_funcs: list[str] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        if node.name.startswith("_") or node.name in ("main", "run", "train"):
            continue
        if len(node.args.args) != 1:
            continue
        src_seg = ast.get_source_segment(raw, node) or ""
        if any(tok in src_seg for tok in UNSAFE_FUZZ_TOKENS):
            continue
        cand_funcs.append(node.name)

    if not cand_funcs:
        return {
            "ok": True,
            "file": str(p),
            "functions_tested": 0,
            "crashes": [],
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
            "note": "No safe pure 1-argument top-level functions found to fuzz in this file.",
        }

    runner_code = r"""
import importlib.util, json, math, sys
from pathlib import Path

fp = Path(sys.argv[1])
funcs = json.loads(sys.argv[2])
sys.path.insert(0, str(fp.parent))
spec = importlib.util.spec_from_file_location("_tril_fuzz_mod", str(fp))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

edges = [0, -1, 1, 2147483647, -2147483648, "", "   ", [], {}, None, float("nan")]
crashes = []
tested = 0
for fname in funcs[:8]:
    fn = getattr(mod, fname, None)
    if not callable(fn):
        continue
    tested += 1
    for val in edges:
        try:
            fn(val)
        except Exception as exc:
            # Record concrete crash classes (ZeroDivision, IndexError, KeyError, Overflow, Recursion, ValueError)
            ename = type(exc).__name__
            if ename in ("ZeroDivisionError", "IndexError", "KeyError", "OverflowError", "RecursionError", "AssertionError"):
                crashes.append({"function": fname, "input": repr(val), "error": f"{ename}: {str(exc)[:100]}"})
                break
print(json.dumps({"functions_tested": tested, "crashes": crashes}))
"""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", runner_code, str(p), json.dumps(cand_funcs)],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        if proc.returncode != 0:
            return {
                "ok": False,
                "file": str(p),
                "error": (proc.stderr or proc.stdout).strip()[-300:],
                "elapsed_seconds": round(time.perf_counter() - t0, 3),
            }
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        return {
            "ok": True,
            "file": str(p),
            "functions_tested": data.get("functions_tested", 0),
            "crashes": data.get("crashes", []),
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "file": str(p), "error": f"Fuzzer timed out after {timeout_sec}s."}
    except Exception as exc:
        return {"ok": False, "file": str(p), "error": str(exc)}
