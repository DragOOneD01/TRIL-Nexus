"""NEXUS-075: End-to-End Structural & Cognitive Validation Suite (Zero Training).

Executes all 4 owner-approved acceptance tests for the rebuilt main trunk:
  1. Core Trunk & Extensions Integrity:
       - 015IR3 EvidenceMemory (exact lookup, scope separation, duplicate idempotency,
         contradiction quarantine, UNKNOWN != FALSE, OR pos/neg/unk, 010 journal roundtrip)
       - 021R1 `graph_test()` + `TRUNK_CATALOG_075` native `size <= 16` check
       - 019R1 live CUDA compositional geometry probe over frozen 005R6
  2. Multi-Step 021R1 HRL Composition + Contradiction Quarantine & Autonomous Replanning
  3. Genuine HRL Contribution Ablation: `neural` (Frozen 006/007/009 HRL Frontier) vs `random`
  4. Prior Competence Retention (Unmodified 6-probe benchmark)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile
import time
from typing import Any

import torch

import nexus010 as mem010
import nexus015ir3 as ir3
import nexus021r1 as c21
import nexus072_benchmark_compare as bench72
import nexus075_core_trunk as trunk75

ROOT = Path(__file__).resolve().parent
DEFAULT_REPORT = ROOT / "runs" / "NEXUS-075-TRUNK" / "validation_report_075.json"


def _test_015ir3_core_memory() -> dict[str, Any]:
    """Verify 015IR3 EvidenceMemory invariants on 010 Journal + exact Index."""
    em = ir3.EvidenceMemory(mem010)
    # 1. Unknown lookup
    ev, val, conf = em.lookup("scope_A", "src_1")
    assert ev == [] and val is None and conf is False
    # 2. Exact record + lookup + duplicate idempotency
    em.record("scope_A", "src_1", 2, "certified_pos")
    em.record("scope_A", "src_1", 2, "certified_pos")
    ev, val, conf = em.lookup("scope_A", "src_1")
    assert len(ev) == 1 and val == 2 and conf is False
    # 3. Scope separation
    _, val_b, conf_b = em.lookup("scope_B", "src_1")
    assert val_b is None and conf_b is False
    # 4. Contradiction quarantine (same scope+source receives conflicting value 16)
    em.record("scope_A", "src_1", 16, "contradictory_neg")
    ev, val, conf = em.lookup("scope_A", "src_1")
    assert val is None and conf is True
    # 5. OR aggregation (POS / NEG / UNKNOWN; unknown != false)
    assert ir3.aggregate([ir3.NEG, ir3.POS, ir3.UNKNOWN]) == ir3.POS
    assert ir3.aggregate([ir3.NEG, ir3.NEG]) == ir3.NEG
    assert ir3.aggregate([ir3.NEG, ir3.UNKNOWN]) == ir3.UNKNOWN
    # 6. 010 Journal save/restore roundtrip
    em.record("scope_C", "src_ok", 16, "certified_neg")
    with tempfile.TemporaryDirectory() as td:
        jp = Path(td) / "journal_010.json"
        em.save(jp)
        em2 = ir3.EvidenceMemory.restore(mem010, jp)
        _, v_q, c_q = em2.lookup("scope_A", "src_1")
        _, v_c, c_c = em2.lookup("scope_C", "src_ok")
        assert v_q is None and c_q is True
        assert v_c == 16 and c_c is False
    return {
        "pass": True,
        "checks": ["unknown", "exact_lookup", "duplicate_idempotent", "scope_separation", "contradiction_quarantine", "or_aggregation", "010_journal_roundtrip"],
    }


def _score_trace_relevance(trace: dict[str, Any], unreach: int) -> dict[str, int]:
    sel = rel = shortest = 0
    for ev in trace["events"]:
        s = ev.get("selected")
        if s is None:
            continue
        sel += 1
        d = ev["teacher_dist_diag"][s]
        if d < unreach:
            rel += 1
            if d == min(ev["teacher_dist_diag"].values()):
                shortest += 1
    return {"selected": sel, "relevant": rel, "shortest": shortest}


def run_validation_075(device_str: str = "cuda", out_path: Path = DEFAULT_REPORT) -> dict[str, Any]:
    t0 = time.perf_counter()
    if device_str == "cuda" and torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    # Instantiate rebuilt main trunk (015IR3 + 021R1 + 019R1)
    trunk = trunk75.Nexus075CoreTrunk(device=device_str)
    unreach = trunk.rt.r9.r7.UNREACH

    # === TEST 1: Core Trunk & Extensions Integrity ===
    t1_015ir3 = _test_015ir3_core_memory()
    c21.graph_test()
    assert len(trunk75.TRUNK_CATALOG_075) + 2 <= 16, "Catalog exceeds 021R1 size=16 bound!"
    t1_019r1 = trunk.run_019r1_cartography_probe(seed=190191, max_pairs=12)

    # Seed 015IR3 EvidenceMemory for multi-step epistemic composition
    trunk.record_evidence("plant_check", "sensor_alpha", 16, "certified_neg")
    trunk.record_evidence("plant_check", "sensor_beta", 2, "certified_pos")
    trunk.record_evidence("plant_check", "sensor_gamma", 2, "claim_1")
    trunk.record_evidence("plant_check", "sensor_gamma", 16, "claim_2_conflict")  # Quarantined!

    # === TEST 2 & 3: Multi-Step 021R1 HRL Composition + Contradiction Recovery + Neural vs Random Ablation ===
    cases = [
        ("C1_epistemic_2hop", "epistemic_verdict", {"scope": "plant_check", "sources": ["sensor_alpha", "sensor_beta", "sensor_gamma"], "expression": "7+5", "raw_text": "hello", "cartography_seed": 190191}, False, ()),
        ("C2_formal_vm_015ir3", "formal_answer", {"expression": "7*6", "scope": "plant_check", "sources": ["sensor_alpha"], "raw_text": "hello", "cartography_seed": 190191}, False, ()),
        ("C3_cartography_019r1", "cartography_report", {"cartography_seed": 190191, "expression": "7+5", "scope": "plant_check", "sources": ["sensor_alpha"], "raw_text": "hello"}, False, ()),
        ("C4_dag_planner_050", "dag_schedule", {"raw_text": bench72.PROBES[1][1], "expression": "7+5", "scope": "plant_check", "sources": ["sensor_alpha"]}, False, ()),
        ("C5_causal_scm_069", "causal_verdict", {"raw_text": bench72.PROBES[0][1], "expression": "7+5", "scope": "plant_check", "sources": ["sensor_alpha"]}, False, ()),
        ("C6_grounder_contradiction_replan", "world_state_answer", {"raw_text": "Every authorized member possesses a silver seal. Daren does not possess a silver seal. Can Daren be an authorized member?", "expression": "7+5"}, True, ("logical_verdict",)),
    ]

    ablation: dict[str, dict[str, Any]] = {}
    for mode in ("neural", "random"):
        resolved_cnt = 0
        sel_tot = rel_tot = short_tot = calls_tot = 0
        case_out = []
        for idx, (cid, goal, init_s, inj_fail, fallbacks) in enumerate(cases):
            tr = trunk.compose(
                goal, init_s, mode=mode, seed=75100 + idx * 31,
                inject_grounder_failure=inj_fail, fallback_goals=fallbacks,
            )
            sc = _score_trace_relevance(tr, unreach)
            sel_tot += sc["selected"]
            rel_tot += sc["relevant"]
            short_tot += sc["shortest"]
            calls_tot += tr["controller_calls"]
            ok = tr["status"] == "resolved"
            if cid == "C1_epistemic_2hop":
                ok = ok and isinstance(tr["result"], dict) and tr["result"].get("verdict") == "POSITIVE" and "sensor_gamma" in tr["result"].get("quarantined_sources", [])
            elif cid == "C2_formal_vm_015ir3":
                ok = ok and isinstance(tr["result"], dict) and tr["result"].get("answer") == 42
            elif cid == "C3_cartography_019r1":
                ok = ok and isinstance(tr["result"], dict) and bool(tr["result"].get("compositional_geometry_verified"))
            elif cid == "C6_grounder_contradiction_replan":
                ok = ok and tr["resolved_goal"] == "logical_verdict" and "advisory_grounder" in tr["failed_capabilities"] and "cannot" in str(tr["result"]).lower()
            resolved_cnt += int(ok)
            case_out.append({
                "id": cid, "ok": ok, "status": tr["status"], "resolved_goal": tr["resolved_goal"],
                "actions": [e["selected"] for e in tr["events"]], "failed": tr["failed_capabilities"],
                "controller_calls": tr["controller_calls"],
            })
        ablation[mode] = {
            "passed": resolved_cnt,
            "total": len(cases),
            "selected_actions": sel_tot,
            "relevant_actions": rel_tot,
            "relevance_rate": round(rel_tot / max(1, sel_tot), 4),
            "shortest_choices": short_tot,
            "controller_calls": calls_tot,
            "cases": case_out,
        }

    # Verify contradiction quarantine was actually recorded in 015IR3 EvidenceMemory during C6!
    _, q_val, q_conf = trunk.lookup_evidence("advisory_grounder", "hypothesis_check")
    c6_quarantined_in_015ir3 = (q_val is None and q_conf is True)

    # === TEST 4: Prior Competence Retention (Unmodified 6-probe benchmark) ===
    probe_passed = 0
    probe_results: dict[str, Any] = {}
    for pid, prompt, exp in bench72.PROBES:
        tr = trunk.handle_prompt(prompt, mode="neural")
        ans_str = json.dumps(tr["result"], ensure_ascii=False) if isinstance(tr["result"], (dict, list)) else str(tr["result"])
        ok = bench72._check_hit(ans_str, exp, pid)
        probe_passed += int(ok)
        probe_results[pid] = {
            "pass": ok, "resolved_goal": tr["resolved_goal"],
            "actions": [e["selected"] for e in tr["events"]],
            "controller_calls": tr["controller_calls"],
        }

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if (device_str == "cuda" and torch.cuda.is_available()) else 0.0
    gates = {
        "core_015ir3_memory_pass": bool(t1_015ir3["pass"]),
        "ext_019r1_cartography_pass": bool(t1_019r1["compositional_geometry_verified"]),
        "ext_021r1_neural_composition_pass": ablation["neural"]["passed"] == len(cases),
        "contradiction_quarantine_and_replan": c6_quarantined_in_015ir3 and ablation["neural"]["cases"][-1]["ok"],
        "hrl_beats_random_relevance": ablation["neural"]["relevance_rate"] > ablation["random"]["relevance_rate"],
        "hrl_controller_used": ablation["neural"]["controller_calls"] > 0,
        "retention_6probe_ge_5": probe_passed >= 5,
    }
    status = "NEXUS_075_TRUNK_PASS" if all(gates.values()) else "NEXUS_075_TRUNK_PARTIAL"
    report = {
        "version": "NEXUS-075-TRUNK-VALIDATION",
        "status": status,
        "new_parameters": 0,
        "weight_updates": 0,
        "gates": gates,
        "test1_015ir3_core": t1_015ir3,
        "test1_019r1_cartography": t1_019r1,
        "test2_3_ablation_neural_vs_random": ablation,
        "test4_retention_6probe": {"score": f"{probe_passed}/{len(bench72.PROBES)}", "probes": probe_results},
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "gates": gates,
        "019r1_cartography": t1_019r1,
        "neural_vs_random": {
            "neural": {k: v for k, v in ablation["neural"].items() if k != "cases"},
            "random": {k: v for k, v in ablation["random"].items() if k != "cases"},
        },
        "retention_6probe": report["test4_retention_6probe"]["score"],
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": report["elapsed_seconds"],
        "report_path": str(out_path),
    }, indent=2, ensure_ascii=False))
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-075 Main Trunk Validation (015IR3 + 021R1 + 019R1)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--out", type=Path, default=DEFAULT_REPORT)
    args = ap.parse_args()
    rep = run_validation_075(device_str=args.device, out_path=args.out)
    return 0 if rep["status"] == "NEXUS_075_TRUNK_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
