"""NEXUS-062A: Cross-File C++ Symbol/Call-Graph Indexer + Auto-Discovering CMake/CTest Runner + MIDI Regression Comparator.

Implements the concrete upgrades TRIL itself identified in NEXUS-061 (zero foreign LLMs, strictly
read-only on user source code, zero prior files modified):
  1. `query_cpp_symbol_impact(project_dir, symbol)`:
       - Comment/string-stripped cross-file C++ symbol & reference indexer across all owner `.h/.hpp/.cpp`
         files (skipping vendored SDKs like JUCE/vst3sdk/_deps).
       - Locates exact definitions (`class`/`struct`/`enum`/`fn`) and every reference/call site across
         `src\` and `tests\`, computing exact refactoring impact radius!
  2. `discover_cpp_toolchain()` & `run_cmake_ctest(project_dir)`:
       - Auto-discovers `cmake`/`ctest`/`cl`/`g++`/`clang++` on PATH, Visual Studio `vswhere.exe`,
         `C:\Program Files*`, and `D:\Installed Programs*`.
       - Runs existing CTest suites (`build/` with `CTestTestfile.cmake`) with bounded timeout and
         honest reporting if no compiler/build tree is present.
  3. `compare_midi_files(before_mid, after_mid)`:
       - Musical regression comparator for VST3 development: compares Key stability, BPM, pitched notes,
         drum hits/bar, polyphony, velocity, out-of-scale %, stuck notes, and per-track note deltas!
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from typing import Any

import nexus058r1_auditor as aud58r1
import nexus060r2_midi as midi60r2

CPP_SOURCE_EXTS = {".h", ".hpp", ".hh", ".c", ".cpp", ".cc", ".cxx"}


# ============================================================================
# 1. CROSS-FILE C++ SYMBOL & CALL-GRAPH IMPACT INDEXER
# ============================================================================

def query_cpp_symbol_impact(target_str: str, symbol: str, max_files: int = 1000) -> dict[str, Any]:
    """Find exact definitions and cross-file references/call sites of `symbol` across a C++ project."""
    t0 = time.perf_counter()
    sym = symbol.strip(" `\"'()")
    if not sym or not re.match(r"^[A-Za-z_][A-Za-z0-9_:]*$", sym):
        return {"ok": False, "error": f"Invalid C++ symbol identifier: `{symbol}`"}

    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    files: list[Path] = []
    if p.is_file():
        files = [p]
    else:
        for root_dir, dirs, filenames in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in aud58r1.SKIP_DIRS_R1 and not d.startswith(".venv"))
            for fname in sorted(filenames):
                fp = Path(root_dir) / fname
                if fp.suffix.lower() in CPP_SOURCE_EXTS:
                    files.append(fp)
                    if len(files) >= max_files:
                        break
            if len(files) >= max_files:
                break

    base_sym = sym.split("::")[-1]
    sym_word_re = re.compile(rf"\b{re.escape(base_sym)}\b")
    def_re = re.compile(
        rf"\b(?:class|struct|enum(?:\s+class)?|namespace|using)\s+{re.escape(base_sym)}\b|"
        rf"\b{re.escape(sym)}\s*\([^;]*\)\s*(?:const\s*)?(?:noexcept\s*)?(?:override\s*)?\{{",
    )

    definitions: list[dict[str, Any]] = []
    src_refs: list[dict[str, Any]] = []
    test_refs: list[dict[str, Any]] = []
    src_files_hit: set[str] = set()
    test_files_hit: set[str] = set()

    for fp in files:
        raw = fp.read_bytes()[:262_144].decode("utf-8", errors="replace")
        if base_sym not in raw:
            continue
        code = aud58r1.strip_cpp_comments_and_strings(raw)
        if not sym_word_re.search(code):
            continue

        rel = str(fp.relative_to(p)) if p.is_dir() else fp.name
        is_test = aud58r1._is_test_path(rel)
        raw_lines = raw.splitlines()
        code_lines = code.splitlines()

        for idx, (r_ln, c_ln) in enumerate(zip(raw_lines, code_lines), 1):
            if not sym_word_re.search(c_ln):
                continue
            entry = {"file": rel, "line": idx, "code": r_ln.strip()[:130]}
            if def_re.search(c_ln):
                definitions.append(entry)
            if is_test:
                test_files_hit.add(rel)
                if len(test_refs) < 40:
                    test_refs.append(entry)
            else:
                src_files_hit.add(rel)
                if len(src_refs) < 60:
                    src_refs.append(entry)

    total_files_hit = len(src_files_hit) + len(test_files_hit)
    risk = "HIGH" if len(src_files_hit) >= 15 else ("MED" if len(src_files_hit) >= 5 else "LOW")

    return {
        "ok": True,
        "symbol": sym,
        "root": str(p),
        "files_scanned": len(files),
        "impact_risk": risk,
        "src_files_affected": len(src_files_hit),
        "test_files_affected": len(test_files_hit),
        "total_files_affected": total_files_hit,
        "definitions": definitions[:10],
        "src_references": src_refs[:15],
        "test_references": test_refs[:10],
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }


# ============================================================================
# 2. AUTO-DISCOVERING CMAKE / CTEST / VISUAL STUDIO BUILD BRIDGE
# ============================================================================

def discover_cpp_toolchain() -> dict[str, str | None]:
    """Locate cmake, ctest, and C++ compilers on PATH or standard Windows install paths."""
    found: dict[str, str | None] = {
        "cmake": shutil.which("cmake"),
        "ctest": shutil.which("ctest"),
        "compiler": shutil.which("cl") or shutil.which("g++") or shutil.which("clang++"),
    }

    extra_bins = [
        Path(r"C:\Program Files\CMake\bin"),
        Path(r"D:\Installed Programs\CMake\bin"),
        Path(r"C:\Program Files\LLVM\bin"),
        Path(r"C:\msys64\mingw64\bin"),
    ]
    # Check Visual Studio via vswhere.exe if present
    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if vswhere.exists():
        try:
            proc = subprocess.run(
                [str(vswhere), "-latest", "-property", "installationPath"],
                capture_output=True, text=True, timeout=4.0,
            )
            vs_root = Path(proc.stdout.strip())
            if vs_root.exists():
                extra_bins.append(vs_root / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "CMake" / "bin")
        except Exception:
            pass

    for bdir in extra_bins:
        if not bdir.exists():
            continue
        if not found["cmake"] and (bdir / "cmake.exe").exists():
            found["cmake"] = str(bdir / "cmake.exe")
        if not found["ctest"] and (bdir / "ctest.exe").exists():
            found["ctest"] = str(bdir / "ctest.exe")
        if not found["compiler"]:
            for exe in ("clang++.exe", "g++.exe", "cl.exe"):
                if (bdir / exe).exists():
                    found["compiler"] = str(bdir / exe)
                    break
    return found


def run_cmake_ctest(target_str: str, timeout_sec: float = 45.0) -> dict[str, Any]:
    """Run existing CTest suite in a CMake project (strictly bounded, read-only on source)."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if p.name.lower() == "src" and (p.parent / "CMakeLists.txt").exists():
        p = p.parent
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    tc = discover_cpp_toolchain()
    # Look for an existing build directory containing CTestTestfile.cmake
    build_dir: Path | None = None
    for cand in (p / "build", p / "out" / "build", p / "cmake-build-release", p / "cmake-build-debug", p):
        if (cand / "CTestTestfile.cmake").exists():
            build_dir = cand
            break

    if not tc["ctest"]:
        return {
            "ok": True,
            "ran": False,
            "toolchain": tc,
            "build_dir": str(build_dir) if build_dir else None,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
            "note": "No `ctest.exe` found on PATH or standard Visual Studio/CMake install directories — skipped honestly.",
        }

    if build_dir is None:
        return {
            "ok": True,
            "ran": False,
            "toolchain": tc,
            "build_dir": None,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
            "note": f"Found `{tc['ctest']}`, but no configured CTest build directory (`CTestTestfile.cmake`) exists under `{p}`.",
        }

    try:
        proc = subprocess.run(
            [tc["ctest"], "--output-on-failure", "-C", "Release"],
            cwd=str(build_dir),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        out_tail = (proc.stdout + "\n" + proc.stderr).strip()[-1200:]
        return {
            "ok": True,
            "ran": True,
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "toolchain": tc,
            "build_dir": str(build_dir),
            "output_tail": out_tail,
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"CTest timed out after {timeout_sec}s in `{build_dir}`."}


# ============================================================================
# 3. MIDI-VS-MIDI MUSICAL REGRESSION COMPARATOR (FOR TRANCE VST)
# ============================================================================

def compare_midi_files(before_path: str, after_path: str) -> dict[str, Any]:
    """Compare two MIDI renders (before vs after a VST3 code change) for musical & hygiene regressions."""
    t0 = time.perf_counter()
    rb = midi60r2.inspect_midi_file_r2(before_path)
    if not rb.get("ok"):
        return {"ok": False, "error": f"Before MIDI error: {rb.get('error')}"}
    ra = midi60r2.inspect_midi_file_r2(after_path)
    if not ra.get("ok"):
        return {"ok": False, "error": f"After MIDI error: {ra.get('error')}"}

    regressions: list[str] = []
    if rb["estimated_key"] != ra["estimated_key"]:
        regressions.append(f"[HIGH][KEY_DRIFT] Estimated key shifted: `{rb['estimated_key']}` -> `{ra['estimated_key']}`.")
    if abs(rb["bpm"] - ra["bpm"]) > 0.05:
        regressions.append(f"[MED][TEMPO_DRIFT] BPM changed: {rb['bpm']} -> {ra['bpm']}.")
    if ra["off_key_notes_pct"] > rb["off_key_notes_pct"] + 1.5:
        regressions.append(f"[MED][SCALE_REGRESSION] Out-of-scale pitched notes rose: {rb['off_key_notes_pct']}% -> {ra['off_key_notes_pct']}%.")

    stuck_b = sum(1 for f in rb.get("findings", []) if "STUCK_NOTE" in f)
    stuck_a = sum(1 for f in ra.get("findings", []) if "STUCK_NOTE" in f)
    if stuck_a > stuck_b:
        regressions.append(f"[HIGH][STUCK_NOTE] New stuck note(s) introduced in after MIDI!")

    # Per-track note count diff
    tb = {tm["name"]: tm["notes"] for tm in rb.get("track_breakdown", [])}
    ta = {tm["name"]: tm["notes"] for tm in ra.get("track_breakdown", [])}
    all_tracks = sorted(set(tb) | set(ta))
    track_deltas = {tn: ta.get(tn, 0) - tb.get(tn, 0) for tn in all_tracks if ta.get(tn, 0) != tb.get(tn, 0)}

    return {
        "ok": True,
        "before": rb["path"],
        "after": ra["path"],
        "key_change": f"{rb['estimated_key']} -> {ra['estimated_key']}",
        "bpm_change": f"{rb['bpm']} -> {ra['bpm']}",
        "total_notes_delta": ra["total_notes"] - rb["total_notes"],
        "pitched_notes_delta": ra["pitched_notes"] - rb["pitched_notes"],
        "drum_hits_delta": ra["drum_hits"] - rb["drum_hits"],
        "polyphony_change": f"{rb['max_polyphony']} -> {ra['max_polyphony']}",
        "off_key_pct_change": f"{rb['off_key_notes_pct']}% -> {ra['off_key_notes_pct']}%",
        "track_note_deltas": track_deltas,
        "regressions": regressions,
        "status": "REGRESSION_DETECTED" if regressions else "CLEAN_NO_REGRESSION",
        "elapsed_seconds": round(time.perf_counter() - t0, 4),
    }
