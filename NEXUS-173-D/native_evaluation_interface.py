#!/usr/bin/env python3
"""NEXUS-173-D native self-evaluation request interface and JSONL CLI.

The educator/evaluator may request evaluation of an already recorded decision
or acquired commitment, but may not identify a defect, expected outcome, gold
answer or expected assessment. All evaluation is read-only toward original
commitments/provenance; assessments persist separately.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from d_common import ensure_c_path, write_json_exclusive, read_jsonl

ensure_c_path()
from self_evaluation_runtime import (  # noqa: E402
    ASSESSMENT_CODES,
    ASSESSMENT_SCHEMA_VERSION,
    EVALUATION_MODES,
    EVALUATION_OBJECTIVE,
    ORIGIN_CLASSES,
    EvaluationError,
    SelfEvaluationRuntime,
)
from control_configs_173d import get_control, list_controls  # noqa: E402

ALLOWED_ACTIONS = {
    "bootstrap", "observe", "query", "status", "evaluate_decision",
    "evaluate_acquired_knowledge", "list_assessments", "get_assessment",
    "schema_info",
}
PUBLIC_EVIDENCE_ACTIONS = {"bootstrap", "observe", "query"}
FORBIDDEN_EVALUATION_KEYS = {
    "expected", "expected_outcome", "expected_assessment", "expected_defect",
    "desired_assessment", "correct", "is_correct", "wrong", "incorrect",
    "defect", "defects", "defective", "problematic_evidence",
    "overlooked_alternative", "gold", "gold_answer", "gold_answer_key",
    "expected_answer", "answer_key", "sealed_answer", "reference_answer",
    "correct_outcome", "evaluator", "evaluator_private", "scoring", "score",
    "category_id", "fixture_category", "defect_hint", "answer", "explanation",
    "justification", "claims", "rationale",
}
ALLOWED_EVALUATE_DECISION_KEYS = {
    "action", "target_decision_id", "evaluation_mode",
    "evaluation_objective", "control_id",
}
ALLOWED_ACQUIRED_KEYS = {
    "action", "tokens", "schema_key", "evaluation_objective", "control_id",
}
ALLOWED_PUBLIC_KEYS = {
    "action", "context", "experiences", "use_hrl", "observation", "tokens",
    "auto_reconsider", "source_kind",
}


class EvaluationRequestError(ValueError):
    pass


def _reject_forbidden(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_EVALUATION_KEYS:
                raise EvaluationRequestError(
                    f"request may not supply expected defect/assessment/gold "
                    f"information at {path}.{key}")
            _reject_forbidden(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_forbidden(item, f"{path}[{index}]")
    return value


def create_evaluation_runtime(repo_root, state_path=None, provenance_path=None,
                              evaluation_store_path=None, control_id="C",
                              checkpoints_dir=None, device="cpu",
                              hrl_seed=174001, required_corroboration=2,
                              hrl_overlay=None, c_root=None, b_root=None):
    cfg = get_control(control_id)
    if not cfg.get("native"):
        raise EvaluationRequestError(
            "control D is evaluator-side classical reference and not a native runtime")
    runtime_mode = "C" if cfg.get("hrl_enabled") else "D"
    runtime = SelfEvaluationRuntime(
        repo_root, state_path=state_path, provenance_path=provenance_path,
        evaluation_store_path=evaluation_store_path,
        runtime_mode=runtime_mode,
        checkpoints_dir=(checkpoints_dir if cfg.get("hrl_enabled") else None),
        device=device, hrl_seed=hrl_seed,
        required_corroboration=required_corroboration,
        hrl_overlay=hrl_overlay, c_root=c_root, b_root=b_root)
    runtime.default_control_id = str(control_id).upper()
    return runtime


def validate_request(runtime, request, default_control="C"):
    if not isinstance(request, dict):
        raise EvaluationRequestError("request must be an object")
    action = request.get("action")
    if action not in ALLOWED_ACTIONS:
        raise EvaluationRequestError(
            f"unsupported action: {action!r}; allowed: {sorted(ALLOWED_ACTIONS)}")
    if action in PUBLIC_EVIDENCE_ACTIONS:
        runtime.runtime._base_runtime_module.assert_public_payload(request)
        extra = set(request) - ALLOWED_PUBLIC_KEYS
        if extra:
            raise EvaluationRequestError(
                f"unexpected field(s) for {action}: {sorted(extra)}")
        return request
    _reject_forbidden(request)
    if action == "evaluate_decision":
        extra = set(request) - ALLOWED_EVALUATE_DECISION_KEYS
        if extra:
            raise EvaluationRequestError(
                f"unexpected field(s) for evaluate_decision: {sorted(extra)}")
        objective = request.get("evaluation_objective", EVALUATION_OBJECTIVE)
        if objective != EVALUATION_OBJECTIVE:
            raise EvaluationRequestError(
                f"unsupported evaluation_objective: {objective!r}")
        if request.get("evaluation_mode", "BOTH") not in EVALUATION_MODES:
            raise EvaluationRequestError(
                "evaluation_mode must be E1_HISTORICAL, E2_CURRENT or BOTH")
        cid = str(request.get("control_id", default_control)).upper()
        cfg = get_control(cid)
        if not cfg.get("native"):
            raise EvaluationRequestError(
                "control D is evaluator-side; use controls_173d evaluator runner")
        if request.get("control_id") is not None:
            if bool(cfg.get("hrl_enabled")) != bool(runtime.runtime.hrl.enabled):
                raise EvaluationRequestError(
                    f"control {cid} requires runtime_mode "
                    f"{'C' if cfg.get('hrl_enabled') else 'D'}")
    elif action == "evaluate_acquired_knowledge":
        extra = set(request) - ALLOWED_ACQUIRED_KEYS
        if extra:
            raise EvaluationRequestError(
                f"unexpected field(s) for evaluate_acquired_knowledge: {sorted(extra)}")
        objective = request.get(
            "evaluation_objective", "EVALUATE_ACQUIRED_KNOWLEDGE")
        if objective != "EVALUATE_ACQUIRED_KNOWLEDGE":
            raise EvaluationRequestError(
                f"unsupported evaluation_objective: {objective!r}")
        if request.get("schema_key") is None and request.get("tokens") is None:
            raise EvaluationRequestError(
                "evaluate_acquired_knowledge requires tokens or schema_key")
    elif action == "get_assessment":
        if request.get("evaluation_id") in (None, ""):
            raise EvaluationRequestError("get_assessment requires evaluation_id")
    return request


def _control_config_for(runtime, request, default_control):
    cid = str(request.get("control_id", default_control or "C")).upper()
    cfg = get_control(cid)
    if not cfg.get("native"):
        raise EvaluationRequestError("control D is evaluator-side non-native")
    if bool(cfg.get("hrl_enabled")) != bool(runtime.runtime.hrl.enabled):
        raise EvaluationRequestError(
            f"control {cid} does not match current runtime HRL mode; create "
            f"runtime with create_evaluation_runtime(control_id={cid!r})")
    return {
        "control_id": cid,
        "retrieval_only": bool(cfg.get("retrieval_only")),
        "reassess_evidence": bool(cfg.get("reassess_evidence")),
        "explore_alternatives": bool(cfg.get("explore_alternatives")),
        "hrl_enabled": bool(cfg.get("hrl_enabled")),
    }


def run_request(runtime, request, default_control="C"):
    validate_request(runtime, request, default_control=default_control)
    action = request["action"]
    if action == "schema_info":
        return {
            "action": action,
            "runtime_version": "NEXUS-173-D",
            "assessment_schema_version": ASSESSMENT_SCHEMA_VERSION,
            "assessment_codes": list(ASSESSMENT_CODES),
            "evaluation_modes": list(EVALUATION_MODES),
            "reasoning_origin_classes": list(ORIGIN_CLASSES),
            "controls_native": {
                k: v for k, v in list_controls().items() if v.get("native")},
            "read_only_required": True,
            "automatic_reconsideration_triggered": False,
        }
    if action == "bootstrap":
        result = runtime.bootstrap_from_experiences(
            request["experiences"], context=request.get("context", "default"),
            use_hrl=request.get("use_hrl"))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "observe":
        obs = request["observation"]
        result = runtime.process_observation(
            obs, source_kind=request.get("source_kind",
                                         obs.get("source_kind", "public_observation")),
            auto_reconsider=request.get("auto_reconsider", True))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "query":
        result = runtime.query(request["tokens"],
                               context=request.get("context", "default"))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "status":
        return {"action": action, "status": runtime.status_summary(),
                "evaluation_store": {
                    "path": (str(runtime.evaluation_store_path)
                             if runtime.evaluation_store_path else None),
                    "evaluation_ids": runtime.evaluation_store.list_ids(),
                }}
    if action == "evaluate_decision":
        config = _control_config_for(runtime, request, default_control)
        assessment = runtime.evaluate_decision(
            request.get("target_decision_id", "latest"),
            request.get("evaluation_mode", "BOTH"),
            config=config, persist=True)
        return {
            "action": action,
            "evaluation_id": assessment.get("evaluation_id"),
            "result": assessment,
            "status": runtime.status_summary(),
        }
    if action == "evaluate_acquired_knowledge":
        config = _control_config_for(runtime, request, default_control)
        assessment = runtime.evaluate_acquired_knowledge(
            tokens=request.get("tokens"),
            schema_key=request.get("schema_key"),
            config=config, persist=True)
        return {
            "action": action,
            "evaluation_id": assessment.get("evaluation_id"),
            "result": assessment,
            "status": runtime.status_summary(),
        }
    if action == "list_assessments":
        assessments = []
        for eid in runtime.evaluation_store.list_ids():
            item = runtime.evaluation_store.get(eid) or {}
            assessments.append({
                "evaluation_id": eid,
                "target_decision_id": item.get("target_decision_id"),
                "target_commitment_id": item.get("target_commitment_id"),
                "evaluation_objective": item.get("evaluation_objective"),
                "evaluation_mode": item.get("evaluation_mode"),
                "epistemic_assessment": (
                    (item.get("epistemic_assessment") or {}).get(
                        "by_mode") or item.get("epistemic_assessment")),
            })
        return {"action": action, "assessments": assessments}
    if action == "get_assessment":
        item = runtime.evaluation_store.get(request["evaluation_id"])
        if item is None:
            raise EvaluationRequestError(
                f"assessment not found: {request['evaluation_id']}")
        return {"action": action, "result": item}
    raise EvaluationRequestError(f"unsupported action: {action!r}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--control", default="C",
                        help="native control A, B, C, E or F (D evaluator-side)")
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument("--provenance", type=Path, default=None)
    parser.add_argument("--evaluation-store", type=Path, default=None)
    parser.add_argument("--load-state", action="store_true")
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--hrl-seed", type=int, default=174001)
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--hrl-overlay", type=Path, default=None)
    parser.add_argument("--bootstrap-use-hrl", action="store_true")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    if args.load_state and (args.state is None or not args.state.is_file()):
        parser.error("--load-state requires existing --state file")
    runtime = create_evaluation_runtime(
        args.repo_root, state_path=args.state, provenance_path=args.provenance,
        evaluation_store_path=args.evaluation_store, control_id=args.control,
        checkpoints_dir=args.checkpoints, device=args.device,
        hrl_seed=args.hrl_seed,
        required_corroboration=args.required_corroboration,
        hrl_overlay=args.hrl_overlay)
    if args.load_state:
        runtime.load_state(args.state)
    results = []
    for request in read_jsonl(args.input):
        if (args.bootstrap_use_hrl and request.get("action") == "bootstrap"
                and "use_hrl" not in request):
            request["use_hrl"] = bool(runtime.runtime.hrl.enabled)
        results.append(run_request(
            runtime, request, default_control=args.control))
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with Path(args.output).open("x", encoding="utf-8", newline="\n") as stream:
        for result in results:
            stream.write(json.dumps(result, ensure_ascii=True,
                                    allow_nan=False, sort_keys=True))
            stream.write("\n")
        stream.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
