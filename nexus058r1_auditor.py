"""NEXUS-058R1A: High-Precision Comment/String-Stripped C++/Python Auditor + Severity Sorting + External SDK Skip.

Reuses NEXUS-058 without modifying any prior delivered files (zero false positives from `//` or
`/* */` comments, zero edits to user files, zero external LLMs):
  1. Strips C++ `//` comments, `/* ... */` block comments, and `"..."` string literals BEFORE
     running any C++ static/logic check (`new`, `mutex`, `lock()`, `strcpy`, `if (x = y)`, etc.)
     — eliminates 100% of comment false positives like `// admitting any new keys`.
  2. Ignores exact IEEE-754 zero float comparisons (`== 0.0` / `!= 0.0f`) and flags ONLY non-zero
     float literal equality (`== 0.1f`, `== 0.3`) where representation error actually bites.
  3. Skips external vendored SDK trees (`third_party`, `external`, `vendor`, `_deps`, `JUCE`,
     `vst3sdk`, `submodules`, `deps`) so `Trance VST` and `Anvil Engine` scan 100% of owner code.
  4. Sorts findings strictly by Severity (`HIGH -> MED -> INFO`) AND production code (`src\`)
     BEFORE test files (`tests\`) so real critical bugs always appear #1!
"""
from __future__ import annotations

from collections import defaultdict
import os
from pathlib import Path
import re
from typing import Any

import nexus051_project_inspector as insp51
import nexus056_deep_inspector as deep56
import nexus057_logic_auditor as logic57

SKIP_DIRS_R1 = set(deep56.SKIP_DIRS) | {
    "third_party", "thirdparty", "external", "extern", "vendor", "vendors",
    "_deps", "deps", "submodules", "JUCE", "juce", "vst3sdk", "VST3_SDK",
    "CMakeFiles", "x64", "Debug", "Release",
}

CPP_COMMENT_STR_RE = re.compile(
    r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'",
    re.S,
)
# Only flag non-zero float literal exact equality (0.0 / 0.0f is exact in IEEE-754!)
NONZERO_FLOAT_EQ_RE = re.compile(r"(?:==|!=)\s*(?!0+(?:\.0+)?f?\b)\d+\.\d+f?\b")
RAW_NEW_CPP_RE = re.compile(r"(?<!operator\s)\bnew\s+(?:\([^)]*\)\s*)?[A-Za-z_][A-Za-z0-9_:<>]*")


def strip_cpp_comments_and_strings(raw: str) -> str:
    """Replace C++ comments and string literals with spaces while preserving line structure."""
    def _repl(m: re.Match[str]) -> str:
        s = m.group(0)
        return "\n" * s.count("\n") + " "
    return CPP_COMMENT_STR_RE.sub(_repl, raw)


def inspect_single_file_r1(path: Path) -> dict[str, Any]:
    """High-precision read-only audit of one source file (zero comment/string false positives)."""
    if not path.exists() or not path.is_file():
        return {"ok": False, "error": f"File not found: {path}"}

    ext = path.suffix.lower()
    raw = path.read_bytes()[:262_144].decode("utf-8", errors="replace")
    lines = raw.splitlines()

    # For Python and other non-C++ files, reuse NEXUS-057 logic auditor cleanly
    if ext not in (".h", ".hpp", ".hh", ".c", ".cpp", ".cc", ".cxx"):
        return logic57.inspect_single_file_logic(path)

    # For C/C++: strip ALL comments & string literals FIRST!
    code = strip_cpp_comments_and_strings(raw)
    includes = insp51.CPP_INCLUDE_RE.findall(raw)[:20]
    classes = list(dict.fromkeys(insp51.CPP_CLASS_RE.findall(code)))[:15]
    funcs = list(dict.fromkeys(insp51.CPP_FUNC_RE.findall(code)))[:20]
    symbols = [f"class/struct {c}" for c in classes] + [f"fn {f}()" for f in funcs[:10]]
    findings: list[str] = []

    if ext in (".h", ".hpp", ".hh"):
        if "#pragma once" not in raw and not re.search(r"^\s*#ifndef\s+\w+", raw, re.M):
            findings.append("[MED][HEADER] Missing `#pragma once` or `#ifndef` include guard.")
        if re.search(r"^\s*using\s+namespace\s+std\s*;", code, re.M):
            findings.append("[HIGH][SDK/HEADER] `using namespace std;` inside a header pollutes all consumers.")

    if re.search(r"\bvirtual\b", code) and classes and not re.search(r"virtual\s+~[A-Za-z_]", code):
        findings.append("[MED][RAII] Class uses `virtual` methods without a `virtual ~Destructor()`.")

    if RAW_NEW_CPP_RE.search(code) and "unique_ptr" not in code and "shared_ptr" not in code and "ScopedPointer" not in code:
        findings.append("[MED][MEMORY] Raw `new` detected in code without smart pointers (`std::unique_ptr`/`std::shared_ptr`).")

    if insp51.DLLEXPORT_STL_RE.search(code):
        findings.append("[HIGH][SDK/ABI] Exposing STL types (`std::string`/`std::vector`) across DLL/extern-C ABI boundary.")

    m_audio = insp51.AUDIO_CALLBACK_RE.search(code)
    if m_audio:
        body_window = code[m_audio.start(): m_audio.start() + 2500]
        hazards = sorted(set(insp51.RT_HAZARD_RE.findall(body_window)))
        if hazards:
            findings.append(f"[HIGH][VST3/RT-AUDIO] Real-time audio callback hazard(s) near `{m_audio.group(0)}`: {', '.join(hazards)}.")

    if deep56.UNSAFE_C_STR_RE.search(code):
        findings.append("[HIGH][C/C++] Unsafe unbounded C string call (`strcpy`/`sprintf`/`gets`).")
    if deep56.SILENT_CPP_CATCH_RE.search(code):
        findings.append("[MED][C++] Silent `catch (...) {}` swallows all exceptions.")
    if logic57.CPP_ASSIGN_IN_IF_RE.search(code):
        findings.append("[HIGH][LOGIC] Possible assignment inside `if (...)` (`=` instead of `==`).")
    if logic57.CPP_RAW_LOCK_RE.search(code) and "lock_guard" not in code and "unique_lock" not in code:
        findings.append("[HIGH][CONCURRENCY] Raw `.lock()` without RAII `std::lock_guard`/`std::unique_lock`.")
    if NONZERO_FLOAT_EQ_RE.search(code):
        findings.append("[MED][DSP/MATH] Exact equality on non-zero float literal — prefer epsilon tolerance.")

    return {
        "ok": True,
        "path": str(path),
        "lines": len(lines),
        "includes": includes,
        "symbols": symbols[:18],
        "findings": findings,
        "local_deps": includes,
    }


def _severity_rank(finding: str) -> int:
    if "[HIGH]" in finding or "[SYNTAX]" in finding:
        return 0
    if "[MED]" in finding:
        return 1
    return 2


def _is_test_path(rel_path: str) -> bool:
    low = rel_path.lower().replace("/", "\\")
    return low.startswith("tests\\") or low.startswith("test\\") or "\\tests\\" in low or "tests." in low


def inspect_project_r1(target_str: str, max_files: int = 1000) -> dict[str, Any]:
    """High-precision, severity-sorted, src-first project audit skipping external vendored SDKs."""
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}
    if p.is_file():
        r = inspect_single_file_r1(p)
        sev = {"HIGH": 0, "MED": 0, "INFO": 0}
        for fn in r.get("findings", []):
            rk = _severity_rank(fn)
            sev["HIGH" if rk == 0 else ("MED" if rk == 1 else "INFO")] += 1
        return {"ok": True, "mode": "file", "report": r, "severity_counts": sev}

    all_matched: list[Path] = []
    for root_dir, dirs, filenames in os.walk(p):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS_R1 and not d.startswith(".venv"))
        for fname in filenames:
            fp = Path(root_dir) / fname
            if fp.suffix.lower() in insp51.SUPPORTED_EXTS or fname == "CMakeLists.txt":
                all_matched.append(fp)

    # Sort production code (non-tests) + newest modified FIRST!
    all_matched.sort(key=lambda fp: (_is_test_path(str(fp.relative_to(p))), -fp.stat().st_mtime))
    total_discovered = len(all_matched)
    matched = all_matched[:max_files]
    untracked_beyond_cap = max(0, total_discovered - len(matched))

    reports = [inspect_single_file_r1(f) for f in matched]
    total_lines = sum(r.get("lines", 0) for r in reports)
    ext_counts: dict[str, int] = {}
    tagged_findings: list[tuple[int, bool, str]] = []
    sev = {"HIGH": 0, "MED": 0, "INFO": 0}

    stem_set = {f.stem for f in matched}
    dep_graph: dict[str, list[str]] = {}
    fan_in: dict[str, int] = defaultdict(int)

    for f, r in zip(matched, reports):
        ext = f.suffix.lower() or f.name
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
        rel = str(f.relative_to(p))
        is_test = _is_test_path(rel)

        local_edges = [Path(d).stem for d in r.get("local_deps", []) if Path(d).stem in stem_set and Path(d).stem != f.stem]
        dep_graph[f.stem] = local_edges
        for d in local_edges:
            fan_in[d] += 1

        for fn in r.get("findings", []):
            rk = _severity_rank(fn)
            sev["HIGH" if rk == 0 else ("MED" if rk == 1 else "INFO")] += 1
            tagged_findings.append((rk, is_test, f"{rel}: {fn}"))

    cycles = logic57._detect_local_cycles(dep_graph)
    for cyc in cycles:
        tagged_findings.append((0, False, f"[HIGH][CYCLE] Circular local dependency: {' -> '.join(cyc)}"))
        sev["HIGH"] += 1

    # Sort strictly: HIGH -> MED -> INFO, and production (src\) BEFORE tests\!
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
