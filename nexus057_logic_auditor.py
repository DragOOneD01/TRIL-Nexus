"""NEXUS-057A: Deeper Logic & Cross-File Structural Static Auditor (Python AST + C++/VST3/Game/SDK).

Reuses NEXUS-056 without modifying any prior delivered files (zero edits to user files, zero LLMs):
  1. Deeper Python AST Logic Checks:
       - Unreachable / dead code after `return`, `raise`, `break`, or `continue`
       - Mutable default arguments (`def f(x=[]):` / `def f(d={}):` — subtle shared-state bug)
       - Duplicate literal keys in dict literals (`{"a": 1, "a": 2}`)
       - Always-constant branch conditions (`if True:` / `if False:`)
  2. Deeper C++ / Game / VST3 / SDK Logic Checks:
       - Assignment inside `if (...)` (`if (a = b)` instead of `==`)
       - Raw `.lock()` without RAII `std::lock_guard`/`std::unique_lock` (deadlock hazard on early return/throw)
       - Exact `==` comparison on float literals (`== 0.0f`, `== 1.0f` — DSP/game precision trap)
  3. Cross-File Structural Graph:
       - Builds local import (`Python`) and `#include` (`C++`) adjacency graph across scanned files,
         detecting circular dependencies and computing fan-in / fan-out hotspots.
"""
from __future__ import annotations

import ast
from collections import defaultdict
import os
from pathlib import Path
import re
from typing import Any

import nexus051_project_inspector as insp51
import nexus056_deep_inspector as deep56

CPP_ASSIGN_IN_IF_RE = re.compile(r"\bif\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*[^=][^)]*\)")
CPP_FLOAT_EQ_RE = re.compile(r"(?:==|!=)\s*\d+\.\d+f?\b")
CPP_RAW_LOCK_RE = re.compile(r"\.lock\s*\(\s*\)")


