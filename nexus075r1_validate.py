"""NEXUS-075R1: Integrated Validation Through the Unified Interactive Entry Point (Section G).

All natural-language competence tests execute strictly through `core.handle_turn(prompt)`
— ZERO hidden expressions, ZERO preselected goals, ZERO structured answer hints.

Validates:
  1. Composed mathematical execution via original 015IR3/015G Formal VM + unsupported
     expression distinction (`10 / 0`).
  2. Multi-objective preservation & honest partial resolution (`1/2` resolved -> `PARTIALLY_RESOLVED`,
     never falsely `VERIFIED_RESOLVED`!).
  3. Conversational continuation (`What is 8 + 4?` -> `12`, then `Now multiply that by 5.` -> `60`)
     AND strict cross-scope isolation (switching scope prevents prior result leakage!).
  4. Incorrect-result rejection by Cognitive Verifier + autonomous 021R1 HRL recovery.
  5. Core 015IR3 EvidenceMemory + 019R1 Cartography + 021R1 HRL neural vs random relevance
     + unmodified 6-probe retention (`>= 5/6`).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from typing import Any

import torch

import nexus072_benchmark_compare as bench72
import nexus075_validate as val75
import nexus075r1_core as core75r1

ROOT = Path(__file__).resolve().parent
DEFAULT_REPORT = ROOT / "runs" / "NEXUS-075R1-TRUNK" / "validation_report_075r1.json"


def _format_turn_text(rep: dict[str, Any]) -> str:
    parts = []
    for o in rep["objectives"]:
        ans = o.get("answer")
        if isinstance(ans, dict) and "json_compact" in ans:
            parts.append(str(ans["json_compact"]))
        elif isinstance(ans, (dict, list)):
            parts.append(json.dumps(ans, ensure_ascii=False))
        elif ans is not None:
            parts.append(str(ans))
    return "\n".join(parts)


def run_validation_075r1(device_str: str = "cuda", out_path: Path = DEFAULT_REPORT) -> dict[str, Any]:
    t0 = time.perf_counter()
    if device_str == "cuda" and torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    core = core75r1.Nexus075R1Core(device=device_str)
    unreach = core.rt.r9.r7.UNREACH

    # 1. Core 015IR3 EvidenceMemory + 019R1 Cartography
    t_015ir3 = val75._test_015ir3_core_memory()
    t_019r1_turn = core.handle_turn("/cartography", scope="diag_carto")
    t_019r1_ok = (
        t_019r1_turn["overall_status"] == "VERIFIED_RESOLVED"
        and bool(t_019r1_turn["objectives"][0]["answer"].get("compositional_geometry_verified"))
    )

    # 2. Composed Mathematical Execution via 015IR3/015G Formal VM + Unsupported Distinction (interactive handle_turn!)
    m_comp = core.handle_turn("What is (7 + 5) * 3?", scope="math_test")
    m_comp_ok = (
        m_comp["overall_status"] == "VERIFIED_RESOLVED"
        and m_comp["objectives"][0]["answer"].get("answer") == 36
    )
    m_unsup = core.handle_turn("What is 10 / 0?", scope="math_test")
    m_unsup_ok = (
        m_unsup["overall_status"] == "UNSUPPORTED_OPERATION"
        and m_unsup["objectives"][0]["status"] == "UNSUPPORTED_OPERATION"
    )

    # 3. Conversational Continuation + Strict Scope Separation (interactive handle_turn!)
    conv_t1 = core.handle_turn("What is 8 + 4?", scope="conv_A")
    conv_t2 = core.handle_turn("Now multiply that by 5.", scope="conv_A")
    conv_ok = (
        conv_t1["overall_status"] == "VERIFIED_RESOLVED"
        and conv_t1["objectives"][0]["answer"].get("answer") == 12
        and conv_t2["overall_status"] == "VERIFIED_RESOLVED"
        and conv_t2["objectives"][0]["answer"].get("answer") == 60
    )
    # Switch to unrelated scope `conv_B` -> must NOT inherit `60` or `12` from `conv_A`!
    conv_iso = core.handle_turn("Now multiply that by 5.", scope="conv_B")
    scope_iso_ok = conv_iso["overall_status"] != "VERIFIED_RESOLVED"

    # 4. Multi-Objective Preservation & Honest Partial Resolution (1 solvable + 1 missing evidence)
    multi_prompt = (
        "Every authorized council member possesses a silver seal. "
        "A visitor named Daren does not possess a silver seal. "
        "1. Determine whether Daren can be an authorized council member. "
        "2. What is the population of the unknown city of Xylar?"
    )
    multi_rep = core.handle_turn(multi_prompt, scope="multi_obj")
    multi_ok = (
        multi_rep["overall_status"] == "PARTIALLY_RESOLVED"
        and multi_rep["total_objectives"] == 2
        and multi_rep["resolved_count"] == 1
        and multi_rep["objectives"][0]["status"] == "VERIFIED_RESOLVED"
        and multi_rep["objectives"][1]["status"] in ("MISSING_EVIDENCE", "UNRESOLVED")
    )

    # 5. Incorrect-Result Rejection by Cognitive Verifier + Autonomous 021R1 HRL Recovery
    rec_prompt = (
        "Every authorized council member possesses a silver seal. "
        "Daren does not possess a silver seal. "
        "Determine whether Daren can be an authorized council member."
    )
    # Inject faulty `typed_world_073a` returning an unverified stub -> verifier must reject & HRL must resolve via `modus_tollens_deduce`!
    rec_rep = core.handle_turn(rec_prompt, scope="recovery_test", inject_faulty_capability="typed_world_073a")
    # Also test rejecting faulty `modus_tollens_deduce` -> must NOT accept stub as VERIFIED_RESOLVED!
    rej_rep = core.handle_turn(rec_prompt, scope="reject_test", inject_faulty_capability="modus_tollens_deduce")
    verify_reject_ok = (
        rec_rep["overall_status"] == "VERIFIED_RESOLVED"
        and rej_rep["overall_status"] != "VERIFIED_RESOLVED"
        and bool(rej_rep["objectives"][0].get("rejected_attempts"))
    )

    # 6. Genuine 021R1 HRL Frontier (`neural`) vs `random` Relevance Ablation
    ablation_prompts = [
        "What is (7 + 5) * 3?",
        "/cartography",
        bench72.PROBES[0][1],
        bench72.PROBES[1][1],
        bench72.PROBES[4][1],
    ]
    ablation: dict[str, dict[str, Any]] = {}
    for mode in ("neural", "random"):
        sel = rel = short = calls = passed = 0
        for idx, pr in enumerate(ablation_prompts):
            tr = core.handle_turn(pr, scope=f"ab_{mode}_{idx}", mode=mode)
            passed += int(tr["overall_status"] == "VERIFIED_RESOLVED")
            calls += tr["controller_calls"]
            for o in tr["objectives"]:
                for ev in o.get("events", []):
                    s = ev.get("selected")
                    if s is None:
                        continue
                    sel += 1
                    d = ev["teacher_dist_diag"][s]
                    if d < unreach:
                        rel += 1
                        if d == min(ev["teacher_dist_diag"].values()):
                            short += 1
        ablation[mode] = {
            "passed": passed, "total": len(ablation_prompts),
            "selected_actions": sel, "relevant_actions": rel,
            "relevance_rate": round(rel / max(1, sel), 4),
            "shortest_choices": short, "controller_calls": calls,
        }

    # 7. Unmodified 6-Probe Prior Competence Retention (through interactive handle_turn!)
    probe_passed = 0
    probe_out: dict[str, Any] = {}
    for pid, prompt, exp in bench72.PROBES:
        tr = core.handle_turn(prompt, scope=f"ret_{pid}")
        ans_str = _format_turn_text(tr)
        ok = (tr["overall_status"] == "VERIFIED_RESOLVED") and bench72._check_hit(ans_str, exp, pid)
        probe_passed += int(ok)
        probe_out[pid] = {
            "pass": ok, "status": tr["overall_status"],
            "controller_calls": tr["controller_calls"],
        }

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if (device_str == "cuda" and torch.cuda.is_available()) else 0.0
    gates = {
        "core_015ir3_memory_pass": bool(t_015ir3["pass"]),
        "ext_019r1_cartography_pass": t_019r1_ok,
        "math_composed_015ir3_vm_pass": m_comp_ok,
        "math_unsupported_distinction_pass": m_unsup_ok,
        "conversational_continuation_pass": conv_ok,
        "conversational_scope_isolation_pass": scope_iso_ok,
        "multi_objective_partial_resolution_pass": multi_ok,
        "verifier_rejection_and_recovery_pass": verify_reject_ok,
        "hrl_beats_random_relevance": ablation["neural"]["relevance_rate"] > ablation["random"]["relevance_rate"],
        "retention_6probe_ge_5": probe_passed >= 5,
    }
    status = "NEXUS_075R1_PASS" if all(gates.values()) else "NEXUS_075R1_PARTIAL"
    report = {
        "version": "NEXUS-075R1-VALIDATION",
        "status": status,
        "new_parameters": 0,
        "weight_updates": 0,
        "gates": gates,
        "math_composed": m_comp,
        "math_unsupported": m_unsup,
        "conversational": {"t1": conv_t1["overall_status"], "t2": conv_t2["overall_status"], "isolated_B": conv_iso["overall_status"]},
        "multi_objective": {"status": multi_rep["overall_status"], "resolved": multi_rep["resolved_count"], "total": multi_rep["total_objectives"]},
        "ablation_neural_vs_random": ablation,
        "retention_6probe": {"score": f"{probe_passed}/{len(bench72.PROBES)}", "probes": probe_out},
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "gates": gates,
        "ablation_neural_vs_random": ablation,
        "retention_6probe": report["retention_6probe"]["score"],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": report["elapsed_seconds"],
        "report_path": str(out_path),
    }, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-075R1 Integrated Validation")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--out", type=Path, default=DEFAULT_REPORT)
    args = ap.parse_args()
    rep = run_validation_075r1(device_str=args.device, out_path=args.out)
    return 0 if rep["status"] == "NEXUS_075R1_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
