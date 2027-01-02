#!/usr/bin/env python3
"""NEXUS-173-C-R2 historical persistence and regression validation runner.

Runs in a fresh owner process, copies historical state/provenance artifacts to
temporary read-only inputs, verifies integrity and cold-reload justification
retrieval, and runs the preserved non-interference check in mode D. Original
artifacts are never written or modified.
"""

from __future__ import annotations

import argparse
import copy
import shutil
import tempfile
from pathlib import Path

from r2_common import (
    b_root,
    ensure_base_sys_path,
    read_json,
    sha256_file,
    sha256_obj,
    write_json_exclusive,
)

ensure_base_sys_path()
import decision_provenance as c_provenance  # noqa: E402
from counterfactual_evaluation import non_interference_check  # noqa: E402
from native_justification import create_native_runtime  # noqa: E402


def _reload_and_verify(state_path, provenance_path, mode, repo_root):
    state_path = Path(state_path)
    provenance_path = Path(provenance_path)
    result = {
        "mode": mode,
        "state_path": str(state_path.resolve()),
        "provenance_path": str(provenance_path.resolve()),
        "files_exist": state_path.is_file() and provenance_path.is_file(),
        "records": [],
        "errors": [],
    }
    if not result["files_exist"]:
        result["errors"].append("state or provenance file missing")
        result["status"] = "ERROR"
        return result
    before_state_hash = sha256_file(state_path)
    before_prov_hash = sha256_file(provenance_path)
    with tempfile.TemporaryDirectory(prefix="nexus173c_r2_persist_") as tmpdir:
        tmp = Path(tmpdir)
        temp_state = tmp / "runtime_state.json"
        temp_prov = tmp / "decision_provenance.json"
        shutil.copyfile(state_path, temp_state)
        shutil.copyfile(provenance_path, temp_prov)
        runtime = create_native_runtime(
            repo_root, state_path=temp_state, mode=mode,
            provenance_path=temp_prov,
            nexus173b_root=str(b_root()),
            checkpoints_dir=None, device="cpu")
        runtime.load_state(temp_state)
        loaded_provenance_on_start = runtime._provenance_loaded_on_start
        records = list((runtime.provenance_store.data.get("records") or {}).items())
        state_decisions = {
            d.get("decision_id"): d for d in (runtime.state.get("decisions") or [])
        }
        history_decision_ids = {
            h.get("decision_id") for h in (
                runtime.state.get("commitment_history") or [])
        }
        result["loaded_provenance_on_start"] = loaded_provenance_on_start
        result["provenance_store_loaded_from_disk"] = (
            runtime.provenance_store.loaded_from_disk)
        result["record_count"] = len(records)
        for decision_id, record in records:
            justification = runtime.justify(decision_id, "why_decision")
            direct = c_provenance.build_justification(
                runtime.provenance_store, decision_id, "why_decision",
                provenance_origin="COLD_RELOAD_LOADED_PROVENANCE")
            prov_errors = c_provenance.validate_provenance_record(record)
            just_errors = c_provenance.validate_justification(justification)
            origin = (justification.get("justification_origin") or {}).get(
                "cold_reload_persisted_provenance")
            refs = record.get("provenance_references") or {}
            item = {
                "decision_id": decision_id,
                "outcome": record.get("selected_outcome"),
                "justification_decision": justification.get("decision"),
                "justification_status": justification.get("justification_status"),
                "justification_origin": origin,
                "new_reasoning_performed": (
                    justification.get("justification_origin") or {}).get(
                        "new_reasoning_performed"),
                "provenance_validation_errors": prov_errors,
                "justification_validation_errors": just_errors,
                "decision_consistent_with_record": (
                    justification.get("decision") == record.get("selected_outcome")),
                "record_hash": sha256_obj(record),
                "justification_hash": sha256_obj(justification),
                "essential_equals_direct_builder": (
                    justification.get("decision") == direct.get("decision")
                    and justification.get("justification_status")
                    == direct.get("justification_status")
                    and justification.get("decision_basis")
                    == direct.get("decision_basis")),
                "origin_is_cold_reload": (
                    origin == "COLD_RELOAD_LOADED_PROVENANCE"),
                "provenance_references_decision_bound": (
                    refs.get("decision_id") == decision_id),
                "evidence_reference_ids": list(refs.get("evidence_ids") or []),
                "supporting_evidence_ids": list(
                    refs.get("supporting_evidence_ids") or []),
                "contradictory_evidence_ids": list(
                    refs.get("contradictory_evidence_ids") or []),
                "decision_present_in_loaded_state": decision_id in state_decisions,
                "decision_present_in_commitment_history": (
                    decision_id in history_decision_ids),
                "claims_count": len(
                    (justification.get("decision_basis") or {}).get("claims") or []),
                "all_claims_traceable": (
                    justification.get("decision_basis") or {}).get(
                        "all_claims_traceable"),
            }
            result["records"].append(item)
            if prov_errors:
                result["errors"].append(
                    f"{decision_id}:provenance_validation:{prov_errors}")
            if just_errors:
                result["errors"].append(
                    f"{decision_id}:justification_validation:{just_errors}")
            if not item["decision_consistent_with_record"]:
                result["errors"].append(f"{decision_id}:decision_mismatch")
            if not item["origin_is_cold_reload"]:
                result["errors"].append(f"{decision_id}:origin_not_cold_reload")
            if not item["provenance_references_decision_bound"]:
                result["errors"].append(f"{decision_id}:reference_not_bound")
            if not item["decision_present_in_loaded_state"]:
                result["errors"].append(f"{decision_id}:decision_not_in_state")
            if item["new_reasoning_performed"] is not False:
                result["errors"].append(f"{decision_id}:new_reasoning_not_false")
    after_state_hash = sha256_file(state_path)
    after_prov_hash = sha256_file(provenance_path)
    result.update({
        "state_sha256_before": before_state_hash,
        "state_sha256_after": after_state_hash,
        "state_file_unchanged": before_state_hash == after_state_hash,
        "provenance_sha256_before": before_prov_hash,
        "provenance_sha256_after": after_prov_hash,
        "provenance_file_unchanged": before_prov_hash == after_prov_hash,
    })
    if not result["state_file_unchanged"]:
        result["errors"].append("original_state_file_mutated")
    if not result["provenance_file_unchanged"]:
        result["errors"].append("original_provenance_file_mutated")
    result["status"] = "PASS" if (result["records"] and not result["errors"]) else "FAIL"
    return result


