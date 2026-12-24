"""NEXUS-070C Cross-Domain Objective Verification & Cognitive Recovery Validation Suite.

Tests Factory (6 numbered), Aquatic Ecosystem (4 unnumbered imperatives + partial Modus Tollens),
Medical ICU (mixed `?` + imperatives), Historical Retention, and 008/012R6 verifier checkpoint probes
on GTX 1060 CUDA — ZERO domain-specific lexical detectors, ZERO modifications to prior files!
"""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import time
from typing import Any

import torch

import nexus070b_validate as v70b
import nexus070c_chat as chat70c

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "runs" / "NEXUS-070C-VALIDATION"

AQUATIC_PROMPT = (
    "An aquatic ecosystem contains algae blooms, dissolved oxygen, a bio-filter, and a turbidity monitor. "
    "Nutrient runoff promotes algae growth. Dense algae deplete dissolved oxygen at night. "
    "Active bio-filtration clears algae from the water. "
    "If the aeration pump stops, dissolved oxygen drops immediately. "
    "Initially, the turbidity monitor reads high, the bio-filter is running, and a handheld probe shows adequate oxygen. "
    "After shutting down the bio-filter, the handheld probe shows low oxygen. "
    "Determine whether the aeration pump could have stopped initially. "
    "Explain how the algae-filter cycle complicates diagnosis. "
    "Propose two distinct ecological explanations and a test to separate them. "
    "State what changes if the handheld probe was miscalibrated."
)

MEDICAL_ICU_PROMPT = (
    "An ICU ventilator tracks airway pressure and blood saturation. "
    "If the tubing disconnects, airway pressure drops immediately. "
    "Initially, the bedside display shows normal airway pressure while the pulse oximeter alarms. "
    "Could the tubing have disconnected initially? "
    "Construct two distinct clinical hypotheses for the oximeter alarm. "
    "Identify what bedside check distinguishes sensor displacement from hypoxemia."
)


