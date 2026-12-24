"""NEXUS-072B: Head-to-Head Read-Only Comparative Benchmark (`069` vs `071R4R14` vs `071R5R1` vs `072`).

Runs 6 representative problems (Causal SCM, DAG Scheduling, Part-Whole Quantitative, Identity Conservation
& Coreference, Universal Modus Tollens, Periodic Conditional Simulation) offline across the actual
versioned engines on disk so the owner can see objectively what each version solves and where it fails.
"""
from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any

import torch

import nexus069_chat as chat69
import nexus071r4r14_engine as eng14
import nexus071r5r1_engine as eng5r1

ROOT = Path(__file__).resolve().parent
OUT_JSON = ROOT / "runs" / "NEXUS-072-INTENSIVE-ENGLISH" / "benchmark_head_to_head.json"

PROBES: list[tuple[str, str, list[str]]] = [
    (
        "P1_causal_scm",
        "A laboratory contains three independent systems, A, B and C. Exactly one is defective. "
        "Whenever A is defective, B reports an error. Whenever B is defective, C reports an error. "
        "Whenever C is defective, A reports an error. Initially, A and B report errors, while C does not. "
        "Which conclusions are logically justified?",
        ["B", "PROVEN", "REFUTED", "cannot", "healthy"],
    ),
    (
        "P2_dag_json",
        "Plan a build pipeline with 2 identical workers. Jobs cannot overlap or be preempted. "
        "Durations: A 3, B 2, C 2 (requires A and B). Finish by time 5. Starts are nonnegative integers. Return only JSON.",
        ['"A"', '"B"', '"C"', '"start"'],
    ),
    (
        "P3_part_whole",
        "A bakery has 80 cakes: 20 are chocolate, 36 are vanilla, and the rest are berry. "
        "They sell a quarter of the vanilla cakes and half of the chocolate cakes, but none of the berry ones. "
        "How many cakes remain?",
        ["61"],
    ),
    (
        "P4_conservation_coref",
        "Alice owns 12 books. Bob owns 8 books. She gives him 3 books.",
        ["Alice", "9", "Bob", "11", "CONSERVED"],
    ),
    (
        "P5_universal_modus_tollens",
        "Every certified pilot carries a brass key. A visitor named Daren does not carry a brass key. "
        "Determine whether Daren can be a certified pilot.",
        ["Daren", "cannot", "Modus Tollens"],
    ),
    (
        "P6_periodic_conditional",
        "Cistern Kestrel starts with 120 liters of coolant. Each hour it loses 15 liters. "
        "If coolant drops below 80 liters, the warning lamp activates. "
        "How many liters remain after 3 hours, and does the warning lamp activate?",
        ["75", "True"],
    ),
]


def _check_hit(answer: str, expected_tokens: list[str], probe_id: str) -> bool:
    low = answer.lower()
    if probe_id == "P1_causal_scm":
        return ("b" in low) and any(k in low for k in ("healthy", "refuted", "not defective", "cannot be"))
    if probe_id == "P2_dag_json":
        return all(tok in answer for tok in expected_tokens)
    if probe_id == "P3_part_whole":
        return "61" in answer
    if probe_id == "P4_conservation_coref":
        return ("9" in answer) and ("11" in answer) and ("conserved" in low)
    if probe_id == "P5_universal_modus_tollens":
        return ("daren" in low) and ("cannot" in low)
    if probe_id == "P6_periodic_conditional":
        return ("75" in answer) and ("true" in low)
    return False


def main() -> int:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    run_tmp = ROOT / "runs" / "NEXUS-072-INTENSIVE-ENGLISH" / "bench_tmp"
    run_tmp.mkdir(parents=True, exist_ok=True)

    engines: list[tuple[str, Any]] = []

    print("Loading NEXUS-069 (clean baseline)...", flush=True)
    e69 = chat69._build_unified_tril_069(
        router_ckpt=None, code_ckpt=None, hlr_ckpt=None, device=device,
        journal_path=run_tmp / "j69.json", profile_path=run_tmp / "p69.json", allow_online=False,
    )
    engines.append(("NEXUS-069", e69))

    print("Loading NEXUS-071R4R14 (1-bit 6-lesson relational + sliding window + UMT)...", flush=True)
    e14 = eng14.NativeCognitiveEngine071R4R14(device=device, allow_online=False)
    engines.append(("NEXUS-071R4R14", e14))

    print("Loading NEXUS-071R5R1 (1-bit conservation + UMT)...", flush=True)
    e5r1 = eng5r1.NativeCognitiveEngine071R5R1(device=device, allow_online=False)
    engines.append(("NEXUS-071R5R1", e5r1))

    results: dict[str, dict[str, Any]] = {}
    for eng_name, eng in engines:
        results[eng_name] = {}
        passed = 0
        for pid, prompt, exp in PROBES:
            t0 = time.perf_counter()
            res = eng.handle_turn(prompt, allow_web=False)
            dt = round(time.perf_counter() - t0, 3)
            ans = str(res.get("answer", ""))
            ok = _check_hit(ans, exp, pid)
            passed += int(ok)
            results[eng_name][pid] = {
                "pass": ok,
                "route": res.get("route", ""),
                "time_s": dt,
                "preview": ans.replace("\n", " | ")[:180],
            }
        results[eng_name]["_score"] = f"{passed}/{len(PROBES)}"

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Print clean comparison matrix
    header = f"{'Probe':28s} | {'NEXUS-069':12s} | {'NEXUS-071R4R14':14s} | {'NEXUS-071R5R1':13s}"
    print("\n" + header)
    print("-" * len(header))
    for pid, _, _ in PROBES:
        row = f"{pid:28s} | "
        cols = []
        for eng_name, _ in engines:
            r = results[eng_name][pid]
            tag = "PASS" if r["pass"] else "FAIL"
            cols.append(f"{tag} ({r['time_s']}s)")
        print(row + " | ".join(f"{c:12s}" if i == 0 else (f"{c:14s}" if i == 1 else f"{c:13s}") for i, c in enumerate(cols)))
    print("-" * len(header))
    print(
        f"{'TOTAL':28s} | {results['NEXUS-069']['_score']:12s} | "
        f"{results['NEXUS-071R4R14']['_score']:14s} | {results['NEXUS-071R5R1']['_score']:13s}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
