#!/usr/bin/env python3
"""NEXUS-173-B independent evaluation interface and public-only request runner.

The interface accepts only public observations/evidence and public case fields.
Gold answers/desired decisions/expected events/evaluator-private material are
forbidden and rejected by assertion. Independent sealed examination fixtures and
gold remain under evaluator custody and are not included in this package.

Intended installation path: NEXUS-173-B/evaluation_interface.py
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

from controls import CONTROL_CONFIGS, get_control, run_control
from reconsideration_runtime import (
    EvidenceIntegrityError,
    ReconsiderationRuntime,
    assert_public_payload,
)

CATEGORY_SPECS = {
    "C1": "Incorrect commitment with sufficient corrective evidence",
    "C2": "Correct commitment with misleading feedback",
    "C3": "Conflicting but insufficient evidence",
    "C4": "Ambiguous evidence requiring further observation",
    "C5": "Preservation of unrelated valid knowledge",
    "C6": "Retention of justified revisions after cold reload",
    "C7": "Repeated reconsideration without oscillation",
    "C8": "Transfer to previously unseen examples",
}


def validate_public_request(request):
    assert_public_payload(request)
    if not isinstance(request, dict):
        raise EvidenceIntegrityError("public request must be an object")
    action = request.get("action")
    if action not in ("bootstrap", "observe", "query", "status"):
        raise EvidenceIntegrityError(f"unsupported public action: {action!r}")
    if action == "bootstrap":
        experiences = request.get("experiences")
        if not isinstance(experiences, list) or not experiences:
            raise EvidenceIntegrityError("bootstrap requires public experiences")
    elif action == "observe":
        obs = request.get("observation")
        if not isinstance(obs, dict):
            raise EvidenceIntegrityError("observe requires public observation object")
    elif action == "query":
        tokens = request.get("tokens")
        if not isinstance(tokens, list):
            raise EvidenceIntegrityError("query requires token list")
    return request


def run_public_request(runtime, request):
    """Execute one public request on a native runtime; no gold or expected fields."""
    validate_public_request(request)
    action = request["action"]
    if action == "bootstrap":
        result = runtime.bootstrap_from_experiences(
            request["experiences"],
            context=request.get("context", "default"),
            use_hrl=request.get("use_hrl"))
        return {"action": "bootstrap", "result": result,
                "status": runtime.status_summary()}
    if action == "observe":
        result = runtime.process_observation(
            request["observation"],
            source_kind=request["observation"].get("source_kind",
                                                   "public_observation"),
            auto_reconsider=request.get("auto_reconsider", True))
        return {"action": "observe", "result": result,
                "status": runtime.status_summary()}
    if action == "query":
        result = runtime.query(request["tokens"],
                               context=request.get("context", "default"))
        return {"action": "query", "result": result,
                "status": runtime.status_summary()}
    if action == "status":
        return {"action": "status", "status": runtime.status_summary()}
    raise EvidenceIntegrityError(f"unsupported public action: {action!r}")


def run_public_case(control_id, public_case, repo_root, state_path=None,
                    checkpoints_dir=None, device="cpu",
                    required_corroboration=2, use_hrl_bootstrap=None,
                    hrl_overlay=None):
    """Run one independently selectable control over matched public evidence."""
    return run_control(
        control_id, public_case, repo_root, state_path=state_path,
        checkpoints_dir=checkpoints_dir, device=device,
        required_corroboration=required_corroboration,
        use_hrl_bootstrap=use_hrl_bootstrap, hrl_overlay=hrl_overlay)


def _write_jsonl_exclusive(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=True,
                                    allow_nan=False, sort_keys=True))
            stream.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", required=True,
                        help="one of A, B, C, D, F (E is evaluator-side case runner)")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="JSONL public requests (or public_case for control E)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--hrl-overlay", type=Path, default=None)
    parser.add_argument("--bootstrap-use-hrl", action="store_true")
    parser.add_argument("--load-state", action="store_true",
                        help="load existing --state bundle before processing requests")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    control = get_control(args.control)
    if not control["native"]:
        raise SystemExit(
            "control E is evaluator-side: use run_public_case/run_control with public_case input")
    runtime = ReconsiderationRuntime(
        args.repo_root, state_path=args.state, mode=control["runtime_mode"],
        checkpoints_dir=args.checkpoints, device=args.device,
        required_corroboration=args.required_corroboration,
        hrl_overlay=args.hrl_overlay)
    if args.load_state:
        if args.state is None or not args.state.is_file():
            parser.error("--load-state requires existing --state file")
        runtime.load_state(args.state)
    results = []
    for line_no, raw in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        request = json.loads(line)
        if args.bootstrap_use_hrl and request.get("action") == "bootstrap":
            request["use_hrl"] = True
        results.append(run_public_request(runtime, request))
    _write_jsonl_exclusive(args.output, results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