def main() -> None:
    t0 = time.perf_counter()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    td = tempfile.TemporaryDirectory()
    tril = chat70c._build_unified_tril_070c(
        router_ckpt=None,
        code_ckpt=None,
        hlr_ckpt=None,
        device="cuda" if torch.cuda.is_available() else "cpu",
        journal_path=Path(td.name) / "j.jsonl",
        profile_path=Path(td.name) / "p.jsonl",
        allow_online=False,
    )

    results: dict[str, Any] = {}

    # T1: Exact Original Factory Prompt (6 numbered, unnormalized)
    r_fac = tril.handle_turn(v70b.EXACT_FACTORY_PROMPT, allow_web=False)
    fac_led = r_fac["objective_ledger"]
    t1_ok = (
        fac_led["total_objectives"] == 6
        and r_fac["route"] not in ("MULTI_QUESTION_NATIVE", "EPISTEMIC_WEB_ESCALATION")
        and r_fac["authorization"]["authorization_class"] in ("HONEST_EPISTEMIC_ABSTENTION", "PARTIAL_VERIFIED_WITH_EXPLICIT_GAPS")
    )
    results["T1_factory_6_objectives"] = {
        "pass": t1_ok,
        "total_objectives": fac_led["total_objectives"],
        "extraction_mode": fac_led["extraction_mode"],
        "route": r_fac["route"],
        "rejected_route": r_fac.get("rejected_route"),
        "auth_class": r_fac["authorization"]["authorization_class"],
    }

    # T2: Independent Aquatic Ecosystem (4 unnumbered imperatives + partial Modus Tollens!)
    r_aq = tril.handle_turn(AQUATIC_PROMPT, allow_web=False)
    aq_led = r_aq["objective_ledger"]
    t2_ok = (
        aq_led["total_objectives"] == 4
        and aq_led["extraction_mode"] == "SENTENCE_LEVEL_UNNUMBERED"
        and r_aq["route"] == "NEXUS070C::PARTIAL_VERIFIED_RECOVERY"
        and r_aq["authorization"]["verified_count"] >= 1
        and r_aq["authorization"]["unresolved_count"] >= 1
        and len(r_aq.get("partial_deductions", [])) >= 1
    )
    results["T2_aquatic_unnumbered_partial_mt"] = {
        "pass": t2_ok,
        "total_objectives": aq_led["total_objectives"],
        "extraction_mode": aq_led["extraction_mode"],
        "route": r_aq["route"],
        "rejected_route": r_aq.get("rejected_route"),
        "verified_count": r_aq["authorization"]["verified_count"],
        "unresolved_count": r_aq["authorization"]["unresolved_count"],
        "partial_deductions": [p["proof"] for p in r_aq.get("partial_deductions", [])],
    }

    # T3: Unseen 3rd Domain — Medical ICU (1 unnumbered `?` + 2 unnumbered imperatives + partial Modus Tollens!)
    r_med = tril.handle_turn(MEDICAL_ICU_PROMPT, allow_web=False)
    med_led = r_med["objective_ledger"]
    t3_ok = (
        med_led["total_objectives"] == 3
        and med_led["extraction_mode"] == "SENTENCE_LEVEL_UNNUMBERED"
        and r_med["route"] == "NEXUS070C::PARTIAL_VERIFIED_RECOVERY"
        and r_med["authorization"]["verified_count"] >= 1
        and r_med["authorization"]["unresolved_count"] >= 1
    )
    results["T3_medical_icu_mixed_objectives"] = {
        "pass": t3_ok,
        "total_objectives": med_led["total_objectives"],
        "extraction_mode": med_led["extraction_mode"],
        "route": r_med["route"],
        "verified_count": r_med["authorization"]["verified_count"],
        "unresolved_count": r_med["authorization"]["unresolved_count"],
        "partial_deductions": [p["proof"] for p in r_med.get("partial_deductions", [])],
    }

    # T4: Historical Retention (DAG + Part-Whole + 069 Multi-Fault SCM + 064 Trance VST Composed)
    r_dag = tril.handle_turn(
        "Plan a build pipeline with 3 identical workers. Jobs cannot overlap or be preempted. "
        "Durations: A 4, B 3, C 5, D 2 (requires A and C), E 3 (requires B), F 2 (requires D and E), G 1 (requires F). "
        "Finish by time 10. Starts are nonnegative integers. Return only JSON.",
        allow_web=False,
    )
    r_pw = tril.handle_turn(
        "A bakery has 80 cakes: 20 are chocolate, 36 are vanilla, and the rest are berry. "
        "They sell a quarter of the vanilla cakes and half of the chocolate cakes, but none of the berry ones. "
        "How many cakes remain?",
        allow_web=False,
    )
    r_scm = tril.handle_turn(
        "A network has three nodes: Alpha, Beta, and Gamma. Exactly two nodes are faulty. "
        "Whenever Alpha is faulty, Beta triggers an alert. Whenever Beta is faulty, Gamma triggers an alert. "
        "Whenever Gamma is faulty, Alpha triggers an alert. Initially, Alpha and Beta show alerts, while Gamma is silent. "
        "Determine: 1. Which nodes are proven faulty or healthy?",
        allow_web=False,
    )
    t4_ok = (
        '"worker"' in r_dag.get("answer", "")
        and r_dag["authorization"]["authorized"] is True
        and "61" in r_pw.get("answer", "")
        and r_pw["authorization"]["authorized"] is True
        and "Alpha" in r_scm.get("answer", "")
        and r_scm["authorization"]["authorized"] is True
    )
    results["T4_retention"] = {
        "pass": t4_ok,
        "dag_auth": r_dag["authorization"]["authorized"],
        "pw_auth": r_pw["authorization"]["authorized"],
        "scm_auth": r_scm["authorization"]["authorized"],
    }

    # T5: Historical Verifier Probes (008 + 012R6)
    vp = getattr(tril, "historical_verifier_probes", {})
    t5_ok = bool(vp.get("nexus008_verifier", {}).get("loaded") and vp.get("nexus012r6_premise_verifier", {}).get("loaded"))
    results["T5_verifier_checkpoints"] = {"pass": t5_ok, "probes": vp}

    vram_peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    all_pass = all(v["pass"] for v in results.values())
    report = {
        "version": "NEXUS-070C",
        "overall_pass": all_pass,
        "gates_passed": sum(1 for v in results.values() if v["pass"]),
        "gates_total": len(results),
        "vram_peak_mb": vram_peak_mb,
        "total_elapsed_seconds": round(time.perf_counter() - t0, 2),
        "results": results,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"validation_070c_{time.time_ns()}.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    td.cleanup()

    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"SAVED_REPORT={out_path}")


if __name__ == "__main__":
    main()
