#!/usr/bin/env python3
"""NEXUS-173-B native autonomous epistemic reconsideration runtime (implementation only).

This is a new versioned native integration around the frozen NEXUS-167R12
DiscoveryRuntime/HypothesisGenerator/ObservableVerifier/apply_hypothesis/retract
and the frozen HRL/Frontier selectors/checkpoints. It does not modify the
frozen baseline, M1-R2, historical journals, checkpoints or source files.

Execution is intentionally not performed by the author of this staging copy.
The intended repository-relative installation path is NEXUS-173-B/.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import os
import sys
import tempfile
import time
import uuid
from pathlib import Path

VERSION = "NEXUS-173-B"
STATE_VERSION = "nexus-173b-reconsideration-state/1"
OUTCOMES = ("RETAIN", "RETRACT", "REVISE", "ABSTAIN", "REQUEST_EVIDENCE")
ACTIVE = "ACTIVE"
UNRESOLVED = "UNRESOLVED"
RETRACTED = "RETRACTED"
SUPERSEDED = "SUPERSEDED"
REQUIRED_CORROBORATION_DEFAULT = 2

FORBIDDEN_PUBLIC_KEYS = {
    "gold", "gold_answer", "gold_answer_key", "expected_answer",
    "expected", "expected_event", "expected_outcome", "desired_decision",
    "desired_revision_decision", "gold_hypothesis", "target_role_assignments",
    "evaluator", "evaluator_private", "scoring", "score", "answer_key",
    "sealed_answer", "reference_answer", "correct_outcome",
}
FORBIDDEN_VALUE_SUBSTRINGS = (
    "gold_answer", "desired_decision", "expected_answer", "sealed_exam",
)


class ReconsiderationError(RuntimeError):
    pass


class EvidenceIntegrityError(ReconsiderationError):
    pass


class TransactionError(ReconsiderationError):
    pass


class HRLUnavailableError(ReconsiderationError):
    pass


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_obj(value):
    return sha256_text(canonical_json(value))


def assert_public_payload(value, path="$"):
    """Reject evaluator/gold-like fields from learner-visible public payloads."""
    if isinstance(value, dict):
        for key, item in value.items():
            key_l = str(key).lower()
            if key_l in FORBIDDEN_PUBLIC_KEYS:
                raise EvidenceIntegrityError(
                    f"forbidden public/evaluator field at {path}.{key}")
            assert_public_payload(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            assert_public_payload(item, f"{path}[{index}]")
    elif isinstance(value, str):
        low = value.lower()
        for token in FORBIDDEN_VALUE_SUBSTRINGS:
            if token in low:
                raise EvidenceIntegrityError(
                    f"forbidden evaluator/gold token at {path}")
    return value


def processed_evidence_key(digest, context):
    return f"{digest}:{context}"


def context_key(observation):
    if not isinstance(observation, dict):
        return "default"
    if "context" in observation and observation["context"] is not None:
        ctx = observation["context"]
        if isinstance(ctx, str):
            return ctx.strip() or "default"
        return sha256_obj(ctx)[:24]
    if "context_id" in observation and observation["context_id"]:
        return str(observation["context_id"])
    return "default"


def _load_module_from_path(name, path):
    path = Path(path)
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ReconsiderationError(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_r12_module(repo_root):
    path = Path(repo_root) / "NEXUS-167R12" / "hypothesis_runtime.py"
    if not path.is_file():
        raise ReconsiderationError(f"R12 baseline source missing: {path}")
    return _load_module_from_path("_nexus173b_r12_runtime", path)


def _scan_delta_shape(before, after):
    """Classification helper only for malformed/invalid/ambiguous observations.

    Valid observations are always classified through frozen R12 extract_delta.
    """
    if not isinstance(before, dict) or not isinstance(after, dict):
        return "INVALID", None
    for state in (before, after):
        for entity, row in state.items():
            if not isinstance(row, dict):
                return "INVALID", None
            for obj, qty in row.items():
                if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                    return "INVALID", None
    decreases = []
    increases = []
    for entity in sorted(set(before) | set(after)):
        b_row = before.get(entity) or {}
        a_row = after.get(entity) or {}
        for obj in sorted(set(b_row) | set(a_row)):
            b = b_row.get(obj, 0)
            a = a_row.get(obj, 0)
            if b == a:
                continue
            if b > a:
                decreases.append((entity, obj, b - a))
            else:
                increases.append((entity, obj, a - b))
    if not decreases and not increases:
        return "INSUFFICIENT", None
    if len(decreases) != 1 or len(increases) != 1:
        return "AMBIGUOUS", None
    le, lo, lq = decreases[0]
    ge, go, gq = increases[0]
    if le == ge or lo != go or lq != gq or lq <= 0:
        return "INVALID", None
    return "VALID", None


def structural_evidence_status(r12_mod, observation):
    tokens = observation.get("tokens")
    before = observation.get("before")
    after = observation.get("after")
    if (not isinstance(tokens, list) or not tokens
            or any(not isinstance(t, str) or not t for t in tokens)):
        return {"status": "INVALID", "reason": "invalid_tokens"}
    if not isinstance(before, dict) or not isinstance(after, dict):
        return {"status": "INVALID", "reason": "invalid_inventory"}
    try:
        delta = r12_mod.extract_delta(before, after)
    except Exception as exc:
        return {"status": "INVALID", "reason": f"delta_error:{type(exc).__name__}"}
    if delta is not None:
        return {"status": "VALID", "delta": delta}
    shape, _ = _scan_delta_shape(before, after)
    if shape == "AMBIGUOUS":
        return {"status": "AMBIGUOUS", "reason": "multiple_or_asymmetric_inventory_changes"}
    if shape == "INSUFFICIENT":
        return {"status": "INSUFFICIENT", "reason": "no_single_delta"}
    return {"status": "INVALID", "reason": "inconsistent_inventory_delta"}


def evidence_experience(record):
    return {
        "id": record["evidence_id"],
        "tokens": list(record["tokens"]),
        "before": copy.deepcopy(record["before"]),
        "after": copy.deepcopy(record["after"]),
    }


def schema_to_hypothesis(schema):
    return {
        "length": int(schema["length"]),
        "roles": list(schema.get("roles") or []),
        "role_positions": {str(k): int(v)
                           for k, v in (schema.get("role_positions") or {}).items()},
        "open_positions": [int(p) for p in (schema.get("open_positions") or [])],
        "open_tokens": {str(k): str(v)
                        for k, v in (schema.get("open_tokens") or {}).items()},
    }


def hypothesis_signature(hypothesis):
    return sha256_obj({
        "length": int(hypothesis["length"]),
        "roles": list(hypothesis.get("roles") or []),
        "role_positions": {str(k): int(v)
                           for k, v in (hypothesis.get("role_positions") or {}).items()},
        "open_tokens": {str(k): str(v)
                        for k, v in (hypothesis.get("open_tokens") or {}).items()},
    })


def schema_key(r12_mod, schema):
    return r12_mod.DiscoveryRuntime._schema_key(
        int(schema["length"]), schema.get("open_tokens") or {})


def schema_key_str(r12_mod, schema):
    return str(schema_key(r12_mod, schema))


def tokens_for_schema(schema):
    length = int(schema["length"])
    tokens = ["__role__"] * length
    for pos_s, value in (schema.get("open_tokens") or {}).items():
        pos = int(pos_s)
        if 0 <= pos < length:
            tokens[pos] = str(value)
    return tokens


class HRLFrontierIntegration:
    """Frozen HRL/Frontier adapter for alternative selection and operation planning.

    It reuses the actual FrontierEvidenceSelector / LocalRelationalSelector and
    FrozenFrontierEngine only. There is no Python/classical fallback selection.
    Initialization is lazy: a unique admissible candidate does not require an
    HRL decision and therefore does not force HRL to choose.
    """

    def __init__(self, repo_root, checkpoints_dir=None, device="cpu",
                 seed=174001, enabled=True, hrl_overlay=None):
        self.repo_root = Path(repo_root)
        self.checkpoints_dir = (Path(checkpoints_dir)
                                if checkpoints_dir is not None
                                else self.repo_root / "runs")
        self.device = device
        self.seed = int(seed)
        self.enabled = bool(enabled)
        self.hrl_overlay = Path(hrl_overlay) if hrl_overlay else None
        self.selector = None
        self.relational = None
        self.engine = None
        self.config = None
        self.checkpoint_hashes = {}
        self.status = "DISABLED" if not self.enabled else "NOT_INITIALIZED"
        self.error = None
        self._initialized = False

    def initialize(self):
        if not self.enabled:
            return self
        if self._initialized:
            return self
        if not self.checkpoints_dir.is_dir():
            self.status = "BLOCKED_MISSING_CHECKPOINTS"
            self.error = f"checkpoint directory missing: {self.checkpoints_dir}"
            raise HRLUnavailableError(self.error)
        root = self.repo_root
        order = []
        if self.hrl_overlay:
            order.append(str(self.hrl_overlay))
        order.extend(str(root / d) for d in (
            "NEXUS-167R12", "NEXUS-126", "NEXUS-127", "NEXUS-128",
            "NEXUS-128R1", "NEXUS-120", "NEXUS-090R4", "NEXUS-149BR1",
            "NEXUS-149CR3", "NEXUS-149D", "NEXUS-149E", "NEXUS-149F",
            "NEXUS-149FR1", "NEXUS-150", "NEXUS-151", "NEXUS-152B",
            "NEXUS-153CR3R1", "NEXUS-153CR2", "NEXUS-155A", "NEXUS-157A",
            "NEXUS-158AR1", "NEXUS-147B-2", "NEXUS-146", str(root)))
        # Put overlay first for root-module shadowing, then normal dependency paths.
        for entry in reversed(order):
            if entry not in sys.path:
                sys.path.insert(0, entry)
        try:
            from frontier126 import FrontierEvidenceSelector
            from relational128 import LocalRelationalSelector
            selector = FrontierEvidenceSelector(
                device=self.device, checkpoints=self.checkpoints_dir,
                seed=self.seed)
            cfg = selector.config()
            if (cfg.get("frozen") is not True
                    or cfg.get("new_parameters") != 0
                    or cfg.get("weight_updates") != 0):
                raise HRLUnavailableError("HRL Frontier config not frozen")
            self.selector = selector
            self.relational = LocalRelationalSelector(selector)
            self.engine = selector.engine
            self.config = cfg
            self.checkpoint_hashes = dict(cfg.get("checkpoint_hashes") or {})
            self.status = "FROZEN_ACTIVE"
            self._initialized = True
            return self
        except HRLUnavailableError:
            self.status = "BLOCKED"
            raise
        except Exception as exc:
            self.status = "BLOCKED"
            self.error = f"{type(exc).__name__}: {exc}"
            raise HRLUnavailableError(self.error) from exc

    def calls(self):
        return int(self.engine.calls) if self.engine is not None else 0

    def select_admissible(self, candidate_infos, goal_ids, case_id):
        """Select among multiple admissible candidates using frozen HRL."""
        self.initialize()
        before = self.calls()
        selected = self.relational.select(
            candidate_infos, case_id=case_id, permutation_seed=0)
        return dict(
            status=selected.get("status"),
            selected_index=selected.get("selected_index"),
            reachable_counts=list(selected.get("reachable_counts") or []),
            bfs_witness_counts=list(selected.get("bfs_witness_counts") or []),
            tie=bool(selected.get("tie")),
            runs=list(selected.get("runs") or []),
            goal_count=len(goal_ids),
            calls_delta=self.calls() - before,
            selector_policy=("frozen HRL Frontier candidate-local reachability; "
                             "no Python fallback"),
        )

    def r12_selector_callback(self, candidate_infos, goal_ids, case_id):
        """Callback matching the R12 DiscoveryRuntime selector interface."""
        selected = self.select_admissible(candidate_infos, goal_ids, case_id)
        return dict(
            status=selected.get("status"),
            reachable_counts=list(selected.get("reachable_counts") or []),
            runs=list(selected.get("runs") or []),
            bfs_witness_counts=list(selected.get("bfs_witness_counts") or []),
            tie=bool(selected.get("tie")),
            goal_count=len(goal_ids),
            calls_delta=selected.get("calls_delta"),
            selector_policy=selected.get("selector_policy"),
        )

    def plan_operation(self, catalog, state, failed, goal, seed, case_id):
        """Reuse NEXUS-021R1 graph construction + frozen HRL path distances."""
        self.initialize()
        if len(catalog) == 0:
            return {"status": "NO_CATALOG", "selected": None, "calls_delta": 0}
        graph_module = _load_module_from_path(
            "_nexus173b_hrl_contract_graph",
            self.repo_root / "nexus021r1.py")
        try:
            ready, ids, target, edges, size = graph_module.graph(
                catalog, state, failed, goal, seed)
        except Exception as exc:
            raise HRLUnavailableError(
                f"NEXUS-021R1 graph planning failed: {type(exc).__name__}: {exc}") from exc
        if not ready:
            return {"status": "NO_READY_OPERATION", "selected": None,
                    "ready": [], "calls_delta": 0}
        if len(ready) == 1:
            # One ready operation is dependency-forced; do not force HRL to choose.
            return {
                "status": "UNIQUE_READY_OPERATION",
                "selected": ready[0][0],
                "ready": [row[0] for row in ready],
                "calls_delta": 0,
                "hrl_decision": "NO_DECISION_REQUIRED",
            }
        before = self.calls()
        pairs = [(ids[row[0]], target) for row in ready]
        distances = self.engine.distances(
            tuple(edges), pairs, int(size),
            case_id=f"NEXUS173B:{case_id}")
        calls_delta = self.calls() - before
        reachable = []
        for idx, row in enumerate(ready):
            d = int(distances[idx])
            if 0 < d < int(self.engine.unreach):
                reachable.append((d, idx, row[0]))
        if not reachable:
            return {
                "status": "HRL_NO_SUPPORTED_OPERATION",
                "selected": None,
                "ready": [row[0] for row in ready],
                "distances": [int(x) for x in distances],
                "calls_delta": calls_delta,
                "hrl_decision": "HRL_NO_SELECTION",
            }
        best_distance = min(item[0] for item in reachable)
        best = [item for item in reachable if item[0] == best_distance]
        if len(best) != 1:
            return {
                "status": "HRL_OPERATION_TIE",
                "selected": None,
                "ready": [row[0] for row in ready],
                "distances": [int(x) for x in distances],
                "calls_delta": calls_delta,
                "hrl_decision": "HRL_TIE",
            }
        return {
            "status": "HRL_SELECTED_OPERATION",
            "selected": best[0][2],
            "distance": best[0][0],
            "ready": [row[0] for row in ready],
            "distances": [int(x) for x in distances],
            "calls_delta": calls_delta,
            "hrl_decision": "HRL_SELECTED",
        }


class ReconsiderationRuntime:
    """Native reconsideration controller/policy over frozen R12 and frozen HRL.

    Modes:
      A frozen_native_baseline        - existing R12 observe_acquire path only.
      B no_reconsideration_baseline   - record conflict, no reconsideration update.
      C native_reconsideration_hrl    - full cycle with frozen HRL where meaningful.
      D native_reconsideration_no_hrl - full cycle without HRL selection; ties abstain.
      F no_conflict_trigger_control   - conflict record only; no reconsideration cycle.
    Mode E classical_reference is separated in classical_reference.py and is not
    a native learner runtime.
    """

    MODE_ALIASES = {
        "A": "frozen_native_baseline",
        "B": "no_reconsideration_baseline",
        "C": "native_reconsideration_hrl",
        "D": "native_reconsideration_no_hrl",
        "F": "no_conflict_trigger_control",
    }

    def __init__(self, repo_root, state_path=None, mode="C",
                 checkpoints_dir=None, device="cpu", hrl_seed=174001,
                 required_corroboration=REQUIRED_CORROBORATION_DEFAULT,
                 hrl_overlay=None):
        self.repo_root = Path(repo_root)
        key = str(mode)
        self.mode = self.MODE_ALIASES.get(key, key)
        if self.mode == "classical_reference" or key == "E":
            raise ReconsiderationError(
                "classical_reference is evaluator-side and is not a native runtime mode")
        if self.mode not in set(self.MODE_ALIASES.values()):
            raise ReconsiderationError(f"unknown native mode: {mode}")
        self.r12_mod = load_r12_module(self.repo_root)
        self.r12 = self.r12_mod.DiscoveryRuntime()
        self.required_corroboration = max(1, int(required_corroboration))
        self.state_path = Path(state_path) if state_path else None
        self.hrl = HRLFrontierIntegration(
            self.repo_root, checkpoints_dir=checkpoints_dir, device=device,
            seed=hrl_seed, enabled=(self.mode == "native_reconsideration_hrl"),
            hrl_overlay=hrl_overlay)
        self.state = self._empty_state()
        self._cycle_counter = 0

    @staticmethod
    def _empty_state():
        return {
            "state_version": STATE_VERSION,
            "evidence": {},
            "evidence_order": [],
            "processed_evidence": {},
            "evidence_repeats": {},
            "commitment_contexts": {},
            "commitment_status": {},
            "unresolved": {},
            "conflicts": [],
            "retractions": [],
            "decisions": [],
            "commitment_history": [],
            "bootstrap_history": [],
            "transaction_sequence": 0,
            "last_transaction_sha256": None,
        }

    # ------------------------------------------------------------------
    # Persistence / transactional integrity
    # ------------------------------------------------------------------
    def _bundle(self):
        body = {
            "state_version": STATE_VERSION,
            "runtime_version": VERSION,
            "r12_journal": self.r12.journal(),
            "state": self.state,
        }
        body["integrity_sha256"] = sha256_obj(body)
        return body

    @staticmethod
    def _atomic_write_json(path, value):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(value, stream, indent=2, ensure_ascii=True,
                          sort_keys=True, allow_nan=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp_name, str(path))
        finally:
            if os.path.exists(tmp_name):
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

    def save_state(self, path=None):
        target = Path(path) if path is not None else self.state_path
        if target is None:
            raise ReconsiderationError("no state path supplied")
        bundle = self._bundle()
        self._atomic_write_json(target, bundle)
        return bundle

    def load_state(self, path=None):
        target = Path(path) if path is not None else self.state_path
        if target is None:
            raise ReconsiderationError("no state path supplied")
        bundle = json.loads(target.read_text(encoding="utf-8"))
        if bundle.get("state_version") != STATE_VERSION:
            raise ReconsiderationError("state version mismatch")
        expected = bundle.get("integrity_sha256")
        body = {k: v for k, v in bundle.items() if k != "integrity_sha256"}
        if sha256_obj(body) != expected:
            raise ReconsiderationError("state integrity digest mismatch")
        with tempfile.TemporaryDirectory(prefix="nexus173b_load_") as tmpdir:
            jpath = Path(tmpdir) / "r12_journal.json"
            jpath.write_text(json.dumps(bundle["r12_journal"],
                                        indent=2, ensure_ascii=True,
                                        sort_keys=True) + "\n",
                             encoding="utf-8", newline="\n")
            loaded_r12 = self.r12_mod.DiscoveryRuntime.load(str(jpath))
        new_state = copy.deepcopy(bundle["state"])
        for key, default in self._empty_state().items():
            if key not in new_state:
                new_state[key] = copy.deepcopy(default)
        self.r12 = loaded_r12
        self.state = new_state
        if path is not None and self.state_path is None:
            self.state_path = Path(path)
        return self

    def cognitive_content_digest(self):
        """New versioned experiment content digest (not M1 contract state hash)."""
        content = {
            "r12_schemas": self.r12.journal().get("schemas", []),
            "r12_conflicts": self.r12.journal().get("conflicts", []),
            "r12_retractions": self.r12.journal().get("retractions", []),
            "r12_acquisitions": self.r12.journal().get("acquisitions", []),
            "commitment_status": self.state.get("commitment_status", {}),
            "unresolved": self.state.get("unresolved", {}),
            "commitment_history": self.state.get("commitment_history", []),
            "decisions": self.state.get("decisions", []),
        }
        return sha256_obj(content)

    # ------------------------------------------------------------------
    # Evidence ingestion / observation
    # ------------------------------------------------------------------
    def _record_evidence(self, observation, source_kind="public_observation"):
        assert_public_payload(observation)
        if not isinstance(observation, dict):
            raise EvidenceIntegrityError("evidence must be an object")
        tokens = observation.get("tokens")
        before = observation.get("before")
        after = observation.get("after")
        if not isinstance(tokens, list) or not tokens:
            raise EvidenceIntegrityError("evidence tokens required")
        if not isinstance(before, dict) or not isinstance(after, dict):
            raise EvidenceIntegrityError("evidence before/after inventories required")
        obs_for_id = {
            "tokens": tokens, "before": before, "after": after,
            "context_key": context_key(observation),
        }
        evidence_id = observation.get("evidence_id")
        if not evidence_id:
            evidence_id = "ev-" + sha256_obj(obs_for_id)[:16]
        evidence_id = str(evidence_id)
        digest = sha256_obj(obs_for_id)
        ctx = obs_for_id["context_key"]
        structural = structural_evidence_status(self.r12_mod, observation)
        record = {
            "evidence_id": evidence_id,
            "source_kind": str(source_kind),
            "observation_type": str(observation.get("observation_type",
                                                      "before_after_world_state")),
            "context_key": ctx,
            "context": copy.deepcopy(observation.get("context",
                                                     observation.get("context_id"))),
            "tokens": list(tokens),
            "before": copy.deepcopy(before),
            "after": copy.deepcopy(after),
            "evidence_digest": digest,
            "structural_status": structural["status"],
            "structural_detail": structural,
            "repeat_count": 1,
            "duplicate_of": None,
            "public_provenance": copy.deepcopy({
                k: v for k, v in observation.items()
                if k not in ("tokens", "before", "after")
            }),
        }
        existing = self.state["evidence"].get(evidence_id)
        if existing is not None:
            if (existing.get("evidence_digest") != digest
                    or existing.get("context_key") != ctx):
                raise EvidenceIntegrityError(
                    f"evidence_id {evidence_id} reused with different content/context")
            existing["repeat_count"] = int(existing.get("repeat_count", 1)) + 1
            record = copy.deepcopy(existing)
            return record, True, False
        processed = self.state["processed_evidence"].get(
            processed_evidence_key(digest, ctx))
        duplicate_processed = processed is not None
        if duplicate_processed:
            record["duplicate_of"] = processed.get("evidence_id")
        self.state["evidence"][evidence_id] = record
        self.state["evidence_order"].append(evidence_id)
        return record, False, duplicate_processed

    def process_observation(self, observation, source_kind="public_observation",
                            auto_reconsider=True):
        """Ingest one public observation and trigger native reconsideration."""
        record, duplicate_id, duplicate_content = self._record_evidence(
            observation, source_kind=source_kind)
        if duplicate_id:
            prior_decision = self._latest_decision_for_evidence(
                record["evidence_id"])
            return {
                "action": "duplicate_evidence_no_new_cognition",
                "duplicate": True,
                "duplicate_kind": "same_evidence_id",
                "evidence_id": record["evidence_id"],
                "repeat_count": record.get("repeat_count"),
                "outcome": prior_decision.get("outcome") if prior_decision else None,
                "decision_id": prior_decision.get("decision_id") if prior_decision else None,
                "cognitive_change": False,
            }
        if duplicate_content:
            prior_decision = self._latest_decision_for_digest(
                record.get("evidence_digest"), record.get("context_key"))
            return {
                "action": "duplicate_evidence_content_no_new_cognition",
                "duplicate": True,
                "duplicate_kind": "same_content_context",
                "evidence_id": record["evidence_id"],
                "duplicate_of": record.get("duplicate_of"),
                "outcome": prior_decision.get("outcome") if prior_decision else None,
                "decision_id": prior_decision.get("decision_id") if prior_decision else None,
                "cognitive_change": False,
            }

        if self.mode in ("native_reconsideration_hrl",
                         "native_reconsideration_no_hrl") and \
                record["structural_status"] != "VALID":
            outcome = ("REQUEST_EVIDENCE"
                       if record["structural_status"] in ("AMBIGUOUS", "INSUFFICIENT")
                       else "ABSTAIN")
            reason = ("ambiguous_or_insufficient_public_observation"
                      if record["structural_status"] in ("AMBIGUOUS", "INSUFFICIENT")
                      else "invalid_public_observation")
            decision = {
                "decision_id": "dec-" + uuid.uuid4().hex[:16],
                "outcome": outcome,
                "reason": reason,
                "evidence_need": ["applicable_public_before_after_observation"],
                "conflict_id": None,
                "evidence_id": record["evidence_id"],
                "evidence_digest": record["evidence_digest"],
                "context_key": record["context_key"],
                "evidence_ids": [record["evidence_id"]],
                "prior_commitment": None,
                "prior_key": None,
                "prior_evaluation": None,
                "selected_candidate_id": None,
                "selected_candidate": None,
                "rejected_alternatives": [],
                "candidates": [],
                "selection": {"selection_status": "EVIDENCE_QUALITY_HOLD",
                              "selected_candidate_id": None,
                              "hrl_status": "NO_DECISION_REQUIRED"},
                "assessment": {
                    "evidence_dispositions": [{
                        "evidence_id": record["evidence_id"],
                        "evidence_digest": record["evidence_digest"],
                        "context_key": record["context_key"],
                        "disposition": record["structural_status"],
                        "detail": record.get("structural_detail"),
                    }],
                    "applicable_evidence_count": 0,
                    "invalid_evidence_count": 1 if record["structural_status"] == "INVALID" else 0,
                    "ambiguous_evidence_count": 1 if record["structural_status"] == "AMBIGUOUS" else 0,
                    "insufficient_evidence_count": 1 if record["structural_status"] == "INSUFFICIENT" else 0,
                    "different_context_evidence_count": 0,
                },
                "operation": "evidence_quality_gate",
                "hrl_status": "NO_DECISION_REQUIRED",
                "hrl_trace": {"decision": "ambiguous/invalid evidence held before cognitive update"},
                "committed": True,
                "commitment_changed": False,
            }
            self.state["decisions"].append(decision)
            self.state["transaction_sequence"] = int(
                self.state.get("transaction_sequence", 0)) + 1
            self.state["processed_evidence"][processed_evidence_key(
                record["evidence_digest"], record["context_key"])] = {
                "evidence_id": record["evidence_id"],
                "context_key": record["context_key"],
            }
            if self.state_path is not None:
                self.save_state()
            return {
                "action": "evidence_quality_gate_no_cognitive_update",
                "evidence_id": record["evidence_id"],
                "structural_status": record["structural_status"],
                "decision": copy.deepcopy(decision),
                "outcome": outcome,
                "cognitive_change": False,
                "commitment_changed": False,
            }

        self.state["processed_evidence"][processed_evidence_key(
            record["evidence_digest"], record["context_key"])] = {
            "evidence_id": record["evidence_id"],
            "context_key": record["context_key"],
        }

        if self.mode == "frozen_native_baseline":
            result = self._native_observe(record)
            return {
                "action": "frozen_native_baseline_observe_acquire",
                "evidence_id": record["evidence_id"],
                "native_result": result,
                "outcome": None,
                "cognitive_change": result.get("status") in ("acquired", "conflict"),
            }

        if self.mode in ("no_reconsideration_baseline",
                         "no_conflict_trigger_control"):
            result = self._native_observe(record)
            conflict = None
            if result.get("status") == "conflict":
                conflict = self._register_conflict(record, result)
            return {
                "action": f"{self.mode}_observe_acquire",
                "evidence_id": record["evidence_id"],
                "native_result": result,
                "conflict_id": conflict["conflict_id"] if conflict else None,
                "outcome": None,
                "reconsideration_triggered": False,
                "cognitive_change": result.get("status") == "acquired",
            }

        # Modes C/D: full native cycle on conflict.
        prior_contexts = self._matching_commitment_contexts(record["tokens"])
        if prior_contexts is not None and prior_contexts and record["context_key"] not in prior_contexts:
            # Evidence from another context is retained but not applied to this commitment.
            return {
                "action": "evidence_recorded_different_context",
                "evidence_id": record["evidence_id"],
                "context_key": record["context_key"],
                "commitment_contexts": sorted(prior_contexts),
                "evidence_disposition": "DIFFERENT_CONTEXT",
                "native_result": {"status": "not_applied_different_context"},
                "outcome": None,
                "cognitive_change": False,
            }
        result = self._native_observe(record)
        if result.get("status") == "acquired":
            key = result.get("schema_key")
            self._record_commitment_context(result.get("schema_key"),
                                            record["context_key"], key_text=key)
            self._set_commitment_status_from_key(key, ACTIVE)
            return {
                "action": "native_acquisition_committed",
                "evidence_id": record["evidence_id"],
                "native_result": result,
                "outcome": None,
                "cognitive_change": True,
            }
        if result.get("status") == "consistent":
            return {
                "action": "native_observation_consistent",
                "evidence_id": record["evidence_id"],
                "native_result": result,
                "outcome": None,
                "cognitive_change": False,
            }
        if result.get("status") == "conflict":
            conflict = self._register_conflict(record, result)
            if not auto_reconsider:
                return {
                    "action": "conflict_recorded_reconsideration_not_triggered",
                    "evidence_id": record["evidence_id"],
                    "native_result": result,
                    "conflict_id": conflict["conflict_id"],
                    "outcome": None,
                    "reconsideration_triggered": False,
                    "cognitive_change": False,
                }
            decision = self._run_reconsideration_cycle(conflict)
            return {
                "action": "native_reconsideration_completed",
                "evidence_id": record["evidence_id"],
                "native_result": result,
                "conflict_id": conflict["conflict_id"],
                "decision": decision,
                "outcome": decision.get("outcome"),
                "cognitive_change": decision.get("commitment_changed"),
                "reconsideration_triggered": True,
            }
        return {
            "action": "native_observation_without_commitment",
            "evidence_id": record["evidence_id"],
            "native_result": result,
            "outcome": None,
            "cognitive_change": False,
        }

    def bootstrap_from_experiences(self, experiences, context="default",
                                   use_hrl=None):
        """Establish initial native R12 commitments from public experiences.

        This reuses R12 discover/HypothesisGenerator/ObservableVerifier. The
        selector is the frozen HRL selector in mode C when available; mode D
        uses the existing R12 compatibility baseline as the declared no-HRL
        control. It records public evidence provenance and never accepts gold.
        """
        if not isinstance(experiences, list) or not experiences:
            raise EvidenceIntegrityError("bootstrap experiences required")
        selector = None
        selector_name = "nexus173b_compatibility_bootstrap"
        if use_hrl is None:
            use_hrl = (self.mode == "native_reconsideration_hrl")
        if use_hrl:
            self.hrl.initialize()
            selector = self.hrl.r12_selector_callback
            selector_name = "nexus173b_frozen_hrl_bootstrap"
        clean_experiences = []
        evidence_records = []
        for index, exp in enumerate(experiences):
            assert_public_payload(exp)
            if not isinstance(exp, dict):
                raise EvidenceIntegrityError("bootstrap experience must be object")
            obs = copy.deepcopy(exp)
            obs.setdefault("evidence_id", f"boot-{index:04d}-" +
                           sha256_obj({"tokens": exp.get("tokens"),
                                       "before": exp.get("before"),
                                       "after": exp.get("after")})[:12])
            obs.setdefault("observation_type", "before_after_world_state")
            obs.setdefault("context", context)
            record, dup_id, dup_content = self._record_evidence(
                obs, source_kind="bootstrap_public_experience")
            if dup_id or dup_content:
                evidence_records.append(record)
                continue
            if record["structural_status"] != "VALID":
                raise EvidenceIntegrityError(
                    f"bootstrap experience not structurally valid: {record['evidence_id']}")
            self.state["processed_evidence"][processed_evidence_key(
                record["evidence_digest"], record["context_key"])] = {
                "evidence_id": record["evidence_id"],
                "context_key": record["context_key"],
            }
            clean_experiences.append(evidence_experience(record))
            evidence_records.append(record)
        if not clean_experiences:
            raise EvidenceIntegrityError("no new valid bootstrap experiences")
        report = self.r12.discover(
            clean_experiences, selector=selector, selector_name=selector_name,
            case_id=f"nexus173b_bootstrap:{self.state['transaction_sequence']}")
        for schema in self.r12.schemas.values():
            key = schema_key_str(self.r12_mod, schema)
            self._record_commitment_context(key, context)
            self._set_commitment_status_from_key(key, ACTIVE)
        record = {
            "report": copy.deepcopy(report),
            "schema_count": len(self.r12.schemas),
            "schema_keys": sorted(schema_key_str(self.r12_mod, s)
                                  for s in self.r12.schemas.values()),
            "selector_name": selector_name,
            "used_hrl": bool(selector is not None),
            "context": context,
        }
        self.state["bootstrap_history"].append(record)
        if self.state_path is not None:
            self.save_state()
        return record

    def _native_observe(self, record):
        return self.r12.observe_acquire(
            list(record["tokens"]), copy.deepcopy(record["before"]),
            copy.deepcopy(record["after"]))

    def _matching_schemas(self, tokens):
        if not isinstance(tokens, list):
            return []
        matches = []
        for schema in self.r12.schemas.values():
            if int(schema.get("length", -1)) != len(tokens):
                continue
            open_tokens = schema.get("open_tokens") or {}
            if all(str(tokens[int(pos)]) == str(value)
                   for pos, value in open_tokens.items()
                   if 0 <= int(pos) < len(tokens)):
                matches.append(schema)
        return matches

    def _matching_commitment_contexts(self, tokens):
        matches = self._matching_schemas(tokens)
        if not matches:
            return None
        contexts = set()
        for schema in matches:
            key = schema_key_str(self.r12_mod, schema)
            contexts.update(self.state["commitment_contexts"].get(key, []))
        return contexts

    def _record_commitment_context(self, key_obj, ctx, key_text=None):
        key = key_text or str(key_obj)
        lst = self.state["commitment_contexts"].setdefault(key, [])
        if ctx not in lst:
            lst.append(ctx)

    def _set_commitment_status_from_key(self, key, status):
        key_s = str(key)
        self.state["commitment_status"][key_s] = status
        if status == ACTIVE:
            self.state["unresolved"].pop(key_s, None)
        elif status == UNRESOLVED:
            self.state["unresolved"][key_s] = {
                "status": UNRESOLVED,
                "unquestionable_fact": False,
            }

    def _register_conflict(self, record, native_result):
        matches = self._matching_schemas(record["tokens"])
        prior = None
        prior_key = None
        if matches:
            prior_schema = copy.deepcopy(matches[0])
            prior_key = schema_key_str(self.r12_mod, prior_schema)
            prior = {
                "schema_key": prior_key,
                "schema": schema_to_hypothesis(prior_schema),
                "contexts": list(self.state["commitment_contexts"].get(prior_key, [])),
            }
            self.state["commitment_contexts"].setdefault(prior_key, [])
            if record["context_key"] not in self.state["commitment_contexts"][prior_key]:
                self.state["commitment_contexts"][prior_key].append(record["context_key"])
        conflict = {
            "conflict_id": "conf-" + uuid.uuid4().hex[:16],
            "evidence_id": record["evidence_id"],
            "evidence_digest": record["evidence_digest"],
            "context_key": record["context_key"],
            "tokens": list(record["tokens"]),
            "before": copy.deepcopy(record["before"]),
            "after": copy.deepcopy(record["after"]),
            "native_result": copy.deepcopy(native_result),
            "prior": prior,
            "status": "DETECTED",
        }
        self.state["conflicts"].append(conflict)
        if prior_key:
            self._set_commitment_status_from_key(prior_key, UNRESOLVED)
        return conflict

    def _latest_decision_for_evidence(self, evidence_id):
        for decision in reversed(self.state.get("decisions", [])):
            if evidence_id in (decision.get("evidence_ids") or []):
                return decision
        return None

    def _latest_decision_for_digest(self, digest, ctx):
        for decision in reversed(self.state.get("decisions", [])):
            if (decision.get("evidence_digest") == digest
                    and decision.get("context_key") == ctx):
                return decision
        return None

    # ------------------------------------------------------------------
    # Evidence assessment helpers
    # ------------------------------------------------------------------
    def _prior_record_from_conflict(self, conflict):
        prior = conflict.get("prior")
        if not prior:
            return None
        return prior

    def _applicable_evidence(self, conflict, prior):
        prior_ctxs = set()
        if prior:
            prior_ctxs = set(prior.get("contexts") or [])
        current_ctx = conflict.get("context_key", "default")
        applicable = []
        dispositions = []
        seen_digest_ctx = set()
        for eid in self.state["evidence_order"]:
            rec = self.state["evidence"][eid]
            if rec.get("duplicate_of"):
                continue
            structural = rec.get("structural_status")
            if structural == "VALID":
                ctx = rec.get("context_key", "default")
                if prior_ctxs and ctx not in prior_ctxs and ctx != "default":
                    dispositions.append({
                        "evidence_id": eid,
                        "evidence_digest": rec.get("evidence_digest"),
                        "context_key": ctx,
                        "disposition": "DIFFERENT_CONTEXT",
                    })
                    continue
                key = (rec.get("evidence_digest"), ctx)
                if key in seen_digest_ctx:
                    continue
                seen_digest_ctx.add(key)
                applicable.append(rec)
                dispositions.append({
                    "evidence_id": eid,
                    "evidence_digest": rec.get("evidence_digest"),
                    "context_key": ctx,
                    "disposition": "VALID_STRUCTURAL",
                    "delta": rec.get("structural_detail", {}).get("delta"),
                })
            else:
                dispositions.append({
                    "evidence_id": eid,
                    "evidence_digest": rec.get("evidence_digest"),
                    "context_key": rec.get("context_key"),
                    "disposition": structural,
                    "detail": rec.get("structural_detail"),
                })
        return applicable, dispositions

    def _verify_single(self, hypothesis, experiment):
        verifier = self.r12_mod.ObservableVerifier()
        return verifier.verify(hypothesis, [experiment])

    def _evaluate_candidate(self, candidate, applicable_evidence):
        hyp = candidate["hypothesis"]
        support = []
        contradiction = []
        unknown = []
        relations = {}
        for record in applicable_evidence:
            if len(record["tokens"]) != int(hyp["length"]):
                relations[record["evidence_id"]] = "DIFFERENT_LENGTH"
                continue
            exp = evidence_experience(record)
            verify = self._verify_single(hyp, exp)
            status = verify.get("status")
            if status == "verified" and record["evidence_id"] in (verify.get("anchors") or []):
                relation = "MATCH"
                support.append(record)
            elif status == "inconsistent":
                failures = verify.get("failures") or []
                relation = "MISMATCH"
                contradiction.append(record)
            else:
                relation = "UNRESOLVED"
                unknown.append(record)
            relations[record["evidence_id"]] = relation
        # Use frozen verifier over the full applicable same-length set as provenance.
        same_length = [evidence_experience(r) for r in applicable_evidence
                       if len(r["tokens"]) == int(hyp["length"])]
        full_verify = self.r12_mod.ObservableVerifier().verify(hyp, same_length)
        return {
            "candidate_id": candidate["candidate_id"],
            "signature": candidate["signature"],
            "source": candidate["source"],
            "hypothesis": copy.deepcopy(hyp),
            "support_evidence_ids": [r["evidence_id"] for r in support],
            "contradiction_evidence_ids": [r["evidence_id"] for r in contradiction],
            "unknown_evidence_ids": [r["evidence_id"] for r in unknown],
            "support_count": len(support),
            "contradiction_count": len(contradiction),
            "unknown_count": len(unknown),
            "relations": relations,
            "full_verifier_status": full_verify.get("status"),
            "full_verifier_anchors": list(full_verify.get("anchors") or []),
            "full_verifier_failures": list(full_verify.get("failures") or []),
        }

    def _candidate_from_schema(self, schema, candidate_id="prior", source="prior_commitment"):
        hyp = schema_to_hypothesis(schema) if "role_positions" in schema else copy.deepcopy(schema)
        return {
            "candidate_id": candidate_id,
            "signature": hypothesis_signature(hyp),
            "source": source,
            "hypothesis": hyp,
        }

    def _generate_candidates(self, conflict, prior, applicable_evidence):
        candidates = {}
        if prior:
            prior_hyp = prior["schema"]
            prior_cand = {
                "candidate_id": "prior",
                "signature": hypothesis_signature(prior_hyp),
                "source": "prior_commitment",
                "hypothesis": copy.deepcopy(prior_hyp),
            }
            candidates[prior_cand["signature"]] = prior_cand
        generator = self.r12_mod.HypothesisGenerator(self.r12.roles)
        generated_total = 0
        generation_trace = []
        for record in applicable_evidence:
            if int(len(record["tokens"])) == 0:
                continue
            exp = evidence_experience(record)
            try:
                report = generator.generate([exp])
            except Exception as exc:
                generation_trace.append({
                    "evidence_id": record["evidence_id"],
                    "error": f"{type(exc).__name__}: {exc}",
                })
                continue
            proposals = report.get("proposals") or []
            generated_total += len(proposals)
            generation_trace.append({
                "evidence_id": record["evidence_id"],
                "proposals": len(proposals),
            })
            for index, hyp in enumerate(proposals):
                sig = hypothesis_signature(hyp)
                if sig in candidates:
                    continue
                candidates[sig] = {
                    "candidate_id": f"alt-{len(candidates):04d}",
                    "signature": sig,
                    "source": f"generated_from:{record['evidence_id']}",
                    "hypothesis": copy.deepcopy(hyp),
                    "generation_index": index,
                }
        return list(candidates.values()), {
            "generator": "NEXUS-167R12.HypothesisGenerator.generate",
            "generator_roles": list(self.r12.roles),
            "singleton_observations_used": len(applicable_evidence),
            "generated_proposal_total_all_singletons": generated_total,
            "unique_candidates": len(candidates),
            "trace": generation_trace,
        }

    # ------------------------------------------------------------------
    # HRL meaningful selection / planner hooks
    # ------------------------------------------------------------------
    def _hrl_select_top_candidates(self, conflict, prior_eval, top_evals,
                                   applicable_evidence):
        if len(top_evals) <= 1:
            return {
                "hrl_status": "NO_DECISION_REQUIRED",
                "selected_candidate_id": top_evals[0]["candidate_id"] if top_evals else None,
                "trace": {"decision": "unique_admissible_candidate_not_forced_to_hrl"},
            }
        if not self.hrl.enabled or self.mode != "native_reconsideration_hrl":
            return {
                "hrl_status": "HRL_DISABLED_OR_NOT_ACTIVE",
                "selected_candidate_id": None,
                "trace": {"decision": "multiple_admissible_candidates_without_hrl",
                          "hrl_enabled": self.hrl.enabled},
            }
        try:
            self.hrl.initialize()
            # Candidate-local relational graph over public evidence anchors/goals.
            # Anchors are candidate-supporting evidence ids; goals are all unique
            # applicable evidence ids; relations are the public anchor clique used
            # by frozen LocalRelationalSelector (same pattern as R12).
            goal_ids = sorted({r["evidence_id"] for r in applicable_evidence})
            infos = []
            for idx, ev in enumerate(top_evals):
                anchors = sorted(ev.get("support_evidence_ids") or [])
                relations = []
                for left in anchors:
                    for right in anchors:
                        if left != right:
                            relations.append((left, right))
                infos.append({
                    "candidate_index": idx,
                    "ast": {str(k): int(v) for k, v in
                            ev["hypothesis"].get("role_positions", {}).items()},
                    "anchors": anchors,
                    "goals": goal_ids,
                    "relations": relations,
                })
            result = self.hrl.select_admissible(
                infos, goal_ids, f"nexus173b:{conflict['conflict_id']}")
            selected_id = None
            if result.get("status") == "HRL_SELECTED" and result.get("selected_index") is not None:
                selected_id = top_evals[int(result["selected_index"])]["candidate_id"]
            return {
                "hrl_status": result.get("status"),
                "selected_candidate_id": selected_id,
                "trace": result,
            }
        except HRLUnavailableError as exc:
            return {
                "hrl_status": "HRL_UNAVAILABLE",
                "selected_candidate_id": None,
                "trace": {"error": str(exc), "status": self.hrl.status},
            }

    # ------------------------------------------------------------------
    # Reconsideration cycle
    # ------------------------------------------------------------------
    def _operation_catalog(self):
        return (
            ("contextualize_evidence", ("conflict",), "contextualized"),
            ("deduplicate_evidence", ("conflict",), "unique_evidence"),
            ("assess_evidence", ("contextualized", "unique_evidence"), "assessment"),
            ("generate_alternatives", ("assessment",), "alternatives"),
            ("verify_alternatives", ("alternatives",), "verified"),
            ("reconsider", ("verified",), "reconsideration"),
            ("commit_update", ("reconsideration",), "committed"),
        )

    def _run_operation(self, name, work):
        if name == "contextualize_evidence":
            conflict = work["conflict"]
            prior = self._prior_record_from_conflict(conflict)
            applicable, dispositions = self._applicable_evidence(conflict, prior)
            work["contextualized"] = {
                "applicable_evidence_ids": [r["evidence_id"] for r in applicable],
                "dispositions": dispositions,
            }
            return work["contextualized"]
        if name == "deduplicate_evidence":
            prior = self._prior_record_from_conflict(work["conflict"])
            applicable, _ = self._applicable_evidence(work["conflict"], prior)
            unique = []
            seen = set()
            duplicates = []
            for record in applicable:
                key = (record.get("evidence_digest"), record.get("context_key"))
                if key in seen:
                    duplicates.append(record["evidence_id"])
                    continue
                seen.add(key)
                unique.append(record)
            work["unique_evidence_records"] = unique
            return {"unique_evidence_ids": [r["evidence_id"] for r in unique],
                    "duplicates_collapsed": duplicates}
        if name == "assess_evidence":
            prior = self._prior_record_from_conflict(work["conflict"])
            applicable = work.get("unique_evidence_records") or []
            prior_hyp = schema_to_hypothesis(prior["schema"]) if prior else None
            prior_eval = None
            if prior_hyp:
                prior_eval = self._evaluate_candidate({
                    "candidate_id": "prior",
                    "signature": hypothesis_signature(prior_hyp),
                    "source": "prior_commitment",
                    "hypothesis": prior_hyp,
                }, applicable)
            statuses = {
                d["evidence_id"]: d for d in work["contextualized"]["dispositions"]
            }
            invalid_count = sum(1 for d in work["contextualized"]["dispositions"]
                                if d["disposition"] == "INVALID")
            ambiguous_count = sum(1 for d in work["contextualized"]["dispositions"]
                                  if d["disposition"] == "AMBIGUOUS")
            insufficient_count = sum(1 for d in work["contextualized"]["dispositions"]
                                     if d["disposition"] == "INSUFFICIENT")
            different_context_count = sum(
                1 for d in work["contextualized"]["dispositions"]
                if d["disposition"] == "DIFFERENT_CONTEXT")
            assessment = {
                "prior_candidate": prior_eval,
                "applicable_evidence_count": len(applicable),
                "evidence_dispositions": work["contextualized"]["dispositions"],
                "invalid_evidence_count": invalid_count,
                "ambiguous_evidence_count": ambiguous_count,
                "insufficient_evidence_count": insufficient_count,
                "different_context_evidence_count": different_context_count,
            }
            work["assessment"] = assessment
            return assessment
        if name == "generate_alternatives":
            conflict = work["conflict"]
            prior = self._prior_record_from_conflict(conflict)
            applicable = work.get("unique_evidence_records") or []
            candidates, trace = self._generate_candidates(
                conflict, prior, applicable)
            work["candidates"] = candidates
            work["generation_trace"] = trace
            return {"candidate_count": len(candidates), "trace": trace}
        if name == "verify_alternatives":
            applicable = work.get("unique_evidence_records") or []
            candidates = work.get("candidates") or []
            evaluations = [self._evaluate_candidate(c, applicable)
                           for c in candidates]
            admissible = [ev for ev in evaluations if ev["support_count"] > 0]
            max_support = max((ev["support_count"] for ev in admissible), default=0)
            top = [ev for ev in evaluations
                   if ev["support_count"] == max_support and max_support > 0]
            prior_eval = work["assessment"].get("prior_candidate") if work.get("assessment") else None
            selection = None
            if len(top) == 1:
                selection = {
                    "selection_status": "UNIQUE_MAX_EVIDENCE_SUPPORT",
                    "selected_candidate_id": top[0]["candidate_id"],
                    "hrl_status": "NO_DECISION_REQUIRED",
                    "hrl_trace": {"decision": "unique_admissible_candidate_not_forced_to_hrl"},
                }
            elif len(top) > 1:
                selection = self._hrl_select_top_candidates(
                    work["conflict"], prior_eval, top, applicable)
                if selection.get("selected_candidate_id"):
                    selection["selection_status"] = selection.get("hrl_status") or "HRL_SELECTED"
                else:
                    selection["selection_status"] = (
                        selection.get("hrl_status") or "NO_UNIQUE_SELECTION")
            else:
                selection = {
                    "selection_status": "NO_ADMISSIBLE_SUPPORTED_CANDIDATE",
                    "selected_candidate_id": None,
                    "hrl_status": "NO_DECISION_REQUIRED",
                    "hrl_trace": {"decision": "no_admissible_candidate"},
                }
            verified = {
                "evaluations": evaluations,
                "admissible_candidates": [ev["candidate_id"] for ev in admissible],
                "max_support_count": max_support,
                "top_candidate_ids": [ev["candidate_id"] for ev in top],
                "selection": selection,
            }
            work["verified"] = verified
            return verified
        if name == "reconsider":
            return self._decide_outcome(work)
        if name == "commit_update":
            return self._commit_outcome_transaction(work)
        raise ReconsiderationError(f"unknown operation: {name}")

    def _decide_outcome(self, work):
        assessment = work.get("assessment") or {}
        verified = work.get("verified") or {}
        selection = verified.get("selection") or {}
        evaluations = verified.get("evaluations") or []
        prior = work["conflict"].get("prior")
        prior_eval = assessment.get("prior_candidate")
        applicable = work.get("unique_evidence_records") or []
        evidence_ids = [r["evidence_id"] for r in applicable]
        evidence_digest = work["conflict"].get("evidence_digest")
        context = work["conflict"].get("context_key", "default")
        selected_id = selection.get("selected_candidate_id")
        selected_eval = next((ev for ev in evaluations
                              if ev["candidate_id"] == selected_id), None)
        prior_key = prior.get("schema_key") if prior else None
        prior_signature = hypothesis_signature(prior["schema"]) if prior else None
        selected_sig = selected_eval["signature"] if selected_eval else None

        outcome = None
        reason = None
        evidence_need = []
        if selected_eval is not None:
            if selected_id == "prior" or selected_sig == prior_signature:
                outcome = "RETAIN"
                reason = "prior_commitment_has_unique_maximal_independent_evidence_support"
            else:
                outcome = "REVISE"
                reason = "alternative_candidate_has_unique_maximal_independent_evidence_support"
        else:
            sel_status = selection.get("selection_status")
            valid_applicable = [r for r in applicable]
            structural_bad = (assessment.get("invalid_evidence_count", 0)
                              + assessment.get("ambiguous_evidence_count", 0)
                              + assessment.get("insufficient_evidence_count", 0))
            if sel_status in ("HRL_TIE", "HRL_NO_REACHABLE_GOAL",
                              "HRL_NO_REACHABLE_CANDIDATE", "HRL_NO_SELECTION",
                              "HRL_UNAVAILABLE", "HRL_DISABLED_OR_NOT_ACTIVE"):
                outcome = "ABSTAIN"
                reason = f"no_unique_decision_under_native_selection:{sel_status}"
                evidence_need = ["discriminating_public_observation"]
            elif len(verified.get("top_candidate_ids") or []) > 1:
                outcome = "ABSTAIN"
                reason = "competing_admissible_alternatives_tied_on_independent_evidence_support"
                evidence_need = ["discriminating_public_observation"]
            elif prior_eval and prior_eval.get("support_count", 0) == 0:
                contradiction_n = prior_eval.get("contradiction_count", 0)
                if (contradiction_n >= self.required_corroboration
                        and len(valid_applicable) >= self.required_corroboration):
                    outcome = "RETRACT"
                    reason = ("prior_commitment_unsupported_and_contradicted_by_"
                              "corroborated_independent_public_evidence; "
                              "replacement_not_unique")
                    evidence_need = ["replacement_public_observation"]
                else:
                    outcome = "REQUEST_EVIDENCE" if structural_bad or not valid_applicable else "ABSTAIN"
                    reason = ("insufficient_independent_evidence_to_retract_prior_"
                              "or_select_replacement")
                    evidence_need = ["additional_public_observation"]
            elif not valid_applicable or structural_bad:
                outcome = "REQUEST_EVIDENCE"
                reason = ("ambiguous_insufficient_invalid_or_different_context_"
                          "public_evidence")
                evidence_need = ["applicable_public_before_after_observation"]
            elif verified.get("admissible_candidates"):
                # Should be covered by top tie/selection; conservative fallback.
                outcome = "ABSTAIN"
                reason = "no_unique_reconsideration_decision"
                evidence_need = ["discriminating_public_observation"]
            else:
                outcome = "REQUEST_EVIDENCE"
                reason = "no_verified_replacement_candidate_from_available_public_evidence"
                evidence_need = ["applicable_public_before_after_observation"]

        outcome_record = {
            "decision_id": "dec-" + uuid.uuid4().hex[:16],
            "outcome": outcome,
            "reason": reason,
            "evidence_need": evidence_need,
            "conflict_id": work["conflict"].get("conflict_id"),
            "evidence_id": work["conflict"].get("evidence_id"),
            "evidence_digest": evidence_digest,
            "context_key": context,
            "evidence_ids": evidence_ids,
            "prior_commitment": copy.deepcopy(prior),
            "prior_key": prior_key,
            "prior_evaluation": copy.deepcopy(prior_eval),
            "selected_candidate_id": selected_id,
            "selected_candidate": copy.deepcopy(selected_eval),
            "rejected_alternatives": [
                ev for ev in evaluations
                if ev["candidate_id"] != selected_id
            ],
            "candidates": [
                {k: v for k, v in ev.items() if k != "hypothesis"}
                for ev in evaluations
            ],
            "selection": copy.deepcopy(selection),
            "assessment": copy.deepcopy(assessment),
            "generation_trace": copy.deepcopy(work.get("generation_trace")),
            "operation": "reconsider",
            "hrl_status": selection.get("hrl_status"),
            "hrl_trace": copy.deepcopy(selection.get("hrl_trace")),
            "policy": {
                "evidence_weight": ("count of independent distinct public "
                                    "evidence content/context items; no invented "
                                    "reliability score or source-trust input"),
                "corroboration_threshold": self.required_corroboration,
                "newer_evidence_auto_wins": False,
                "older_evidence_unconditionally_protected": False,
                "candidate_need_not_satisfy_all_incompatible_observations": True,
            },
            "committed": False,
            "commitment_changed": False,
        }
        work["reconsideration"] = outcome_record
        return outcome_record

    def _apply_retract_native(self, r12_clone, prior, tokens=None):
        hyp = prior["schema"]
        if tokens is None:
            tokens = tokens_for_schema(hyp)
        result = r12_clone.retract(list(tokens))
        if result.get("status") != "retracted":
            raise TransactionError(
                f"native R12 retract failed for prior commitment: {result}")
        return result

    def _commit_alternative_native(self, r12_clone, selected_eval,
                                   applicable_records, conflict):
        hyp = selected_eval["hypothesis"]
        matching_exps = []
        for record in applicable_records:
            if len(record["tokens"]) != int(hyp["length"]):
                continue
            verifier = self.r12_mod.ObservableVerifier()
            verify = verifier.verify(hyp, [evidence_experience(record)])
            if verify.get("status") == "verified":
                matching_exps.append(evidence_experience(record))
        if not matching_exps:
            raise TransactionError(
                "selected alternative has no verified supporting public experience")
        spec = {
            "length": int(hyp["length"]),
            "roles": list(hyp.get("roles") or r12_clone.roles),
            "role_positions": {str(k): int(v)
                               for k, v in (hyp.get("role_positions") or {}).items()},
        }
        # Reuse R12 native candidate verification/commit path. Selector is omitted
        # because the reconsideration policy already selected this single candidate
        # from the evidence-constrained admissible set; no HRL choice is forced here.
        report = r12_clone.discover_fixed(
            [spec], matching_exps, selector=None,
            selector_name="nexus173b_commit_selected_verified_candidate",
            case_id=f"nexus173b:{conflict['conflict_id']}")
        new_key = schema_key_str(self.r12_mod, schema_to_hypothesis(hyp))
        # discover_fixed builds open_tokens from the matching experience; verify
        # the committed schema matches the selected hypothesis signature.
        committed = None
        for schema in r12_clone.schemas.values():
            if schema_key_str(self.r12_mod, schema) == new_key:
                committed = schema
                break
        if committed is None:
            # open_tokens key may differ by numerical string normalization; check signature
            for schema in r12_clone.schemas.values():
                if hypothesis_signature(schema_to_hypothesis(schema)) == selected_eval["signature"]:
                    committed = schema
                    break
        if committed is None:
            raise TransactionError(
                "native R12 discover_fixed did not commit selected candidate; "
                f"report={report}")
        return {
            "new_schema_key": schema_key_str(self.r12_mod, committed),
            "committed_schema": copy.deepcopy(committed),
            "native_report": copy.deepcopy(report),
        }

    def _commit_outcome_transaction(self, work):
        outcome_record = copy.deepcopy(work["reconsideration"])
        prior = outcome_record.get("prior_commitment")
        selected_eval = outcome_record.get("selected_candidate")
        applicable = work.get("unique_evidence_records") or []
        conflict = work["conflict"]
        candidate_r12 = copy.deepcopy(self.r12)
        candidate_state = copy.deepcopy(self.state)
        # Keep candidate_* in sync during mutation.
        native_commit = None
        new_schema_key = None
        prior_key = outcome_record.get("prior_key")
        try:
            if outcome_record["outcome"] == "REVISE":
                if not prior or not selected_eval:
                    raise TransactionError("REVISE requires prior and selected alternative")
                if self._matching_schemas(conflict["tokens"]):
                    native_commit = self._apply_retract_native(
                        candidate_r12, prior, tokens=conflict["tokens"])
                commit = self._commit_alternative_native(
                    candidate_r12, selected_eval, applicable, conflict)
                new_schema_key = commit["new_schema_key"]
                native_commit = {"retract": native_commit, "commit": commit}
                outcome_record["commitment_changed"] = True
                candidate_state["commitment_status"][str(prior_key)] = SUPERSEDED
                candidate_state["unresolved"].pop(str(prior_key), None)
                candidate_state["commitment_status"][new_schema_key] = ACTIVE
                candidate_state["commitment_history"].append({
                    "action": "REVISE",
                    "decision_id": outcome_record["decision_id"],
                    "prior": copy.deepcopy(prior),
                    "new_schema_key": new_schema_key,
                    "new_schema": copy.deepcopy(selected_eval["hypothesis"]),
                    "native_commit": copy.deepcopy(native_commit),
                    "provenance_evidence_ids": outcome_record["evidence_ids"],
                })
                ctxs = candidate_state["commitment_contexts"].setdefault(
                    str(prior_key), [conflict.get("context_key", "default")])
                for ctx in ctxs:
                    self._record_context_in_state(candidate_state, new_schema_key, ctx)
                self._record_context_in_state(
                    candidate_state, new_schema_key,
                    conflict.get("context_key", "default"))
            elif outcome_record["outcome"] == "RETRACT":
                if not prior:
                    raise TransactionError("RETRACT requires prior commitment")
                if self._matching_schemas(conflict["tokens"]):
                    native_commit = self._apply_retract_native(
                        candidate_r12, prior, tokens=conflict["tokens"])
                candidate_state["commitment_status"][str(prior_key)] = RETRACTED
                candidate_state["unresolved"].pop(str(prior_key), None)
                candidate_state["retractions"].append({
                    "decision_id": outcome_record["decision_id"],
                    "prior_key": prior_key,
                    "prior": copy.deepcopy(prior),
                    "native_retract": copy.deepcopy(native_commit),
                    "provenance_evidence_ids": outcome_record["evidence_ids"],
                })
                candidate_state["commitment_history"].append({
                    "action": "RETRACT",
                    "decision_id": outcome_record["decision_id"],
                    "prior": copy.deepcopy(prior),
                    "provenance_evidence_ids": outcome_record["evidence_ids"],
                })
                outcome_record["commitment_changed"] = True
            elif outcome_record["outcome"] == "RETAIN":
                if prior_key:
                    candidate_state["commitment_status"][str(prior_key)] = ACTIVE
                    candidate_state["unresolved"].pop(str(prior_key), None)
                candidate_state["commitment_history"].append({
                    "action": "RETAIN",
                    "decision_id": outcome_record["decision_id"],
                    "prior": copy.deepcopy(prior),
                    "provenance_evidence_ids": outcome_record["evidence_ids"],
                })
            elif outcome_record["outcome"] in ("ABSTAIN", "REQUEST_EVIDENCE"):
                if prior_key:
                    candidate_state["commitment_status"][str(prior_key)] = UNRESOLVED
                    candidate_state["unresolved"][str(prior_key)] = {
                        "decision_id": outcome_record["decision_id"],
                        "status": UNRESOLVED,
                        "unquestionable_fact": False,
                        "reason": outcome_record["reason"],
                        "evidence_need": list(outcome_record["evidence_need"]),
                    }
                candidate_state["commitment_history"].append({
                    "action": outcome_record["outcome"],
                    "decision_id": outcome_record["decision_id"],
                    "prior": copy.deepcopy(prior),
                    "provenance_evidence_ids": outcome_record["evidence_ids"],
                })
            else:
                raise TransactionError(f"unsupported outcome: {outcome_record['outcome']}")
            candidate_state["transaction_sequence"] = (
                int(candidate_state.get("transaction_sequence", 0)) + 1)
            outcome_record.update({
                "committed": True,
                "native_commit": copy.deepcopy(native_commit),
                "new_schema_key": new_schema_key,
                "transaction_sequence": candidate_state["transaction_sequence"],
            })
            candidate_state["decisions"].append(outcome_record)
            # Update conflict record status in state history.
            for conflict_rec in candidate_state["conflicts"]:
                if conflict_rec.get("conflict_id") == conflict.get("conflict_id"):
                    conflict_rec["status"] = outcome_record["outcome"]
                    conflict_rec["decision_id"] = outcome_record["decision_id"]
            # Build candidate bundle and atomically persist before in-memory swap.
            body = {
                "state_version": STATE_VERSION,
                "runtime_version": VERSION,
                "r12_journal": candidate_r12.journal(),
                "state": candidate_state,
            }
            body["integrity_sha256"] = sha256_obj(body)
            if self.state_path is not None:
                self._atomic_write_json(self.state_path, body)
            # Only after successful persistence swap in memory. Do not mutate
            # the persisted state after the integrity hash was computed.
            self.r12 = candidate_r12
            self.state = candidate_state
            return copy.deepcopy(outcome_record)
        except Exception as exc:
            # No in-memory assignment happened; old self.r12/self.state intact.
            if isinstance(exc, ReconsiderationError):
                raise
            raise TransactionError(f"reconsideration transaction failed: {exc}") from exc

    def _record_context_in_state(self, state, key_text, ctx):
        lst = state["commitment_contexts"].setdefault(str(key_text), [])
        if ctx not in lst:
            lst.append(ctx)

    def _run_reconsideration_cycle(self, conflict):
        work = {"conflict": copy.deepcopy(conflict)}
        catalog = self._operation_catalog()
        op_state = {"conflict": work["conflict"]}
        failed = set()
        events = []
        max_steps = len(catalog) + 2
        for step in range(max_steps):
            if "committed" in op_state:
                break
            name = None
            planner_trace = None
            if self.mode == "native_reconsideration_hrl":
                try:
                    plan = self.hrl.plan_operation(
                        catalog, op_state, failed, "committed",
                        174100 + step, f"{conflict['conflict_id']}:{step}")
                    planner_trace = plan
                    name = plan.get("selected")
                    if name is None:
                        # Planner has no selection/ready operation: do not force a
                        # hidden HRL claim; use deterministic dependency order for
                        # integrity, and record the limitation explicitly.
                        ready_names = plan.get("ready") or []
                        if ready_names:
                            name = ready_names[0]
                        else:
                            name = self._next_policy_operation(catalog, op_state, failed)
                        planner_trace = dict(plan, policy_order_fallback=name,
                                             note=("HRL planner had no unique selection; "
                                                   "operation ordering fallback is policy "
                                                   "coordination, not evidence/outcome choice"))
                except HRLUnavailableError as exc:
                    return self._fail_cycle(conflict, "HRL_UNAVAILABLE", str(exc))
            else:
                name = self._next_policy_operation(catalog, op_state, failed)
            if name is None:
                return self._fail_cycle(conflict, "NO_OPERATION_READY",
                                        "operation dependency graph stalled")
            try:
                result = self._run_operation(name, work)
                if name == "reconsider":
                    outcome_record = work["reconsideration"]
                    op_state["reconsideration"] = {
                        "decision_id": outcome_record["decision_id"],
                        "outcome": outcome_record["outcome"],
                    }
                elif name == "commit_update":
                    op_state["committed"] = True
                else:
                    op_state[name] = True
                    if name == "assess_evidence":
                        op_state["assessment"] = True
                    elif name == "generate_alternatives":
                        op_state["alternatives"] = True
                    elif name == "verify_alternatives":
                        op_state["verified"] = True
                    elif name == "contextualize_evidence":
                        op_state["contextualized"] = True
                    elif name == "deduplicate_evidence":
                        op_state["unique_evidence"] = True
                events.append({
                    "operation": name,
                    "status": "completed",
                    "planner": planner_trace,
                    "result_summary": ({"candidate_count": result.get("candidate_count")}
                                       if isinstance(result, dict)
                                       else None),
                })
            except Exception as exc:
                failed.add(name)
                events.append({"operation": name, "status": "failed",
                               "error": f"{type(exc).__name__}: {exc}",
                               "planner": planner_trace})
                return self._fail_cycle(conflict, "OPERATION_FAILED",
                                        f"{name}: {type(exc).__name__}: {exc}")
        if "committed" not in op_state:
            return self._fail_cycle(conflict, "CYCLE_INCOMPLETE",
                                    "cycle did not reach commit_update")
        final_decisions = self.state.get("decisions") or []
        decision = final_decisions[-1] if final_decisions else work.get("reconsideration")
        if decision is not None:
            decision = copy.deepcopy(decision)
            decision["operation_events"] = events
            decision["planner_mode"] = self.mode
            decision["hrl_status"] = self.hrl.status
            decision["hrl_calls_observed"] = self.hrl.calls()
        return decision

    def _next_policy_operation(self, catalog, op_state, failed):
        for name, required, produced in catalog:
            if name in failed or produced in op_state:
                continue
            if all(req in op_state for req in required):
                return name
        return None

    def _fail_cycle(self, conflict, status, detail):
        return {
            "decision_id": "dec-" + uuid.uuid4().hex[:16],
            "outcome": "ABSTAIN",
            "reason": f"reconsideration_cycle_{status}",
            "detail": detail,
            "conflict_id": conflict.get("conflict_id"),
            "evidence_need": ["native_reconsideration_cycle_integrity"],
            "committed": False,
            "commitment_changed": False,
            "cycle_status": status,
            "hrl_status": self.hrl.status,
        }

    # ------------------------------------------------------------------
    # Query API
    # ------------------------------------------------------------------
    def query(self, tokens, context="default"):
        if not isinstance(tokens, list):
            raise EvidenceIntegrityError("tokens must be a list")
        matches = self._matching_schemas(tokens)
        if not matches:
            # Check if this token sequence matches a recorded retraction.
            for retract in self.r12.retractions:
                if list(retract.get("tokens") or []) == list(tokens):
                    return {
                        "commitment_status": RETRACTED,
                        "status": "no_commitment",
                        "reason": "commitment_retracted",
                        "unquestionable_fact": False,
                        "event": None,
                    }
            return {
                "commitment_status": "ABSENT",
                "status": "no_commitment",
                "reason": "no_matching_commitment",
                "unquestionable_fact": False,
                "event": None,
            }
        unresolved_matches = []
        for schema in matches:
            key = schema_key_str(self.r12_mod, schema)
            if (key in self.state["unresolved"]
                    or self.state["commitment_status"].get(key) == UNRESOLVED):
                unresolved_matches.append((schema, key))
        if unresolved_matches:
            _, key = unresolved_matches[0]
            info = self.state["unresolved"].get(key, {})
            return {
                "commitment_status": UNRESOLVED,
                "status": "unresolved_commitment",
                "reason": "commitment_is_unresolved_not_unquestionable_fact",
                "unquestionable_fact": False,
                "evidence_need": list(info.get("evidence_need") or
                                      ["distinguishing_public_observation"]),
                "event": None,
                "schema_key": key,
            }
        result = self.r12.predict_sentence(tokens)
        if result.get("status") == "ok":
            return {
                "commitment_status": ACTIVE,
                "status": "ok",
                "unquestionable_fact": True,
                "event": result.get("event"),
                "reason": None,
            }
        return {
            "commitment_status": "ABSENT_OR_UNRESOLVED",
            "status": result.get("status", "no_commitment"),
            "reason": result.get("reason"),
            "unquestionable_fact": False,
            "event": None,
            "evidence_need": result.get("evidence_need"),
        }

    def status_summary(self):
        return {
            "runtime_version": VERSION,
            "mode": self.mode,
            "state_path": str(self.state_path) if self.state_path else None,
            "hrl_status": self.hrl.status,
            "hrl_enabled": self.hrl.enabled,
            "cognitive_content_digest": self.cognitive_content_digest(),
            "active_schema_count": len(self.r12.schemas),
            "conflict_count": len(self.r12.conflicts),
            "retraction_count": len(self.r12.retractions),
            "decision_count": len(self.state.get("decisions", [])),
            "unresolved_count": len(self.state.get("unresolved", {})),
            "transaction_sequence": self.state.get("transaction_sequence", 0),
        }
