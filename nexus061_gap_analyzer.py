"""NEXUS-061A: Smart Fuzzy Multi-Path Resolver + Cross-Project vs TRIL Capability-Gap Analyzer.

100% native TRIL (zero foreign LLMs, zero edits to user files, strictly read-only):
  1. `resolve_fuzzy_windows_path()` + `extract_all_paths_fuzzy()`:
       - Extracts ALL local Windows paths from a multi-clause prompt even when followed by
         questions ('F:\\Trance VST\\src what skills do you need?').
       - Automatically trims trailing non-path words from the right until an existing path matches,
         AND fuzzy-corrects misspelled folder/file segments against real entries on disk
         (e.g. 'F:\\Projec Wall-E\\components\\TRIL-NExus\\nexus060r2_chat.py' ->
               'F:\\Project Wall-E\\components\\TRIL-Nexus\\nexus060r2_chat.py').
  2. `analyze_capability_gap(target_path, tril_path)`:
       - Profiles the target project's real technical footprint (languages, file/line scale,
         frameworks/domains, hotspots, sibling tests/CMake).
       - Audits TRIL's own architecture file & imports to inventory what TRIL ALREADY has.
       - Computes concrete, evidence-grounded Skills & Architecture Gaps TRIL needs to actively
         develop/maintain that target project.
"""
from __future__ import annotations

import difflib
from pathlib import Path
import re
import shutil
import time
from typing import Any

import nexus059r2_chat as base059r2

DRIVE_START_RE = re.compile(r"[A-Za-z]:\\")
GAP_INTENT_RE = re.compile(
    r"\b(?:what\s+skills?|skills?\s+(?:do\s+you\s+)?need|what\s+do\s+you\s+need\s+in\s+your\s+arch|arhitecture|architecture\s+for|"
    r"continue\s+the\s+project|figure\s+out\s+what\s+you\s+need|capability\s+gap|gap\s+analysis)\b",
    re.I,
)


def _fuzzy_resolve_segments(candidate: str) -> Path | None:
    """Resolve a Windows path segment-by-segment with case-insensitive + fuzzy sibling matching."""
    cand = candidate.strip(" .?!,;\"'")
    if len(cand) < 3 or cand[1:3] != ":\\":
        return None
    p = Path(cand)
    if p.exists():
        return p

    drive = cand[:3]  # e.g. 'F:\\'
    if not Path(drive).exists():
        return None

    parts = [seg for seg in cand[3:].split("\\") if seg]
    cur = Path(drive)
    for seg in parts:
        nxt = cur / seg
        if nxt.exists():
            cur = nxt
            continue
        try:
            entries = list(cur.iterdir())
        except OSError:
            return None
        names = [e.name for e in entries]
        low_map = {e.name.lower(): e for e in entries}
        if seg.lower() in low_map:
            cur = low_map[seg.lower()]
            continue
        # Fuzzy match against sibling directory/file names
        matches = difflib.get_close_matches(seg.lower(), list(low_map.keys()), n=1, cutoff=0.72)
        if matches:
            cur = low_map[matches[0]]
        else:
            return None
    return cur if cur.exists() else None


def resolve_fuzzy_windows_path(raw_span: str) -> Path | None:
    """Trim trailing non-path English words from the right until a real (or fuzzy-matched) path resolves."""
    s = raw_span.strip(" .?!,;\"'")
    # First try exact/fuzzy on full span, then progressively trim trailing space-separated words
    words = s.split()
    for end_idx in range(len(words), 0, -1):
        cand = " ".join(words[:end_idx]).rstrip(" .?!,;\"'")
        if len(cand) < 3:
            break
        res = _fuzzy_resolve_segments(cand)
        if res is not None:
            return res
    return None


def extract_all_paths_fuzzy(raw: str) -> list[Path]:
    """Extract and fuzzy-resolve ALL Windows drive paths present in `raw`."""
    starts = [m.start() for m in DRIVE_START_RE.finditer(raw)]
    if not starts:
        return []
    resolved: list[Path] = []
    for i, st in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(raw)
        chunk = raw[st:end]
        # Stop before obvious clause breaks
        chunk = re.split(r"[?\n;]", chunk, maxsplit=1)[0]
        p = resolve_fuzzy_windows_path(chunk)
        if p is not None and p not in resolved:
            resolved.append(p)
    return resolved


