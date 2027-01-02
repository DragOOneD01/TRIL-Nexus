#!/usr/bin/env python3
"""NEXUS-173-C-R2 consolidated result collector.

Collects existing NEXUS-173-C run artifacts and new R2 owner-stage outputs into
one validation summary without rerunning experiments or overwriting artifacts.
"""

from __future__ import annotations

import argparse
import copy
from pathlib import Path

from r2_common import (
    R2_ROOT,
    c_root,
    create_unique_dir,
    ensure_base_sys_path,
    read_json,
    read_jsonl,
    sha256_file,
    sha256_obj,
    utc_stamp,
    write_json_exclusive,
    write_text_exclusive,
)
from counterfactual_audit import audit_counterfactual

ensure_base_sys_path()
import decision_provenance as c_provenance  # noqa: E402


def _safe_read_json(path):
    try:
        return read_json(path), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def _check_state_bundle(path):
    data, error = _safe_read_json(path)
    if data is None:
        return {"path": str(path), "error": error}
    body = {k: v for k, v in data.items() if k != "integrity_sha256"}
    expected = data.get("integrity_sha256")
    state = data.get("state") or {}
    r12 = data.get("r12_journal") or {}
    return {
        "path": str(path),
        "truthy": True,
        "sha256_file": sha256_file(path),
        "integrity_valid": sha256_obj(body) == expected,
        "runtime_version": data.get("runtime_version"),
        "state_version": data.get("state_version"),
        "state_decision_count": len(state.get("decisions") or []),
        "state_evidence_count": len(state.get("evidence") or {}),
        "state_conflict_count": len(state.get("conflicts") or []),
        "r12_schema_count": len(r12.get("schemas") or []),
        "r12_conflict_count": len(r12.get("conflicts") or []),
        "r12_retraction_count": len(r12.get("retractions") or []),
    }


def _check_provenance_bundle(path):
    data, error = _safe_read_json(path)
    if data is None:
        return {"path": str(path), "error": error}
    try:
        store = c_provenance.DecisionProvenanceStore(path)
        valid = True
        load_error = None
        record_count = len(store.data.get("records") or {})
        intervention_count = len(store.data.get("interventions") or [])
    except Exception as exc:
        valid = False
        load_error = f"{type(exc).__name__}: {exc}"
        record_count = len(data.get("records") or {})
        intervention_count = len(data.get("interventions") or [])
    return {
        "path": str(path),
        "sha256_file": sha256_file(path),
        "integrity_valid": valid,
        "load_error": load_error,
        "store_version": data.get("store_version"),
        "record_count": record_count,
        "intervention_count": intervention_count,
        "record_ids": list((data.get("records") or {}).keys()),
    }


def _summarize_jsonl(path):
    records = read_jsonl(path)
    actions = [r.get("action") for r in records]
    justifications = [
        r for r in records if r.get("action") == "justify" and isinstance(
            r.get("result"), dict)]
    decisions = [
        r.get("resolved_decision_id") for r in justifications
        if r.get("resolved_decision_id")]
    access = [
        r.get("result") for r in records
        if r.get("action") == "cognitive_access" and isinstance(
            r.get("result"), dict)]
    observe_outcomes = [
        (r.get("result") or {}).get("outcome")
        for r in records if r.get("action") == "observe"
        and isinstance(r.get("result"), dict)]
    return {
        "path": str(path),
        "sha256_file": sha256_file(path),
        "action_count": len(records),
        "actions": actions,
        "justification_count": len(justifications),
        "justification_statuses": sorted({
            (r.get("result") or {}).get("justification_status")
            for r in justifications}),
        "schema_validation_error_counts": [
            len(r.get("schema_validation_errors") or []) for r in justifications],
        "resolved_decision_ids": decisions,
        "observe_outcomes": observe_outcomes,
        "cognitive_access_read_only": all(
            bool(a.get("read_only")) for a in access) if access else None,
        "cognitive_access_automatic_reconsideration": any(
            bool(a.get("automatic_reconsideration_triggered")) for a in access)
        if access else None,
        "record_errors": [],
    }


def _summarize_existing_runs(base_runs):
    base_runs = Path(base_runs)
    artifacts = {}
    if base_runs.is_dir():
        for path in sorted(base_runs.iterdir()):
            if path.is_file():
                artifacts[path.name] = {
                    "path": str(path.resolve()),
                    "sha256": sha256_file(path),
                    "size_bytes": path.stat().st_size,
                }
    known = {}
    comparison = base_runs / "comparison-ABDEF-v1.json"
    if comparison.is_file():
        data, error = _safe_read_json(comparison)
        if data is not None:
            controls = data.get("controls") or {}
            known["comparison_ABDEF_v1"] = {
                "path": str(comparison.resolve()),
                "requested_controls": data.get("requested_controls"),
                "present_controls": sorted(controls.keys()),
                "missing_C": "C" not in controls,
                "execution_statuses": {
                    cid: (controls.get(cid) or {}).get("execution_status")
                    for cid in sorted(controls)},
                "central_controls": (
                    (data.get("agreement_classification") or {}).get(
                        "central_controls")),
                "outcomes": (
                    (data.get("agreement_classification") or {}).get("outcomes")),
                "all_central_agree": (
                    (data.get("agreement_classification") or {}).get(
                        "all_central_agree")),
                "supported_attributions": (
                    (data.get("agreement_classification") or {}).get(
                        "supported_attributions")),
                "hrl_superiority_claimed": (
                    (data.get("agreement_classification") or {}).get(
                        "hrl_superiority_claimed")),
            }
        else:
            known["comparison_ABDEF_v1"] = {"error": error}
    counterfactual = base_runs / "counterfactual-D-v1.json"
    if counterfactual.is_file():
        try:
            known["counterfactual_D_v1"] = audit_counterfactual(counterfactual)
        except Exception as exc:
            known["counterfactual_D_v1"] = {
                "error": f"{type(exc).__name__}: {exc}"}
    for name in ("dev-justification-D-v2.jsonl", "dev-justification-C-v1.jsonl",
                 "dev-justification-D-v1.jsonl"):
        path = base_runs / name
        if path.is_file():
            try:
                known[name] = _summarize_jsonl(path)
            except Exception as exc:
                known[name] = {"error": f"{type(exc).__name__}: {exc}"}
    for name in ("state-D-v2.json", "state-C-v1.json", "state-D-v1.json"):
        path = base_runs / name
        if path.is_file():
            known[name] = _check_state_bundle(path)
    for name in ("decision_provenance-D-v2.json",
                 "decision_provenance-C-v1.json",
                 "decision_provenance-D-v1.json"):
        path = base_runs / name
        if path.is_file():
            known[name] = _check_provenance_bundle(path)
    return {
        "base_runs": str(base_runs.resolve()),
        "artifact_hashes": artifacts,
        "known_result_summaries": known,
    }


def _summarize_r2_runs(r2_runs):
    r2_runs = Path(r2_runs)
    stage_runs = []
    latest_by_stage = {}
    if r2_runs.is_dir():
        for run_dir in sorted([p for p in r2_runs.iterdir() if p.is_dir()]):
            summary_path = run_dir / "stage_result.json"
            if not summary_path.is_file():
                continue
            data, error = _safe_read_json(summary_path)
            item = {
                "run_dir": str(run_dir.resolve()),
                "stage_result": str(summary_path.resolve()),
                "stage_result_sha256": sha256_file(summary_path),
                "error": error,
            }
            if data is not None:
                item.update({
                    "stage": data.get("stage"),
                    "status": data.get("status"),
                    "started_utc": data.get("started_utc"),
                    "finished_utc": data.get("finished_utc"),
                    "checks": data.get("checks"),
                    "artifact_paths": data.get("artifact_paths"),
                    "error": data.get("error"),
                })
                stage = data.get("stage")
                if stage is not None:
                    existing = latest_by_stage.get(str(stage))
                    if existing is None or str(data.get("started_utc") or "") >= str(
                            existing.get("started_utc") or ""):
                        latest_by_stage[str(stage)] = item
            stage_runs.append(item)
    return {
        "r2_runs": str(r2_runs.resolve()),
        "stage_runs": stage_runs,
        "latest_by_stage": latest_by_stage,
    }


