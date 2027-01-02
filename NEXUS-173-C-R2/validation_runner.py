#!/usr/bin/env python3
"""NEXUS-173-C-R2 staged owner validation runner.

Executes one explicitly selected validation stage at a time via subprocesses,
writes fresh exclusive logs/results into a unique stage run directory, and never
modifies NEXUS-173-B, NEXUS-173-C, NEXUS-173-C-R1, existing runs or the active
repository. The author did not execute this runner.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from r2_common import (
    DEFAULT_CHECKPOINTS,
    DEFAULT_REPO_ROOT,
    R2_ROOT,
    b_root,
    c_root,
    create_unique_dir,
    r1_root,
    read_json,
    sha256_file,
    utc_stamp,
    write_json_exclusive,
    write_text_exclusive,
)


def _tail(text, limit=2000):
    text = text or ""
    return text if len(text) <= limit else text[-limit:]


def _run_command(run_dir, label, command, timeout=1800, cwd=None):
    started = time.perf_counter()
    record = {
        "label": label,
        "command": [str(x) for x in command],
        "cwd": str(cwd) if cwd else None,
    }
    try:
        proc = subprocess.run(
            [str(x) for x in command], cwd=str(cwd) if cwd else None,
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout)
        record.update({
            "returncode": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
        })
    except Exception as exc:
        record.update({
            "returncode": None,
            "stdout": "",
            "stderr": "",
            "exception": f"{type(exc).__name__}: {exc}",
        })
    record["duration_seconds"] = round(time.perf_counter() - started, 6)
    log_path = run_dir / f"{label}.log"
    log_text = (
        f"command: {record['command']}\n"
        f"returncode: {record.get('returncode')}\n"
        f"exception: {record.get('exception')}\n"
        f"duration_seconds: {record.get('duration_seconds')}\n"
        f"--- stdout ---\n{record.get('stdout', '')}\n"
        f"--- stderr ---\n{record.get('stderr', '')}\n")
    write_text_exclusive(log_path, log_text)
    record["log_path"] = str(log_path)
    record["stdout_tail"] = _tail(record.get("stdout", ""), 1200)
    record["stderr_tail"] = _tail(record.get("stderr", ""), 1200)
    record.pop("stdout", None)
    record.pop("stderr", None)
    return record


def _stage1(run_dir, args):
    commands = []
    commands.append(("b_regression", _run_command(
        run_dir, "b_regression",
        [sys.executable, "-u", "-B", str(b_root() / "test_dev.py")],
        timeout=900, cwd=args.repo_root)))
    commands.append(("r1_corrected", _run_command(
        run_dir, "r1_corrected",
        [sys.executable, "-u", "-B", str(r1_root() / "test_dev_r1.py")],
        timeout=900, cwd=args.repo_root)))
    commands.append(("r2_static", _run_command(
        run_dir, "r2_static",
        [sys.executable, "-u", "-B", str(R2_ROOT / "test_dev_r2.py")],
        timeout=900, cwd=args.repo_root)))
    checks = {
        label: {
            "returncode": result.get("returncode"),
            "passed": result.get("returncode") == 0,
            "log_path": result.get("log_path"),
            "duration_seconds": result.get("duration_seconds"),
        } for label, result in commands
    }
    passed = all(item["passed"] for item in checks.values())
    return {
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "commands": [r for _, r in commands],
        "artifacts": [r.get("log_path") for _, r in commands],
    }


def _stage2(run_dir, args):
    comparison_path = run_dir / "comparison-ABCDEF.json"
    analysis_path = run_dir / "decision_agreement_analysis.json"
    cmd_compare = [
        sys.executable, "-u", "-B", str(c_root() / "decision_comparison.py"),
        "--repo-root", str(args.repo_root),
        "--input", str(args.fixtures / "dev_public_case.json"),
        "--controls", "A,B,C,D,E,F",
        "--checkpoints", str(args.checkpoints),
        "--device", str(args.device),
        "--bootstrap-use-hrl",
        "--output", str(comparison_path),
    ]
    compare_run = _run_command(
        run_dir, "comparison_ABCDEF", cmd_compare, timeout=1800,
        cwd=args.repo_root)
    checks = {
        "comparison_returncode_zero": compare_run.get("returncode") == 0,
        "comparison_output_exists": comparison_path.is_file(),
        "comparison_parsed": False,
    }
    comparison_summary = {}
    if comparison_path.is_file():
        try:
            data = read_json(comparison_path)
            checks["comparison_parsed"] = True
            controls = data.get("controls") or {}
            comparison_summary = {
                "present_controls": sorted(controls.keys()),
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
            }
            checks["all_six_controls_present"] = all(
                cid in controls for cid in ("A", "B", "C", "D", "E", "F"))
            checks["control_C_completed"] = (
                (controls.get("C") or {}).get("execution_status") == "COMPLETED")
            checks["all_native_controls_completed"] = all(
                (controls.get(cid) or {}).get("execution_status") == "COMPLETED"
                for cid in ("A", "B", "C", "D", "E", "F"))
        except Exception as exc:
            checks["comparison_parse_error"] = f"{type(exc).__name__}: {exc}"
    analysis_run = None
    if comparison_path.is_file():
        cmd_analyze = [
            sys.executable, "-u", "-B", str(R2_ROOT / "agreement_analysis.py"),
            "--comparison", str(comparison_path),
            "--public-case", str(args.fixtures / "dev_public_case.json"),
            "--repo-root", str(args.repo_root),
            "--output", str(analysis_path),
        ]
        analysis_run = _run_command(
            run_dir, "decision_agreement_analysis", cmd_analyze,
            timeout=900, cwd=args.repo_root)
        checks["analysis_returncode_zero"] = (
            analysis_run.get("returncode") == 0)
        checks["analysis_output_exists"] = analysis_path.is_file()
    else:
        checks["analysis_returncode_zero"] = False
        checks["analysis_output_exists"] = False
    passed = all(bool(v) for v in checks.values())
    status = "PASS" if passed else "FAIL"
    return {
        "status": status,
        "checks": checks,
        "comparison_summary": comparison_summary,
        "commands": [r for r in (compare_run, analysis_run) if r],
        "artifacts": [str(comparison_path), str(analysis_path)],
    }


def _stage3(run_dir, args):
    result_path = run_dir / "hrl_f7_result.json"
    cmd = [
        sys.executable, "-u", "-B",
        str(R2_ROOT / "hrl_intervention_runner.py"),
        "--repo-root", str(args.repo_root),
        "--input", str(args.fixtures / "dev_public_case.json"),
        "--checkpoints", str(args.checkpoints),
        "--device", str(args.device),
        "--output", str(result_path),
    ]
    run = _run_command(run_dir, "hrl_f7_intervention", cmd, timeout=1800,
                       cwd=args.repo_root)
    checks = {
        "runner_returncode_zero": run.get("returncode") == 0,
        "result_exists": result_path.is_file(),
    }
    summary = {}
    if result_path.is_file():
        try:
            data = read_json(result_path)
            summary = {
                "execution_status": data.get("execution_status"),
                "error": data.get("error"),
                "contribution_assessment": data.get("contribution_assessment"),
                "isolation": data.get("isolation"),
                "experimental_pass": data.get("experimental_pass"),
            }
            checks["execution_status_completed"] = (
                data.get("execution_status") == "COMPLETED")
            checks["hrl_available"] = bool(
                (data.get("contribution_assessment") or {}).get(
                    "hrl_available"))
            checks["original_history_mutated_false"] = (
                (data.get("isolation") or {}).get(
                    "original_history_mutated") is False)
            checks["no_hrl_superiority_claim"] = (
                data.get("hrl_superiority_claimed") is False)
            checks["difference_not_required"] = (
                data.get("difference_required_for_success") is False)
        except Exception as exc:
            checks["parse_error"] = f"{type(exc).__name__}: {exc}"
    if checks.get("execution_status_completed") and checks.get("hrl_available"):
        status = "PASS"
    elif summary.get("execution_status") == "HRL_UNAVAILABLE":
        status = "BLOCKED"
    else:
        status = "FAIL"
    return {
        "status": status,
        "checks": checks,
        "hrl_summary": summary,
        "commands": [run],
        "artifacts": [str(result_path)],
    }


def _stage4(run_dir, args):
    source = args.base_runs / "counterfactual-D-v1.json"
    output = run_dir / "counterfactual_audit.json"
    cmd = [
        sys.executable, "-u", "-B", str(R2_ROOT / "counterfactual_audit.py"),
        "--source", str(source),
        "--output", str(output),
    ]
    run = _run_command(run_dir, "counterfactual_audit", cmd, timeout=300,
                       cwd=args.repo_root)
    checks = {
        "runner_returncode_zero": run.get("returncode") == 0,
        "source_exists": source.is_file(),
        "output_exists": output.is_file(),
    }
    if output.is_file():
        try:
            data = read_json(output)
            checks["audit_completed"] = (
                data.get("audit_status") == "AUDIT_COMPLETED")
            checks["source_unchanged"] = data.get("source_unchanged") is True
            checks["existing_integrity_flags_true"] = bool(
                data.get("original_provenance_unchanged") is True
                and data.get("original_runtime_cognitive_state_unchanged") is True)
        except Exception as exc:
            checks["parse_error"] = f"{type(exc).__name__}: {exc}"
    status = "PASS_AUDIT" if (
        checks.get("runner_returncode_zero") and checks.get("output_exists")
        and checks.get("audit_completed") and checks.get("source_unchanged")
        and checks.get("existing_integrity_flags_true")) else "FAIL"
    return {
        "status": status,
        "checks": checks,
        "commands": [run],
        "artifacts": [str(output)],
    }


def _stage5(run_dir, args):
    output = run_dir / "persistence_regression.json"
    state_d = args.base_runs / "state-D-v2.json"
    prov_d = args.base_runs / "decision_provenance-D-v2.json"
    state_c = args.base_runs / "state-C-v1.json"
    prov_c = args.base_runs / "decision_provenance-C-v1.json"
    cmd = [
        sys.executable, "-u", "-B",
        str(R2_ROOT / "persistence_regression.py"),
        "--repo-root", str(args.repo_root),
        "--public-case", str(args.fixtures / "dev_public_case.json"),
        "--state-d", str(state_d),
        "--prov-d", str(prov_d),
        "--state-c", str(state_c),
        "--prov-c", str(prov_c),
        "--output", str(output),
    ]
    run = _run_command(run_dir, "persistence_regression", cmd, timeout=900,
                       cwd=args.repo_root)
    checks = {
        "runner_returncode_zero": run.get("returncode") == 0,
        "inputs_exist": all(p.is_file() for p in (
            state_d, prov_d, state_c, prov_c)),
        "output_exists": output.is_file(),
        "output_parsed": False,
    }
    if output.is_file():
        try:
            data = read_json(output)
            checks["output_parsed"] = True
            checks["persistence_status_pass"] = data.get("status") == "PASS"
            reload_d = (data.get("checks") or {}).get(
                "historical_D_reload") or {}
            reload_c = (data.get("checks") or {}).get(
                "historical_C_reload") or {}
            non_interference = (data.get("checks") or {}).get(
                "non_interference_mode_D") or {}
            checks["historical_D_reload_pass"] = reload_d.get("status") == "PASS"
            checks["historical_C_reload_pass"] = reload_c.get("status") == "PASS"
            checks["non_interference_mode_D_pass"] = (
                non_interference.get("status") == "PASS")
        except Exception as exc:
            checks["parse_error"] = f"{type(exc).__name__}: {exc}"
    status = "PASS" if all(bool(v) for v in checks.values()) else "FAIL"
    return {
        "status": status,
        "checks": checks,
        "commands": [run],
        "artifacts": [str(output)],
    }


def _stage6(run_dir, args):
    cmd = [
        sys.executable, "-u", "-B", str(R2_ROOT / "consolidate_results.py"),
        "--base-runs", str(args.base_runs),
        "--r2-runs", str(args.runs_root),
        "--output-dir", str(run_dir),
    ]
    run = _run_command(run_dir, "consolidate_results", cmd, timeout=600,
                       cwd=args.repo_root)
    json_report = run_dir / "CONSOLIDATED_VALIDATION_REPORT.json"
    md_report = run_dir / "CONSOLIDATED_VALIDATION_REPORT.md"
    checks = {
        "runner_returncode_zero": run.get("returncode") == 0,
        "json_report_exists": json_report.is_file(),
        "md_report_exists": md_report.is_file(),
    }
    status = "PASS" if all(
        bool(v) for k, v in checks.items() if not k.endswith("parse_error")) else "FAIL"
    return {
        "status": status,
        "checks": checks,
        "commands": [run],
        "artifacts": [str(json_report), str(md_report)],
    }


STAGES = {
    1: _stage1,
    2: _stage2,
    3: _stage3,
    4: _stage4,
    5: _stage5,
    6: _stage6,
}


def run_stage(stage, args):
    started_utc = utc_stamp()
    started = time.perf_counter()
    run_dir = create_unique_dir(args.runs_root, f"stage{stage}")
    error = None
    try:
        outcome = STAGES[stage](run_dir, args)
    except Exception as exc:
        outcome = {
            "status": "ERROR",
            "checks": {},
            "commands": [],
            "artifacts": [],
        }
        error = f"{type(exc).__name__}: {exc}"
    artifact_hashes = {}
    for artifact in outcome.get("artifacts") or []:
        path = Path(artifact)
        if path.is_file():
            artifact_hashes[str(path)] = sha256_file(path)
    result = {
        "runner_version": "NEXUS-173-C-R2",
        "stage": stage,
        "run_id": run_dir.name,
        "started_utc": started_utc,
        "finished_utc": utc_stamp(),
        "duration_seconds": round(time.perf_counter() - started, 6),
        "status": outcome.get("status"),
        "error": error,
        "interpreter": sys.executable,
        "python_version": sys.version,
        "platform": platform.platform(),
        "environment": {
            "repo_root": str(args.repo_root),
            "base_c_root": str(c_root()),
            "base_b_root": str(b_root()),
            "r1_root": str(r1_root()),
            "checkpoints": str(args.checkpoints),
            "device": args.device,
            "runs_root": str(args.runs_root),
        },
        "checks": outcome.get("checks"),
        "commands": outcome.get("commands"),
        "artifact_paths": outcome.get("artifacts"),
        "artifact_hashes": artifact_hashes,
    }
    if "comparison_summary" in outcome:
        result["comparison_summary"] = outcome["comparison_summary"]
    if "hrl_summary" in outcome:
        result["hrl_summary"] = outcome["hrl_summary"]
    stage_result_path = run_dir / "stage_result.json"
    write_json_exclusive(stage_result_path, result)
    result["stage_result_path"] = str(stage_result_path)
    return run_dir, result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=int, choices=sorted(STAGES), required=True)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument("--checkpoints", type=Path, default=DEFAULT_CHECKPOINTS)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--fixtures", type=Path, default=c_root() / "fixtures")
    parser.add_argument("--base-runs", type=Path, default=c_root() / "runs")
    parser.add_argument("--runs-root", type=Path, default=R2_ROOT / "runs")
    args = parser.parse_args(argv)
    run_dir, result = run_stage(args.stage, args)
    print(json.dumps({
        "stage": args.stage,
        "status": result.get("status"),
        "run_dir": str(run_dir),
        "stage_result": result.get("stage_result_path"),
        "checks": result.get("checks"),
    }, indent=2, sort_keys=True))
    return 0 if result.get("status") in ("PASS", "PASS_AUDIT", "COMPLETED") else 2


if __name__ == "__main__":
    raise SystemExit(main())