def profile_target_project(target: Path) -> dict[str, Any]:
    """Scan target project read-only and derive its real languages, domains, and scale."""
    rep = base059r2.inspect_project_r2(str(target), max_files=1000)
    if not rep.get("ok"):
        return {"ok": False, "error": rep.get("error", "audit failed")}

    exts = rep.get("by_extension") or {}
    root = target if target.is_dir() else target.parent
    parent_root = root.parent if root.name.lower() == "src" else root

    # Inspect filenames & parent structure to detect real engineering domains (100% evidence-driven)
    file_names_low = " ".join(p.name.lower() for p in list(root.rglob("*"))[:400] if p.is_file())
    has_cpp = any(k in exts for k in (".cpp", ".hpp", ".h", ".cc", ".c"))
    has_py = ".py" in exts
    has_cmake = (parent_root / "CMakeLists.txt").exists() or (root / "CMakeLists.txt").exists()
    has_tests_dir = (parent_root / "tests").exists() or (root / "tests").exists()

    domains: list[str] = []
    if has_cpp:
        domains.append("C++17/20 Systems Engineering")
    if any(k in file_names_low for k in ("vst", "audio", "dsp", "synth", "processor", "plugin")):
        domains.append("Real-Time Audio / VST3 / JUCE DSP")
    if any(k in file_names_low for k in ("midi", "harmony", "melody", "arpeggio", "chord", "scale", "arrangement", "drum")):
        domains.append("MIDI / Algorithmic Music Composition & Harmony")
    if any(k in file_names_low for k in ("component", "ui", "editor", "timeline", "widget", "renderer")):
        domains.append("Interactive Desktop UI / Custom Rendering")
    if any(k in file_names_low for k in ("ecs", "physics", "shader", "scene", "mesh", "engine")):
        domains.append("Game Engine / Real-Time Simulation")
    if has_py:
        domains.append("Python / Scripting / ML")

    return {
        "ok": True,
        "path": str(target),
        "files_scanned": rep.get("files_scanned", 1),
        "total_lines": rep.get("total_lines", (rep.get("report") or {}).get("lines", 0)),
        "by_extension": exts,
        "domains": domains,
        "hotspots": rep.get("top_depended_modules", []),
        "severity_counts": rep.get("severity_counts", {}),
        "cycles_found": rep.get("cycles_found", 0),
        "has_cmake": has_cmake,
        "has_tests_dir": has_tests_dir,
    }


def profile_tril_architecture(tril_file: Path) -> dict[str, Any]:
    """Read TRIL's own entry point & module imports to inventory existing native capabilities."""
    text = tril_file.read_text(encoding="utf-8", errors="replace") if tril_file.is_file() else ""
    imports = re.findall(r"^\s*(?:import|from)\s+(nexus[0-9a-zA-Z_]+)", text, re.M)
    caps: list[str] = []
    if any("058" in m or "059" in m for m in imports) or "fast-audit" in text:
        caps.append("Precision C++/Python Static & Header-Cycle Auditor (`--fast-audit`)")
    if any("059" in m for m in imports) or "lam-plan" in text:
        caps.append("TRIL-LAM 4-Step Action Chainer & OpenCode Fix-Plan Generator (`--lam-plan`)")
    if any("060" in m for m in imports) or "fast-midi" in text:
        caps.append("Native Per-Track MIDI/Drum/Key Analyzer + WAV/MP3/FLAC/OGG DSP & FFT (`--fast-midi`, `--fast-audio`)")
    if "fast-vision" in text:
        caps.append("Native PNG/BMP UI Contrast/Clipping & Visual Regression Diff (`--fast-vision`, `--compare-images`)")
    if "055" in text or "054" in text:
        caps.append("Structured Working Memory + DAG Constraint Planner + TRIL-ProgIR Code Atoms")
    if "hlr" in text.lower():
        caps.append("1-Bit 2-Branch Growth HLR + HRL Frontier + Safe Ephemeral Brave Web Research")

    return {
        "file": str(tril_file),
        "lines": len(text.splitlines()),
        "direct_nexus_imports": sorted(set(imports)),
        "capabilities": caps,
    }