def _validation_matrix_summary():
    path = R2_ROOT / "VALIDATION_MATRIX.json"
    if not path.is_file():
        return None
    try:
        data = read_json(path)
        rows = data.get("criteria") or []
        return {
            "path": str(path.resolve()),
            "sha256": sha256_file(path),
            "criteria_count": len(rows),
            "criteria_ids": [r.get("criterion_id") for r in rows],
            "status_counts": {
                status: sum(1 for r in rows if r.get("status") == status)
                for status in sorted({r.get("status") for r in rows})
            },
            "independent_evaluation": data.get("independent_evaluation"),
            "cognitive_capability_promotion": data.get(
                "cognitive_capability_promotion"),
        }
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def collect_results(base_runs, r2_runs, output_dir=None):
    existing = _summarize_existing_runs(base_runs)
    new_runs = _summarize_r2_runs(r2_runs)
    latest = new_runs.get("latest_by_stage") or {}
    stage_status = {
        str(stage): {
            "present": str(stage) in latest,
            "status": (latest.get(str(stage)) or {}).get("status"),
            "run_dir": (latest.get(str(stage)) or {}).get("run_dir"),
        } for stage in range(1, 7)
    }
    if output_dir is None:
        out_dir = create_unique_dir(Path(r2_runs) / "consolidated", "consolidated")
    else:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
    # Producing this consolidated report is Stage 6 itself.
    stage_status["6"] = {
        "present": True,
        "status": "COMPLETED",
        "run_dir": str(out_dir.resolve()),
    }
    remaining = []
    blockers = []
    for stage, label in (
        ("1", "fast functional validation (B regression + R1 corrected tests + R2 static tests)"),
        ("2", "complete A-F matched comparison including control C"),
        ("3", "F7 HRL intervention with frozen checkpoints"),
        ("4", "F1-F10 counterfactual gap audit"),
        ("5", "fresh-process persistence, historical retrieval and mode-D non-interference"),
        ("6", "consolidated validation report"),
    ):
        item = stage_status[stage]
        if not item["present"]:
            remaining.append({"stage": int(stage), "requirement": label,
                              "reason": "stage not run yet"})
        elif item["status"] not in ("PASS", "PASS_AUDIT", "COMPLETED"):
            blockers.append({
                "stage": int(stage), "requirement": label,
                "status": item["status"], "run_dir": item["run_dir"],
            })
    existing_supported = []
    known = existing.get("known_result_summaries") or {}
    cf = (known.get("counterfactual_D_v1") or {}).get(
        "gap_analysis") or {}
    existing_supported.extend(
        cf.get("existing_supported_fidelity_checks") or [])
    existing_supported.extend(
        cf.get("existing_completed_isolated_interventions") or [])
    report = {
        "report_version": "NEXUS-173-C-R2",
        "generated_utc": utc_stamp(),
        "status_fields": {
            "static_review_status": "COMPLETE_FOR_REVIEW",
            "validation_infrastructure_completeness": "COMPLETE_FOR_REVIEW",
            "existing_supported_experimental_results": existing_supported,
            "new_runtime_validation_by_r2_author": "NOT_RUN",
            "owner_stage_results_present": any(
                v["present"] for v in stage_status.values()),
            "experimental_pass": "NOT_CLAIMED",
            "cognitive_capability_promotion": "NONE",
            "independent_evaluation": "PENDING",
        },
        "existing_results": existing,
        "r2_stage_runs": new_runs,
        "validation_stage_status": stage_status,
        "remaining_validation_requirements": remaining,
        "blockers": blockers,
        "acceptance_matrix_summary": _validation_matrix_summary(),
        "notes": [
            "Existing NEXUS-173-C artifacts are collected read-only and hashed; they are not modified.",
            "Consolidation does not promote capability or claim experimental PASS.",
            "Independent evaluation remains pending; sealed examination/gold material is not included.",
        ],
    }
    json_path = out_dir / "CONSOLIDATED_VALIDATION_REPORT.json"
    md_path = out_dir / "CONSOLIDATED_VALIDATION_REPORT.md"
    write_json_exclusive(json_path, report)
    lines = [
        "# NEXUS-173-C-R2 — Consolidated Validation Report",
        "",
        f"Generated UTC: `{report['generated_utc']}`",
        "",
        "## Status fields",
        "",
    ]
    for key, value in report["status_fields"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend([
        "",
        "## Existing supported results",
        "",
    ])
    if existing_supported:
        for item in existing_supported:
            lines.append(f"- `{item}`")
    else:
        lines.append("- None detected in existing artifacts.")
    lines.extend([
        "",
        "## Validation stage status",
        "",
        "| Stage | Present | Status | Run directory |",
        "|---|---|---|---|",
    ])
    for stage in ("1", "2", "3", "4", "5", "6"):
        item = stage_status[stage]
        lines.append(
            f"| {stage} | {item['present']} | {item['status']} | "
            f"`{item['run_dir']}` |")
    lines.extend([
        "",
        "## Remaining validation requirements",
        "",
    ])
    if remaining:
        for item in remaining:
            lines.append(
                f"- Stage {item['stage']}: {item['requirement']} — "
                f"{item['reason']}")
    else:
        lines.append("- All stages have at least one recorded run; inspect statuses above.")
    lines.extend([
        "",
        "## Blockers / failed stages",
        "",
    ])
    if blockers:
        for item in blockers:
            lines.append(
                f"- Stage {item['stage']}: {item['status']} — {item['requirement']}")
    else:
        lines.append("- No failed/blocked stage detected.")
    lines.extend([
        "",
        "## Non-claims",
        "",
        "- The author did not run Python, tests, inference, checkpoint loading or experiments for R2.",
        "- `experimental_pass` remains `NOT_CLAIMED`; `independent_evaluation` remains `PENDING`; `cognitive_capability_promotion` remains `NONE`.",
        "- Sealed examination material and evaluator gold are not included.",
    ])
    write_text_exclusive(md_path, "\n".join(lines))
    return report, json_path, md_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-runs", type=Path,
                        default=c_root() / "runs")
    parser.add_argument("--r2-runs", type=Path, default=R2_ROOT / "runs")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        report, json_path, md_path = collect_results(
            args.base_runs, args.r2_runs, output_dir=args.output_dir)
        print(json_path)
        print(md_path)
        return 0
    except Exception as exc:
        print(f"consolidation failed: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