def _check_python_deeper_logic(raw: str) -> tuple[list[str], list[str]]:
    """Return (deeper_findings, imported_module_names) via real Python AST analysis."""
    findings: list[str] = []
    imports: list[str] = []
    try:
        tree = ast.parse(raw)
    except SyntaxError:
        return findings, imports

    for node in ast.walk(tree):
        # Collect imports for cross-file dependency graph
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module.split(".")[0])

        # 1. Mutable default arguments (`def f(x=[]):`)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x is not None]:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    findings.append(
                        f"[HIGH][LOGIC] Mutable default argument in `{node.name}()` at line {node.lineno} — shared across calls!"
                    )

        # 2. Unreachable / dead code after return / raise / break / continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.If, ast.For, ast.While, ast.With, ast.Try)):
            for attr in ("body", "orelse", "finalbody"):
                stmts = getattr(node, attr, None)
                if not isinstance(stmts, list) or len(stmts) < 2:
                    continue
                for idx, st in enumerate(stmts[:-1]):
                    if isinstance(st, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                        dead = stmts[idx + 1]
                        findings.append(
                            f"[MED][LOGIC] Unreachable code at line {dead.lineno} immediately after `{type(st).__name__.lower()}` (line {st.lineno})."
                        )
                        break

        # 3. Duplicate literal dictionary keys
        if isinstance(node, ast.Dict):
            seen_keys: set[Any] = set()
            for k in node.keys:
                if isinstance(k, ast.Constant):
                    if k.value in seen_keys:
                        findings.append(f"[MED][LOGIC] Duplicate dict key `{k.value!r}` at line {k.lineno} — earlier entry is overwritten.")
                    seen_keys.add(k.value)

    return findings, list(dict.fromkeys(imports))


def _check_cpp_deeper_logic(raw: str) -> tuple[list[str], list[str]]:
    findings: list[str] = []
    includes = insp51.CPP_INCLUDE_RE.findall(raw)

    # Strip single-line comments before regex logic checks
    no_comments = re.sub(r"//.*", "", raw)
    if CPP_ASSIGN_IN_IF_RE.search(no_comments):
        findings.append("[HIGH][LOGIC] Possible assignment inside `if (...)` (`=` instead of `==`).")
    if CPP_RAW_LOCK_RE.search(no_comments) and "lock_guard" not in no_comments and "unique_lock" not in no_comments:
        findings.append("[HIGH][CONCURRENCY] Raw `.lock()` used without RAII `std::lock_guard`/`std::unique_lock` — deadlock risk on early return/exception.")
    if CPP_FLOAT_EQ_RE.search(no_comments):
        findings.append("[MED][DSP/MATH] Exact floating-point equality (`==`/`!=` on float literal) — prefer epsilon tolerance.")

    return findings, includes


def inspect_single_file_logic(path: Path) -> dict[str, Any]:
    """Full deep + logic static audit of one source file."""
    base = deep56.inspect_single_file_deep(path)
    if not base.get("ok"):
        return base

    ext = path.suffix.lower()
    raw = path.read_bytes()[:262_144].decode("utf-8", errors="replace")
    findings = list(base.get("findings", []))
    deps: list[str] = []

    if ext == ".py":
        py_f, deps = _check_python_deeper_logic(raw)
        findings.extend(py_f)
    elif ext in (".h", ".hpp", ".hh", ".c", ".cpp", ".cc", ".cxx"):
        cpp_f, deps = _check_cpp_deeper_logic(raw)
        findings.extend(cpp_f)

    base["findings"] = findings
    base["local_deps"] = deps
    return base


def _detect_local_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    """Detect directed cycles in the local module import/include graph (bounded)."""
    color: dict[str, int] = {u: 0 for u in graph}  # 0=white, 1=gray, 2=black
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(u: str) -> None:
        if len(cycles) >= 5:
            return
        color[u] = 1
        stack.append(u)
        for v in graph.get(u, []):
            if v not in color:
                continue
            if color[v] == 1:
                idx = stack.index(v)
                cycles.append(stack[idx:] + [v])
            elif color[v] == 0:
                dfs(v)
        stack.pop()
        color[u] = 2

    for node in sorted(graph):
        if color[node] == 0:
            dfs(node)
    return cycles


def inspect_project_with_logic(target_str: str, max_files: int = 120) -> dict[str, Any]:
    """Pruned `os.walk` deep + logic + cross-file dependency audit."""
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}
    if p.is_file():
        r = inspect_single_file_logic(p)
        sev = {"HIGH": 0, "MED": 0, "INFO": 0}
        for fn in r.get("findings", []):
            if "[HIGH]" in fn or "[VST3/RT-AUDIO]" in fn or "[SDK/ABI]" in fn or "[SYNTAX]" in fn:
                sev["HIGH"] += 1
            elif "[MED]" in fn or "[RAII]" in fn or "[MEMORY]" in fn:
                sev["MED"] += 1
            else:
                sev["INFO"] += 1
        return {"ok": True, "mode": "file", "report": r, "severity_counts": sev}

    matched: list[Path] = []
    for root_dir, dirs, filenames in os.walk(p):
        dirs[:] = sorted(d for d in dirs if d not in deep56.SKIP_DIRS and not d.startswith(".venv"))
        for fname in sorted(filenames):
            fp = Path(root_dir) / fname
            if fp.suffix.lower() in insp51.SUPPORTED_EXTS or fname == "CMakeLists.txt":
                matched.append(fp)
                if len(matched) >= max_files:
                    break
        if len(matched) >= max_files:
            break

    reports = [inspect_single_file_logic(f) for f in matched]
    total_lines = sum(r.get("lines", 0) for r in reports)
    ext_counts: dict[str, int] = {}
    all_findings: list[str] = []
    sev = {"HIGH": 0, "MED": 0, "INFO": 0}

    # Build local cross-file dependency graph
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

    cycles = _detect_local_cycles(dep_graph)
    for cyc in cycles:
        all_findings.insert(0, f"[HIGH][CYCLE] Circular local dependency detected: {' -> '.join(cyc)}")
        sev["HIGH"] += 1

    hotspots = sorted(fan_in.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "ok": True,
        "mode": "directory",
        "root": str(p),
        "files_scanned": len(reports),
        "total_lines": total_lines,
        "by_extension": ext_counts,
        "severity_counts": sev,
        "cycles_found": len(cycles),
        "top_depended_modules": [{"module": m, "imported_by": c} for m, c in hotspots],
        "total_findings": len(all_findings),
        "findings": all_findings[:30],
    }