def run_persistence_regression(repo_root, public_case_path,
                               state_d, prov_d, state_c, prov_c, output_path):
    public_case = read_json(public_case_path)
    reload_d = _reload_and_verify(state_d, prov_d, "D", repo_root)
    reload_c = _reload_and_verify(state_c, prov_c, "C", repo_root)
    non_interference = non_interference_check(
        public_case, repo_root, mode="D", checkpoints_dir=None, device="cpu",
        hrl_seed=174001, required_corroboration=2, bootstrap_use_hrl=False,
        hrl_overlay=None, nexus173b_root=str(b_root()))
    checks = {
        "historical_D_reload": reload_d,
        "historical_C_reload": reload_c,
        "non_interference_mode_D": non_interference,
    }
    overall_pass = bool(
        reload_d.get("status") == "PASS"
        and reload_c.get("status") == "PASS"
        and non_interference.get("status") == "PASS")
    report = {
        "runner_version": "NEXUS-173-C-R2",
        "execution_status": "COMPLETED",
        "status": "PASS" if overall_pass else "FAIL",
        "repo_root": str(Path(repo_root).resolve()),
        "public_case_path": str(Path(public_case_path).resolve()),
        "checks": checks,
        "new_runtime_validation": "OWNER_RUN_REQUIRED",
        "experimental_pass": "NOT_CLAIMED",
        "cognitive_capability_promotion": "NONE",
        "notes": [
            "Fresh owner process loads copied historical artifacts; original files are hashed before/after and are not modified.",
            "Non-interference in this stage runs mode D (no checkpoint load); HRL mode C validation belongs to Stage 3.",
            "No new cognitive reasoning is performed by cold-reload justification retrieval.",
        ],
    }
    write_json_exclusive(output_path, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--public-case", type=Path, required=True)
    parser.add_argument("--state-d", type=Path, required=True)
    parser.add_argument("--prov-d", type=Path, required=True)
    parser.add_argument("--state-c", type=Path, required=True)
    parser.add_argument("--prov-c", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    try:
        report = run_persistence_regression(
            args.repo_root, args.public_case, args.state_d, args.prov_d,
            args.state_c, args.prov_c, args.output)
        return 0 if report.get("status") == "PASS" else 1
    except Exception as exc:
        write_json_exclusive(args.output, {
            "runner_version": "NEXUS-173-C-R2",
            "execution_status": "ERROR",
            "status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "experimental_pass": "NOT_CLAIMED",
            "cognitive_capability_promotion": "NONE",
        })
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
