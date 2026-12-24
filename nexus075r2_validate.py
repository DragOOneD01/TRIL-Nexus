"""NEXUS-075R2: Integrated Validation Through the Unified Interactive Entry Point (Section F).

Validates strictly through `core.handle_turn(prompt)`:
  1. Genuine semantic-to-formal binding executed via original 015G/015IR3 Formal VM
     (multi-entity transfers, periodic temporal horizons, signed transitions).
  2. All 4 substantive faulty-but-structurally-valid recovery tests (NO pre-labeled faults!):
       - Missing operation (`MISSING_TRANSITION`)
       - Incorrect quantity (`QUANTITY_MISMATCH`)
       - Incomplete temporal horizon (`INCOMPLETE_TEMPORAL_HORIZON`)
       - Incorrect entity binding (`ENTITY_BINDING_MISMATCH`)
     Each passes ONLY IF the trace proves all 4 mandatory steps:
       (a) actual faulty 015G VM execution,
       (b) substantive error detection by `CognitiveVerifier075R2`,
       (c) reconsideration via `021R1` HRL without blacklisting `formal_world_vm_015g`,
       (d) production & verification of the corrected 015G Formal VM result!
  3. Rich conversational memory binding: retrieving & reasoning over grounded entity
     states across turns (NOT merely last number!) + strict scope isolation.
  4. Multi-objective preservation + retention of unresolved objectives across turns.
  5. Core 015IR3 + 019R1 Cartography + 021R1 HRL vs random relevance + 6-probe retention.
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
import nexus075r2_core as core75r2

ROOT = Path(__file__).resolve().parent
DEFAULT_REPORT = ROOT / "runs" / "NEXUS-075R2-TRUNK" / "validation_report_075r2.json"


def _format_turn_text(rep: dict[str, Any]) -> str:
    parts = []
    for o in rep["objectives"]:
        ans = o.get("answer")
        if isinstance(ans, dict) and "json_compact" in ans:
            parts.append(str(ans["json_compact"]))
        elif isinstance(ans, dict) and "final_values" in ans:
            parts.append(json.dumps(ans["final_values"], ensure_ascii=False))
        elif isinstance(ans, (dict, list)):
            parts.append(json.dumps(ans, ensure_ascii=False))
        elif ans is not None:
            parts.append(str(ans))
    return "\n".join(parts)


def _check_4step_recovery(rep: dict[str, Any], expected_err_type: str, expected_final: dict[str, int]) -> tuple[bool, dict[str, Any]]:
    """Verify all 4 mandatory recovery criteria from Section F."""
    obj = rep["objectives"][0]
    rtrace = obj.get("recovery_trace", [])
    step1_faulty_executed = bool(rtrace) and isinstance(rtrace[0].get("faulty_output"), dict) and bool(rtrace[0]["faulty_output"].get("executed"))
    detected_types = [e["type"] for e in rtrace[0]["verifier_report"].get("diagnostic_errors", [])] if rtrace else []
    step2_substantive_detected = expected_err_type in detected_types
    step3_reconsidered = bool(rtrace) and rtrace[0].get("action") == "reconsider_representation" and obj.get("revision_round", 0) >= 1
    ans = obj.get("answer") or {}
    step4_corrected_verified = (
        obj.get("status") == "VERIFIED_RESOLVED"
        and ans.get("engine") == "015G_015IR3_FORMAL_VM"
        and ans.get("final_values") == expected_final
    )
    ok = step1_faulty_executed and step2_substantive_detected and step3_reconsidered and step4_corrected_verified
    return ok, {
        "ok": ok,
        "step1_faulty_vm_executed": step1_faulty_executed,
        "step2_detected_types": detected_types,
        "step3_reconsidered_round": obj.get("revision_round", 0),
        "step4_final_values": ans.get("final_values"),
        "expected_final": expected_final,
    }


def run_validation_075r2(device_str: str = "cuda", out_path: Path = DEFAULT_REPORT) -> dict[str, Any]:
    t0 = time.perf_counter()
    if device_str == "cuda" and torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    core = core75r2.Nexus075R2Core(device=device_str)
    unreach = core.rt.r9.r7.UNREACH

    # 1. Core 015IR3 + 019R1 Cartography + Composed Math
    t_015ir3 = val75._test_015ir3_core_memory()
    t_019r1 = core.handle_turn("/cartography", scope="diag_carto")
    t_019r1_ok = t_019r1["overall_status"] == "VERIFIED_RESOLVED" and bool(t_019r1["objectives"][0]["answer"].get("compositional_geometry_verified"))
    t_math = core.handle_turn("What is (7 + 5) * 3?", scope="math_s")
    t_math_ok = t_math["overall_status"] == "VERIFIED_RESOLVED" and t_math["objectives"][0]["answer"].get("answer") == 36

    # 2. All 4 Substantive Faulty-But-Structurally-Valid Recovery Tests (Section F!)
    r_missing_rep = core.handle_turn(
        "Tank Alpha starts with 100 liters. Tank Alpha gains 50 liters. Tank Alpha loses 30 liters. How many liters remain?",
        scope="rec_missing", inject_binding_fault="missing_operation",
    )
    r_missing_ok, r_missing_det = _check_4step_recovery(r_missing_rep, "MISSING_TRANSITION", {"Tank Alpha": 120})

    r_qty_rep = core.handle_turn(
        "Tank Beta starts with 100 liters. Tank Beta gains 50 liters. How many liters does Tank Beta have?",
        scope="rec_qty", inject_binding_fault="incorrect_quantity",
    )
    r_qty_ok, r_qty_det = _check_4step_recovery(r_qty_rep, "QUANTITY_MISMATCH", {"Tank Beta": 150})

    r_temp_rep = core.handle_turn(
        "Depot North starts with 20 crates. Depot North gains 10 crates every cycle. How many crates after 3 cycles?",
        scope="rec_temp", inject_binding_fault="incomplete_temporal",
    )
    r_temp_ok, r_temp_det = _check_4step_recovery(r_temp_rep, "INCOMPLETE_TEMPORAL_HORIZON", {"Depot North": 50})

    r_ent_rep = core.handle_turn(
        "Alice owns 12 books. Bob owns 8 books. She gives him 3 books. How many books does each have?",
        scope="rec_ent", inject_binding_fault="incorrect_entity_binding",
    )
    r_ent_ok, r_ent_det = _check_4step_recovery(r_ent_rep, "ENTITY_BINDING_MISMATCH", {"Alice": 9, "Bob": 11})

    # 3. Rich Conversational Memory Binding (grounded entity states across turns + scope isolation!)
    cm_t1 = core.handle_turn("Tank Orion starts with 100 liters. Tank Orion gains 30 liters. How many liters now?", scope="mem_A")
    cm_t2 = core.handle_turn("Now Tank Orion loses 45 liters. How many liters remain?", scope="mem_A")
    cm_ok = (
        cm_t1["overall_status"] == "VERIFIED_RESOLVED"
        and cm_t1["objectives"][0]["answer"].get("final_values") == {"Tank Orion": 130}
        and cm_t2["overall_status"] == "VERIFIED_RESOLVED"
        and cm_t2["objectives"][0]["answer"].get("final_values") == {"Tank Orion": 85}
    )
    # Scope B must NOT inherit Tank Orion=85 or 130 from Scope A!
    cm_iso = core.handle_turn("Now Tank Orion loses 45 liters. How many liters remain?", scope="mem_B")
    cm_iso_ok = cm_iso["overall_status"] != "VERIFIED_RESOLVED"

    # 4. Multi-Objective Preservation + Retention of Unresolved Objectives Across Follow-Up Turns
    mo_t1 = core.handle_turn(
        "Every authorized member possesses a silver seal. Daren does not possess a silver seal. "
        "1. Determine whether Daren can be an authorized member. "
        "2. What is the population of the unknown city of Xylar?",
        scope="mo_scope",
    )
    # Follow-up unrelated math turn in same scope must RETAIN the unresolved Xylar objective!
    mo_t2 = core.handle_turn("What is 6 * 7?", scope="mo_scope")
    mo_ok = (
        mo_t1["overall_status"] == "PARTIALLY_RESOLVED"
        and mo_t1["resolved_count"] == 1
        and mo_t2["overall_status"] == "VERIFIED_RESOLVED"
        and len(mo_t2["retained_unresolved_in_scope"]) == 1
        and "Xylar" in mo_t2["retained_unresolved_in_scope"][0]
    )

    # 5. Genuine 021R1 HRL (`neural`) vs `random` Relevance Ablation
    ab_prompts = [
        "What is (7 + 5) * 3?",
        "/cartography",
        "Alice owns 12 books. Bob owns 8 books. She gives him 3 books. How many books does each have?",
        bench72.PROBES[0][1],
        bench72.PROBES[1][1],
    ]
    ablation: dict[str, dict[str, Any]] = {}
    for mode in ("neural", "random"):
        sel = rel = short = calls = passed = 0
        for idx, pr in enumerate(ab_prompts):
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
            "passed": passed, "total": len(ab_prompts),
            "selected_actions": sel, "relevant_actions": rel,
            "relevance_rate": round(rel / max(1, sel), 4),
            "shortest_choices": short, "controller_calls": calls,
        }

    # 6. Unmodified 6-Probe Retention (including P4 conservation+coref now executed via 015G Formal VM!)
    probe_passed = 0
    probe_out: dict[str, Any] = {}
    for pid, prompt, exp in bench72.PROBES:
        tr = core.handle_turn(prompt, scope=f"ret_{pid}")
        ans_str = _format_turn_text(tr)
        ok = (tr["overall_status"] == "VERIFIED_RESOLVED") and bench72._check_hit(ans_str, exp, pid)
        probe_passed += int(ok)
        probe_out[pid] = {
            "pass": ok, "status": tr["overall_status"],
            "resolved_goal": tr["objectives"][0].get("resolved_goal") if tr["objectives"] else None,
            "controller_calls": tr["controller_calls"],
        }

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if (device_str == "cuda" and torch.cuda.is_available()) else 0.0
    gates = {
        "core_015ir3_memory_pass": bool(t_015ir3["pass"]),
        "ext_019r1_cartography_pass": t_019r1_ok,
        "math_composed_015g_vm_pass": t_math_ok,
        "recovery_1_missing_operation_4step": r_missing_ok,
        "recovery_2_incorrect_quantity_4step": r_qty_ok,
        "recovery_3_incomplete_temporal_4step": r_temp_ok,
        "recovery_4_incorrect_entity_binding_4step": r_ent_ok,
        "conversational_entity_memory_pass": cm_ok,
        "conversational_scope_isolation_pass": cm_iso_ok,
        "multi_objective_retention_across_turns": mo_ok,
        "hrl_beats_random_relevance": ablation["neural"]["relevance_rate"] > ablation["random"]["relevance_rate"],
        "retention_6probe_ge_5": probe_passed >= 5,
    }
    status = "NEXUS_075R2_PASS" if all(gates.values()) else "NEXUS_075R2_PARTIAL"
    report = {
        "version": "NEXUS-075R2-VALIDATION",
        "status": status,
        "new_parameters": 0,
        "weight_updates": 0,
        "gates": gates,
        "recovery_4step_details": {
            "missing_operation": r_missing_det,
            "incorrect_quantity": r_qty_det,
            "incomplete_temporal": r_temp_det,
            "incorrect_entity_binding": r_ent_det,
        },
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
        "recovery_4step_details": report["recovery_4step_details"],
        "ablation_neural_vs_random": ablation,
        "retention_6probe": report["retention_6probe"]["score"],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": report["elapsed_seconds"],
        "report_path": str(out_path),
    }, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-075R2 Integrated Validation")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--out", type=Path, default=DEFAULT_REPORT)
    args = ap.parse_args()
    rep = run_validation_075r2(device_str=args.device, out_path=args.out)
    return 0 if rep["status"] == "NEXUS_075R2_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
