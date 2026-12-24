"""NEXUS-063R1: Visual Studio Build Tools (`-products *`) Auto-Discovery + Live CTest + Self-Aware Gap Analyzer.

Fixes the `vswhere.exe` discovery gap in NEXUS-062 (which omitted `-products *` and therefore missed
Visual Studio Build Tools 2022 installed on non-C drives like `D:\\Installed Programs\\VisualStudioBuildTools`).
100% native TRIL, zero prior files modified, strictly read-only on user source code.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

import nexus061_gap_analyzer as gap61
import nexus062_cpp_bridge as cpp62

ROOT = Path(__file__).resolve().parent


def discover_cpp_toolchain_r1() -> dict[str, str | None]:
    """Locate cmake, ctest, ninja, and MSVC/Clang/GCC including Visual Studio Build Tools (`-products *`)."""
    found: dict[str, str | None] = {
        "cmake": shutil.which("cmake"),
        "ctest": shutil.which("ctest"),
        "ninja": shutil.which("ninja"),
        "compiler": shutil.which("cl") or shutil.which("g++") or shutil.which("clang++"),
        "vs_install": None,
    }

    extra_bins: list[Path] = [
        Path(r"C:\Program Files\CMake\bin"),
        Path(r"D:\Installed Programs\CMake\bin"),
        Path(r"C:\Program Files\LLVM\bin"),
        Path(r"C:\msys64\mingw64\bin"),
    ]

    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if vswhere.exists():
        try:
            proc = subprocess.run(
                [str(vswhere), "-all", "-products", "*", "-latest", "-property", "installationPath"],
                capture_output=True, text=True, timeout=4.0,
            )
            vs_lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            for vs_str in vs_lines:
                vs_root = Path(vs_str)
                if not vs_root.exists():
                    continue
                if not found["vs_install"]:
                    found["vs_install"] = str(vs_root)
                extra_bins.append(vs_root / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "CMake" / "bin")
                extra_bins.append(vs_root / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja")
                # Locate newest MSVC cl.exe (Hostx64\x64)
                msvc_root = vs_root / "VC" / "Tools" / "MSVC"
                if msvc_root.exists():
                    vers = sorted([d for d in msvc_root.iterdir() if d.is_dir()], reverse=True)
                    for v in vers:
                        for sub in (v / "bin" / "Hostx64" / "x64", v / "bin" / "Hostx86" / "x64"):
                            if (sub / "cl.exe").exists():
                                extra_bins.append(sub)
                                break
        except Exception:
            pass

    for bdir in extra_bins:
        if not bdir.exists():
            continue
        if not found["cmake"] and (bdir / "cmake.exe").exists():
            found["cmake"] = str(bdir / "cmake.exe")
        if not found["ctest"] and (bdir / "ctest.exe").exists():
            found["ctest"] = str(bdir / "ctest.exe")
        if not found["ninja"] and (bdir / "ninja.exe").exists():
            found["ninja"] = str(bdir / "ninja.exe")
        if not found["compiler"]:
            for exe in ("cl.exe", "clang++.exe", "g++.exe"):
                if (bdir / exe).exists():
                    found["compiler"] = str(bdir / exe)
                    break
    return found


def run_cmake_ctest_r1(target_str: str, timeout_sec: float = 60.0) -> dict[str, Any]:
    """Run existing CTest suite in a CMake project using `discover_cpp_toolchain_r1()` (read-only on source)."""
    t0 = time.perf_counter()
    p = Path(target_str.strip()).expanduser()
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if p.name.lower() == "src" and (p.parent / "CMakeLists.txt").exists():
        p = p.parent
    if not p.exists():
        return {"ok": False, "error": f"Path not found: {p}"}

    tc = discover_cpp_toolchain_r1()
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
            "note": "No `ctest.exe` found on PATH or Visual Studio (`vswhere -products *`) — skipped honestly.",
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
        # Try Release first (standard MSVC multi-config); if no tests found in Release, fallback to Debug
        proc = subprocess.run(
            [tc["ctest"], "--output-on-failure", "-C", "Release"],
            cwd=str(build_dir),
            capture_output=True, text=True, timeout=timeout_sec,
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        config_used = "Release"
        if "No tests were found" in out:
            proc2 = subprocess.run(
                [tc["ctest"], "--output-on-failure", "-C", "Debug"],
                cwd=str(build_dir),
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
            "toolchain": tc,
            "build_dir": str(build_dir),
            "output_tail": "\n".join(out.splitlines()[-25:]),
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": True,
            "ran": True,
            "passed": False,
            "toolchain": tc,
            "build_dir": str(build_dir),
            "error": f"CTest timed out after {timeout_sec}s",
            "elapsed_seconds": round(time.perf_counter() - t0, 3),
        }
    except Exception as exc:
        return {"ok": False, "error": f"CTest execution failed: {exc}", "elapsed_seconds": round(time.perf_counter() - t0, 3)}


def analyze_capability_gap_063r1(target_path: Path, tril_path: Path | None = None) -> dict[str, Any]:
    """Self-aware capability-gap analyzer using Visual Studio Build Tools (`-products *`) discovery!"""
    t0 = time.perf_counter()
    proj = gap61.profile_target_project(target_path)
    if not proj.get("ok"):
        return {"ok": False, "error": proj.get("error")}

    tril_entry = tril_path if (tril_path and tril_path.exists()) else (ROOT / "nexus063r1_chat.py")
    tril_text = tril_entry.read_text(encoding="utf-8", errors="replace") if tril_entry.is_file() else ""
    tril_prof = gap61.profile_tril_architecture(tril_entry)

    has_symbol_idx = ("--symbol-impact" in tril_text) or ("nexus062" in tril_text)
    has_ctest_bridge = ("--run-ctest" in tril_text) or ("run_cmake_ctest" in tril_text)
    has_midi_diff = ("--compare-midi" in tril_text) or ("compare_midi" in tril_text)
    has_sandbox_patch = ("--sandbox-patch" in tril_text) or ("propose_and_verify_cpp_patch" in tril_text)

    tc = discover_cpp_toolchain_r1()
    has_live_cpp_compiler = bool(tc.get("cmake") and tc.get("ctest"))

    already_covered: list[str] = []
    missing: list[dict[str, str]] = []
    doms = set(proj["domains"])

    if "C++17/20 Systems Engineering" in doms:
        already_covered.append("Read-only C++ static/logic auditing, header-only cycle detection, and TRIL-LAM OpenCode Fix-Plan generation.")
        if has_symbol_idx:
            already_covered.append("Cross-File C++ Symbol & Call-Graph Impact Indexer (`--symbol-impact` / `where is <Sym> used in <path>`).")
        else:
            missing.append({
                "area": "Cross-File C++ Symbol & Call-Graph Indexer",
                "why": f"Target has {proj['files_scanned']} C++ files with high-fan-in hotspots.",
                "architecture_upgrade": "Upgrade to NEXUS-062+ (`--symbol-impact`).",
            })

        if has_sandbox_patch:
            already_covered.append("Sandboxed Copy-on-Write C++ Patch Prover & Unified-Diff Generator (`--sandbox-patch` / `propose patch <file>`).")
        else:
            missing.append({
                "area": "Sandboxed Patch Proposal & Verification Loop",
                "why": "TRIL currently generates read-only Fix Plans without verifying candidate diffs in an isolated copy.",
                "architecture_upgrade": "Upgrade to NEXUS-063 (`--sandbox-patch`).",
            })

        if has_ctest_bridge and has_live_cpp_compiler:
            comp_str = f" + `{Path(tc['compiler']).name}`" if tc.get("compiler") else ""
            already_covered.append(
                f"Live CMake/CTest + Visual Studio Build Tools Bridge READY (`{tc['ctest']}`{comp_str})."
            )
        elif has_ctest_bridge:
            already_covered.append("CMake/CTest Runner Bridge is ALREADY built in TRIL (`--run-ctest`) — waiting only for local `cmake`/`ctest` on the machine.")
            missing.append({
                "area": "External Environment Prerequisite: Local C++ Compiler / CMake",
                "why": "No `cmake.exe`/`ctest.exe` was detected on PATH or Visual Studio (`vswhere -products *`).",
                "architecture_upgrade": "Install Visual Studio Build Tools (C++ Desktop workload) or CMake+LLVM.",
            })
        else:
            missing.append({
                "area": "C++ Build & Unit-Test Execution Bridge (CMake + CTest)",
                "why": "No CTest bridge found in the inspected TRIL entry point.",
                "architecture_upgrade": "Upgrade to NEXUS-062+ (`--run-ctest`).",
            })

    if "MIDI / Algorithmic Music Composition & Harmony" in doms or "Real-Time Audio / VST3 / JUCE DSP" in doms:
        already_covered.append("Per-track MIDI musical/key/drum analysis (`--fast-midi`) and WAV/MP3 DSP/FFT clipping/phase auditing (`--fast-audio`).")
        if has_midi_diff:
            already_covered.append("Automated MIDI-vs-MIDI Musical Regression Comparator (`--compare-midi` / `compare midi`).")
        else:
            missing.append({
                "area": "MIDI-vs-MIDI Musical Regression Comparator",
                "why": "Needed to verify harmony/key/drum stability before vs after C++ changes.",
                "architecture_upgrade": "Upgrade to NEXUS-062+ (`--compare-midi`).",
            })

    if "Interactive Desktop UI / Custom Rendering" in doms:
        already_covered.append("Native PNG/BMP UI contrast, border clipping, and pixel-diff regression (`--fast-vision`, `--compare-images`).")

    if not missing:
        missing.append({
            "area": "Honest Architectural Boundary (Multi-File Feature Authoring vs Verification)",
            "why": "All static auditing, symbol impact, sandboxed hygiene patching, live Visual Studio CTest execution, and MIDI/Audio/UI verification are 100% covered natively! What TRIL (non-LLM) does NOT replace is authoring brand-new multi-file C++ features from scratch.",
            "architecture_upgrade": "Use TRIL-Nexus + OpenCode together: TRIL audits, maps symbol impact, proves diffs, verifies MIDI/Audio/UI, and runs live CTest; OpenCode writes large multi-file C++ feature implementations guided by TRIL's verified plans.",
        })

    return {
        "ok": True,
        "target_project": proj,
        "tril_architecture": tril_prof,
        "toolchain": tc,
        "already_covered": already_covered,
        "missing_skills_and_arch": missing,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }
