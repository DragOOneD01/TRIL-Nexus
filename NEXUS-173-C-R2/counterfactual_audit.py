#!/usr/bin/env python3
"""NEXUS-173-C-R2 audit of existing counterfactual-D-v1 and F1-F10 coverage.

This avoids repeating the already executed counterfactual-D-v1 suite when its
artifacts are available and reproducible. It identifies existing supported
checks and the remaining HRL/fresh-process validation gaps for Stage 3/5.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from r2_common import read_json, sha256_file, write_json_exclusive


def audit_counterfactual(source_path):
    source_path = Path(source_path)
    before_hash = sha256_file(source_path)
    data = read_json(source_path)
    after_hash = sha256_file(source_path)
    suite = data.get("counterfactual_suite") or {}
    results = suite.get("results") or {}
    summaries = {}
    for key in sorted(results):
        value = results.get(key) or {}
        item = {
            "fidelity_check": value.get("fidelity_check"),
            "status": value.get("status"),
            "replay_status": value.get("replay_status"),
            "after_outcome": value.get("after_outcome"),
            "before_outcome": value.get("before_outcome"),
            "decision_changed": value.get("decision_changed"),
            "hrl_available": value.get("hrl_available"),
        }
        if key.startswith("F3_") or key.startswith("F4_") or \
                key.startswith("F5_") or key.startswith("F6_"):
            item["interpretation"] = (
                "observed isolated intervention outcome; no required change "
                "is assumed")
        elif key == "F7_hrl_intervention":
            item["interpretation"] = (
                "HRL unavailable in this existing D run; focused HRL C/D "
                "intervention remains for Stage 3")
        elif key == "F8_cold_reload_justification":
            item["interpretation"] = (
                "fresh runtime object in same process; fresh-process historical "
                "retrieval remains for Stage 5")
        elif key == "F10_non_interference":
            item["interpretation"] = (
                "normalized B-vs-instrumented non-interference in mode D; "
                "instrumentation overhead accounted separately")
        else:
            item["interpretation"] = "fidelity check recorded in existing run"
        summaries[key] = item

    f1 = summaries.get("F1_execution_fidelity", {})
    f2 = summaries.get("F2_evidence_fidelity", {})
    f7 = summaries.get("F7_hrl_intervention", {})
    f8 = summaries.get("F8_cold_reload_justification", {})
    f9 = summaries.get("F9_missing_provenance", {})
    f10 = summaries.get("F10_non_interference", {})
    gap_analysis = {
        "existing_supported_fidelity_checks": [
            key for key, item in (
                ("F1_execution_fidelity", f1),
                ("F2_evidence_fidelity", f2),
                ("F8_cold_reload_justification", f8),
                ("F9_missing_provenance", f9),
                ("F10_non_interference", f10),
            ) if item.get("status") == "PASS"
        ],
        "existing_completed_isolated_interventions": [
            key for key in sorted(summaries)
            if (key.startswith("F3_") or key.startswith("F4_")
                or key.startswith("F5_") or key.startswith("F6_"))
            and summaries[key].get("replay_status") == "COMPLETED"
        ],
        "remaining_after_existing_artifacts": [
            {
                "id": "F7_HRL_AVAILABLE_INTERVENTION",
                "reason": (
                    "existing counterfactual-D-v1 reports "
                    f"{f7.get('replay_status')!r} / hrl_available="
                    f"{f7.get('hrl_available')!r}; needs torch venv + frozen "
                    "checkpoints and focused F7 C-vs-D replay in Stage 3"),
                "stage": 3,
            },
            {
                "id": "F8_FRESH_PROCESS_HISTORICAL_RETRIEVAL",
                "reason": (
                    "existing F8 reload constructs a fresh runtime in the same "
                    "process; historical persisted D-v2/C-v1 artifacts need "
                    "retrieval in a separate owner-run process with integrity "
                    "checks in Stage 5"),
                "stage": 5,
            },
            {
                "id": "R1_RERUN_EVIDENCE_AND_COMPLETE_AF",
                "reason": (
                    "R1 test rerun evidence and complete A-F comparison with "
                    "control C are not yet present in existing run artifacts; "
                    "Stages 1 and 2 produce them"),
                "stage": 1,
            },
        ],
    }
    integrity_ok = bool(
        suite.get("original_provenance_unchanged") is True
        and suite.get("original_runtime_cognitive_state_unchanged") is True
        and before_hash == after_hash)
    status = "AUDIT_COMPLETED" if integrity_ok else "INTEGRITY_FAILURE"
    return {
        "audit_version": "NEXUS-173-C-R2",
        "source_path": str(source_path.resolve()),
        "source_sha256_before": before_hash,
        "source_sha256_after": after_hash,
        "source_unchanged": before_hash == after_hash,
        "suite_status": suite.get("status"),
        "suite_decision_id": suite.get("decision_id"),
        "original_provenance_unchanged": suite.get(
            "original_provenance_unchanged"),
        "original_runtime_cognitive_state_unchanged": suite.get(
            "original_runtime_cognitive_state_unchanged"),
        "existing_f1_f10_summary": summaries,
        "gap_analysis": gap_analysis,
        "audit_status": status,
        "notes": [
            "No counterfactual experiment was executed by this audit; it only inspects the existing artifact.",
            "No difference is required for successful F3-F7 interventions; observed outcomes are reported as recorded.",
        ],
        "experimental_pass": "NOT_CLAIMED",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    try:
        report = audit_counterfactual(args.source)
    except Exception as exc:
        report = {
            "audit_version": "NEXUS-173-C-R2",
            "audit_status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "experimental_pass": "NOT_CLAIMED",
        }
    write_json_exclusive(args.output, report)
    return 0 if report.get("audit_status") == "AUDIT_COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