def analyze_capability_gap(target_path: Path, tril_path: Path | None = None) -> dict[str, Any]:
    """Compare target project demands against TRIL's audited architecture & local toolchain."""
    t0 = time.perf_counter()
    proj = profile_target_project(target_path)
    if not proj.get("ok"):
        return {"ok": False, "error": proj.get("error")}

    tril_entry = tril_path if (tril_path and tril_path.exists()) else (Path(__file__).resolve().parent / "nexus060r2_chat.py")
    tril_prof = profile_tril_architecture(tril_entry)

    has_cpp_compiler = bool(shutil.which("g++") or shutil.which("clang++") or shutil.which("cl"))
    has_cmake_bin = bool(shutil.which("cmake"))

    already_covered: list[str] = []
    missing_skills_and_arch: list[dict[str, str]] = []

    doms = set(proj["domains"])
    if "C++17/20 Systems Engineering" in doms:
        already_covered.append("Read-only C++ static/logic auditing, header-cycle detection, and OpenCode Fix-Plan generation.")
        if not has_cpp_compiler or not has_cmake_bin:
            missing_skills_and_arch.append({
                "area": "1. C++ Build & Unit-Test Execution Bridge (CMake + MSVC/Clang + CTest)",
                "why": f"Target has {proj['files_scanned']} C++ files ({proj['total_lines']:,} lines)"
                       + (" and a `tests/` suite + `CMakeLists.txt`" if (proj["has_cmake"] or proj["has_tests_dir"]) else "")
                       + ", but no C++ compiler/CMake is currently wired on PATH — TRIL cannot compile or execute your C++ tests yet.",
                "architecture_upgrade": "Add a VS DevEnv / CMake / CTest build-and-test runner module so TRIL can compile changes and verify every C++ unit test automatically.",
            })
        if proj["files_scanned"] >= 50:
            missing_skills_and_arch.append({
                "area": "2. Cross-File C++ Symbol & Call-Graph Indexer (AST / clangd / ctags)",
                "why": f"With {proj['files_scanned']} files and high-fan-in hotspots ({', '.join(h['module'] for h in proj['hotspots'][:3])}), regex auditing cannot answer 'what callers break if I change this method signature?'.",
                "architecture_upgrade": "Add an incremental C++ symbol/reference index (classes, methods, call sites, struct layouts) stored in RAM/ephemeral cache for safe refactoring impact analysis.",
            })
        missing_skills_and_arch.append({
            "area": "3. Sandboxed Patch Proposal & Verification Loop (Safe Edit -> Compile -> Test -> Rollback)",
            "why": "TRIL-LAM currently stops at generating a read-only Fix Plan for OpenCode; it cannot apply a candidate C++ diff in an isolated copy and verify that all tests still pass.",
            "architecture_upgrade": "Add a copy-on-write / temp-worktree patch verifier so TRIL can propose & test C++ fixes autonomously before asking you to accept them.",
        })

    if "MIDI / Algorithmic Music Composition & Harmony" in doms or "Real-Time Audio / VST3 / JUCE DSP" in doms:
        already_covered.append("Per-track MIDI musical/key/drum analysis (`--fast-midi`) and WAV/MP3 DSP/FFT clipping/phase auditing (`--fast-audio`).")
        missing_skills_and_arch.append({
            "area": "4. Automated MIDI-to-Audio / Regression Harness for VST3",
            "why": "To actively develop Trance VST's harmony/melody/arrangement engines, TRIL needs to compare generated MIDI outputs before vs after a C++ change (key stability, voice leading, polyphony, drum groove, zero clipping).",
            "architecture_upgrade": "Add a `compare midi <before.mid> <after.mid>` regression comparator + batch MIDI quality scorer tied to CTest.",
        })

    if "Interactive Desktop UI / Custom Rendering" in doms:
        already_covered.append("Native PNG/BMP UI contrast, border clipping, and pixel-diff regression (`--fast-vision`, `--compare-images`).")

    return {
        "ok": True,
        "target_project": proj,
        "tril_architecture": tril_prof,
        "already_covered": already_covered,
        "missing_skills_and_arch": missing_skills_and_arch,
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }
