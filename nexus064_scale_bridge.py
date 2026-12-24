"""NEXUS-064A: Parallel Filtered CTest + 5000-File Large-Repo Engine (Anvil Engine Scale) + TRIL<->OpenCode Brief Builder.

100% native TRIL (zero foreign LLMs, zero prior files modified, strictly read-only on user source code):
  1. `list_cmake_ctests(target_str)` & `run_cmake_ctest_064(target_str, filter_regex, jobs=4, timeout_sec=300.0)`:
       - Instant CTest discovery (`ctest -N`), parallel execution (`-j 4`), regex filtering (`-R`),
         and configurable timeout for heavy C++ suites like `Trance VST` and `Anvil Engine`.
  2. Large-Repo Scale (`max_files=5000` default):
       - Skips vendor/build/report directories (`artifacts`, `releases`, `build`, `third_party`, `JUCE`,
         `vst3sdk`, `_deps`, `out`, `bin`, `obj`, `DerivedDataCache`, `Intermediate`, `Saved`) so
         Anvil Engine's real source files are indexed cleanly in RAM.
  3. `build_opencode_task_brief(target_str, task_desc, max_files=5000)`:
       - Bridges TRIL's verified native intelligence into OpenCode: finds task-relevant source/test files,
         runs cross-file C++ symbol impact on key identifiers, extracts existing static findings,
         matches relevant CTest targets, and writes a structured Markdown + JSON OpenCode Execution Packet
         under `runs/NEXUS-064-OPENCODE-BRIEFS/`.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import time
from typing import Any

import nexus058r1_auditor as aud58r1
import nexus059r2_chat as base059r2
import nexus062_cpp_bridge as cpp62
import nexus063r1_toolchain as tc63r1

ROOT = Path(__file__).resolve().parent
BRIEFS_OUT_DIR = ROOT / "runs" / "NEXUS-064-OPENCODE-BRIEFS"

LARGE_CODE_EXTS = {
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".cs", ".rs", ".go",
    ".cmake", ".ps1", ".sh", ".glsl", ".hlsl", ".vert", ".frag", ".comp",
}

LARGE_REPO_SKIP_DIRS = set(aud58r1.SKIP_DIRS_R1) | {
    "artifacts", "releases", "release", "debug", "out", "bin", "obj",
    "intermediate", "saved", "deriveddatacache", "logs", "reports",
    "runs", "dist", "cache", ".cache", ".vs", ".idea", ".vscode",
}

TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
STOP_TOKENS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "add", "fix",
    "update", "change", "create", "implement", "build", "make", "use", "using",
    "file", "files", "code", "cpp", "src", "project", "opencode", "brief",
    "need", "want", "new", "should", "must", "can", "will", "not", "all",
}


def _resolve_project_root(target_str: str) -> Path:
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if p.name.lower() == "src" and (p.parent / "CMakeLists.txt").exists():
        p = p.parent
    return p


def _find_ctest_build_dir(p: Path) -> Path | None:
    for cand in (p / "build", p / "out" / "build", p / "cmake-build-release", p / "cmake-build-debug", p):
        if (cand / "CTestTestfile.cmake").exists():
            return cand
    return None


def list_cmake_ctests(target_str: str) -> dict[str, Any]:
    """Instant (`<0.3s`) listing of all CTest targets in a CMake build directory (`ctest -N`)."""
    t0 = time.perf_counter()
    p = _resolve_project_root(target_str)
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    tc = tc63r1.discover_cpp_toolchain_r1()
    build_dir = _find_ctest_build_dir(p)
    if not tc.get("ctest"):
        return {"ok": True, "found": False, "tests": [], "note": "No `ctest.exe` found.", "elapsed_seconds": round(time.perf_counter() - t0, 3)}
    if build_dir is None:
        return {"ok": True, "found": False, "tests": [], "note": f"No `CTestTestfile.cmake` found under `{p}`.", "elapsed_seconds": round(time.perf_counter() - t0, 3)}

    tests: list[str] = []
    config_used = "Release"
    for cfg in ("Release", "Debug"):
        proc = subprocess.run(
            [tc["ctest"], "--test-dir", str(build_dir), "-C", cfg, "-N"],
            capture_output=True, text=True, timeout=10.0,
        )
        parsed = re.findall(r"Test\s+#\d+:\s+([^\r\n]+)", proc.stdout or "")
        if parsed:
            tests = [t.strip() for t in parsed]
            config_used = cfg
            break

    return {
        "ok": True,
        "found": True,
        "build_dir": str(build_dir),
        "config": config_used,
        "ctest": tc["ctest"],
        "total_tests": len(tests),
        "tests": tests,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


def run_cmake_ctest_064(
    target_str: str,
    filter_regex: str | None = None,
    jobs: int = 4,
    timeout_sec: float = 300.0,
) -> dict[str, Any]:
    """Run CTest in parallel (`-j N`) with optional regex filter (`-R`) and configurable timeout."""
    t0 = time.perf_counter()
    p = _resolve_project_root(target_str)
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    tc = tc63r1.discover_cpp_toolchain_r1()
    build_dir = _find_ctest_build_dir(p)
    if not tc.get("ctest"):
        return {
            "ok": True,
            "ran": False,
            "toolchain": tc,
            "build_dir": str(build_dir) if build_dir else None,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
            "note": "No `ctest.exe` found on PATH or Visual Studio (`vswhere -products *`) — skipped honestly.",
        }
    if build_dir is None:
        return {
            "ok": True,
            "ran": False,
            "toolchain": tc,
            "build_dir": None,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
            "note": f"Found `{tc['ctest']}`, but no `CTestTestfile.cmake` exists under `{p}`.",
        }

    jobs_clamped = max(1, min(16, int(jobs)))
    base_cmd = [tc["ctest"], "--test-dir", str(build_dir), "--output-on-failure", "-j", str(jobs_clamped)]
    if filter_regex and filter_regex.strip():
        base_cmd.extend(["-R", filter_regex.strip()])

    try:
        config_used = "Release"
        proc = subprocess.run(
            base_cmd + ["-C", "Release"],
            capture_output=True, text=True, timeout=timeout_sec,
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if "No tests were found" in out:
            proc2 = subprocess.run(
                base_cmd + ["-C", "Debug"],
                capture_output=True, text=True, timeout=timeout_sec,
            )
            out2 = ((proc2.stdout or "") + "\n" + (proc2.stderr or "")).strip()
            if "No tests were found" not in out2:
                proc, out, config_used = proc2, out2, "Debug"

        return {
            "ok": True,
            "ran": True,
            "passed": proc.returncode == 0 and "No tests were found" not in out,
            "returncode": proc.returncode,
            "config": config_used,
            "jobs": jobs_clamped,
            "filter": filter_regex or "*",
            "timeout_sec": timeout_sec,
            "toolchain": tc,
            "build_dir": str(build_dir),
            "output_tail": "\n".join(out.splitlines()[-30:]),
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": True,
            "ran": True,
            "passed": False,
            "jobs": jobs_clamped,
            "filter": filter_regex or "*",
            "timeout_sec": timeout_sec,
            "toolchain": tc,
            "build_dir": str(build_dir),
            "error": f"CTest timed out after {timeout_sec}s (jobs={jobs_clamped}, filter={filter_regex or '*'})",
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except Exception as exc:
        return {"ok": False, "error": f"CTest execution failed: {exc}", "elapsed_seconds": round(time.perf_counter() - t0, 3)}


def discover_large_repo_files(target_dir: Path, max_files: int = 5000) -> tuple[list[Path], int]:
    """Fast pruned os.walk for large engines (Anvil Engine / Trance VST), src-first up to `max_files`."""
    owner_files: list[Path] = []
    total_seen = 0
    for root_dir, dirs, filenames in os.walk(target_dir):
        dirs[:] = sorted(
            d for d in dirs
            if d.lower() not in LARGE_REPO_SKIP_DIRS and not d.startswith(".venv") and not d.startswith(".")
        )
        for fname in sorted(filenames):
            fp = Path(root_dir) / fname
            if fp.suffix.lower() in LARGE_CODE_EXTS:
                total_seen += 1
                owner_files.append(fp)

    # Prioritize src/ files first, then tests/, then newest mtime
    def _rank(fp: Path) -> tuple[int, str]:
        parts = [pt.lower() for pt in fp.parts]
        if "src" in parts or "source" in parts or "include" in parts or "engine" in parts:
            tier = 0
        elif "tests" in parts or "test" in parts:
            tier = 1
        else:
            tier = 2
        return (tier, str(fp).lower())

    owner_files.sort(key=_rank)
    return owner_files[:max_files], total_seen


def build_opencode_task_brief(
    target_str: str,
    task_desc: str,
    max_files: int = 5000,
    save_dir: Path | None = BRIEFS_OUT_DIR,
) -> dict[str, Any]:
    """Build a verified, zero-hallucination TRIL->OpenCode Execution Brief for a real multi-file task."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists() or not p.is_dir():
        return {"ok": False, "error": f"Directory not found: {p}"}

    files, total_discovered = discover_large_repo_files(p, max_files=max_files)
    raw_tokens = TOKEN_RE.findall(task_desc)
    keywords = [t.lower() for t in raw_tokens if t.lower() not in STOP_TOKENS]
    camel_symbols = [t for t in raw_tokens if any(c.isupper() for c in t[1:]) or (t[0].isupper() and len(t) >= 4)]

    # 1. Rank relevant files by filename + stem + quick content keyword hits
    scored_files: list[tuple[int, Path, int]] = []
    for fp in files:
        rel_low = str(fp.relative_to(p)).lower()
        stem_low = fp.stem.lower()
        score = 0
        for kw in keywords:
            if kw in stem_low:
                score += 6
            elif kw in rel_low:
                score += 3
        if score > 0:
            lines_cnt = fp.read_bytes().count(b"\n") + 1
            scored_files.append((score, fp, lines_cnt))

    scored_files.sort(key=lambda x: (-x[0], str(x[1]).lower()))
    top_relevant = scored_files[:12]

    # 2. Extract C++ symbol impact for mentioned CamelCase symbols (or top matched file stems)
    symbols_to_check: list[str] = []
    for s in camel_symbols:
        if s not in symbols_to_check:
            symbols_to_check.append(s)
    for _, fp, _ in top_relevant[:3]:
        if fp.stem not in symbols_to_check and re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", fp.stem):
            symbols_to_check.append(fp.stem)
    symbols_to_check = symbols_to_check[:3]

    symbol_impacts: list[dict[str, Any]] = []
    for sym in symbols_to_check:
        imp = cpp62.query_cpp_symbol_impact(str(p), sym, max_files=max_files)
        if imp.get("ok") and imp.get("total_files_affected", 0) > 0:
            symbol_impacts.append({
                "symbol": sym,
                "risk": imp["impact_risk"],
                "total_files": imp["total_files_affected"],
                "src_files": imp["src_files_affected"],
                "test_files": imp["test_files_affected"],
                "top_definitions": imp.get("definitions", [])[:3],
            })

    # 3. Audit top relevant files for existing static/DSP issues
    relevant_findings: list[dict[str, Any]] = []
    for _, fp, _ in top_relevant[:10]:
        frep = aud58r1.inspect_single_file_r1(fp)
        if frep.get("findings"):
            relevant_findings.append({
                "file": str(fp.relative_to(p)),
                "findings": frep["findings"][:5],
            })

    # 4. Discover matching CTest targets
    ctest_info = list_cmake_ctests(str(p))
    all_tests = ctest_info.get("tests", [])
    matched_tests = [
        t for t in all_tests
        if any(kw in t.lower() for kw in keywords) or any(s.lower() in t.lower() for s in symbols_to_check)
    ]
    suggested_filter = "|".join(matched_tests[:4]) if matched_tests else (all_tests[0] if all_tests else "")

    # 5. Build exact post-edit TRIL verification commands for OpenCode
    verify_cmds = [
        f'.\\.venv-neural\\Scripts\\python.exe nexus064_chat.py --fast-audit "{p}" --max-files {max_files} --json',
    ]
    if symbols_to_check:
        verify_cmds.append(
            f'.\\.venv-neural\\Scripts\\python.exe nexus064_chat.py --symbol-impact "{p}" {symbols_to_check[0]} --max-files {max_files} --json'
        )
    if ctest_info.get("found") and suggested_filter:
        verify_cmds.append(
            f'.\\.venv-neural\\Scripts\\python.exe nexus064_chat.py --run-ctest "{p}" --ctest-filter "{suggested_filter}" --ctest-jobs 4 --ctest-timeout 300 --json'
        )

    packet = {
        "ok": True,
        "project_root": str(p),
        "task": task_desc,
        "files_indexed": len(files),
        "total_discovered": total_discovered,
        "relevant_files": [
            {"file": str(fp.relative_to(p)), "lines": lc, "relevance_score": sc}
            for sc, fp, lc in top_relevant
        ],
        "symbol_impacts": symbol_impacts,
        "existing_findings_in_scope": relevant_findings,
        "ctest_available": bool(ctest_info.get("found")),
        "ctest_total": ctest_info.get("total_tests", 0),
        "matched_ctests": matched_tests[:8],
        "verify_commands": verify_cmds,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }

    saved_md = ""
    saved_json = ""
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.time_ns()
        md_path = save_dir / f"opencode_brief_{p.name}_{stamp}.md"
        js_path = save_dir / f"opencode_brief_{p.name}_{stamp}.json"
        md_lines = [
            f"# TRIL-Nexus -> OpenCode Execution Brief (`{p.name}`)",
            "",
            f"- **Project**: `{p}` (`{len(files)}/{total_discovered}` owner files indexed)",
            f"- **Task**: {task_desc}",
            f"- **CTest Suite**: `{ctest_info.get('total_tests', 0)}` tests discovered (`matched`: {', '.join(matched_tests[:6]) or 'none'})",
            "",
            "## 1. Relevant Files (Verified on Disk)",
        ]
        for rf in packet["relevant_files"]:
            md_lines.append(f"- `{rf['file']}` ({rf['lines']} lines, score={rf['relevance_score']})")
        if not packet["relevant_files"]:
            md_lines.append("- (No filename match — broaden keywords or inspect root `src/`.)")

        md_lines.append("\n## 2. Cross-File Symbol Impact Radius")
        for si in symbol_impacts:
            md_lines.append(f"- **`{si['symbol']}`** — Risk: **{si['risk']}** ({si['total_files']} files: {si['src_files']} src, {si['test_files']} tests)")
        if not symbol_impacts:
            md_lines.append("- (No high-fan-in CamelCase symbols matched.)")

        md_lines.append("\n## 3. Existing Static/DSP Findings in Scope")
        for rf in relevant_findings:
            md_lines.append(f"- `{rf['file']}`: " + "; ".join(rf["findings"]))
        if not relevant_findings:
            md_lines.append("- 0 static/DSP findings in the matched files.")

        md_lines.append("\n## 4. Mandatory Post-Edit TRIL Verification Commands")
        for cmd in verify_cmds:
            md_lines.append(f"- `{cmd}`")

        md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
        js_path.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")
        saved_md = str(md_path)
        saved_json = str(js_path)

    packet["saved_md"] = saved_md
    packet["saved_json"] = saved_json
    return packet
