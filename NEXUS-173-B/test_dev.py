#!/usr/bin/env python3
"""NEXUS-173-B development test suite (implementation preparation only).

Not executed by the author. Owner can run later with the command in
RUN_INSTRUCTIONS.md. Tests use only public development observations and a
temporary state directory; no sealed/gold material is created or read.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from classical_reference import ClassicalTruthMaintenanceReference
from controls import CONTROL_CONFIGS, list_controls, make_native_runtime, run_control
from evaluation_interface import run_public_request, validate_public_request
from reconsideration_runtime import (
    ACTIVE,
    HRLFrontierIntegration,
    HRLUnavailableError,
    ReconsiderationRuntime,
    RETRACTED,
    UNRESOLVED,
    EvidenceIntegrityError,
)

REPO_ROOT = Path(r"F:\Project Wall-E\components\TRIL-Nexus")


def old_states(giver, receiver, item, qty):
    return (
        {giver: {item: qty + 3}, receiver: {item: 1}},
        {giver: {item: 3}, receiver: {item: 1 + qty}},
    )


def reversed_states(giver, receiver, item, qty):
    return (
        {giver: {item: 1}, receiver: {item: qty + 3}},
        {giver: {item: 1 + qty}, receiver: {item: 3}},
    )


def obs(evidence_id, tokens, before, after, context="default"):
    return {
        "evidence_id": evidence_id,
        "observation_type": "before_after_world_state",
        "tokens": list(tokens),
        "before": copy.deepcopy(before),
        "after": copy.deepcopy(after),
        "context": context,
    }


def experience(evidence_id, tokens, before, after, context="default"):
    return {
        "evidence_id": evidence_id,
        "tokens": list(tokens),
        "before": copy.deepcopy(before),
        "after": copy.deepcopy(after),
        "context": context,
    }


def make_runtime(tmpdir, mode="D"):
    state = Path(tmpdir) / "runtime_state.json"
    return ReconsiderationRuntime(
        REPO_ROOT, state_path=state, mode=mode, required_corroboration=2)


class DevReconsiderationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        if not REPO_ROOT.is_dir():
            self.skipTest(f"frozen baseline repo root not available: {REPO_ROOT}")

    def _bootstrap_one(self, runtime, token_word="gave"):
        before, after = old_states("ann", "bob", "apples", 2)
        tokens = ["ann", token_word, "bob", "2", "apples"]
        exp = experience("dev-boot-1", tokens, before, after)
        return runtime.bootstrap_from_experiences([exp], use_hrl=False), tokens

    def _bootstrap_two(self, runtime):
        b1, a1 = old_states("ann", "bob", "apples", 2)
        b2, a2 = old_states("cat", "dan", "pears", 4)
        e1 = experience("boot-1", ["ann", "gave", "bob", "2", "apples"], b1, a1)
        e2 = experience("boot-2", ["cat", "gave", "dan", "4", "pears"], b2, a2)
        return runtime.bootstrap_from_experiences([e1, e2], use_hrl=False)

    def test_01_bootstrap_and_active_query(self):
        rt = make_runtime(self.tmp.name, mode="D")
        report, tokens = self._bootstrap_one(rt)
        self.assertGreaterEqual(report["schema_count"], 1)
        result = rt.query(tokens)
        self.assertEqual(result["commitment_status"], ACTIVE)
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["unquestionable_fact"])
        self.assertEqual(result["event"]["lose"], "ann")
        self.assertEqual(result["event"]["gain"], "bob")

    def test_02_sufficient_corrective_evidence_revises(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_one(rt)
        b1, a1 = reversed_states("ann", "bob", "apples", 2)
        b2, a2 = reversed_states("cat", "dan", "pears", 4)
        r1 = rt.process_observation(obs(
            "corr-1", ["ann", "gave", "bob", "2", "apples"], b1, a1))
        # One correction against one old observation is an unresolved tie.
        self.assertIn(r1["outcome"], ("ABSTAIN", "REQUEST_EVIDENCE"))
        r2 = rt.process_observation(obs(
            "corr-2", ["cat", "gave", "dan", "4", "pears"], b2, a2))
        self.assertEqual(r2["outcome"], "REVISE")
        # Revised commitment must now reflect the corroborated corrective evidence.
        q = rt.query(["ann", "gave", "bob", "2", "apples"])
        self.assertEqual(q["commitment_status"], ACTIVE)
        self.assertEqual(q["event"]["lose"], "bob")
        self.assertEqual(q["event"]["gain"], "ann")
        # Prior conflict/decision provenance is retained.
        self.assertTrue(rt.state["decisions"])
        self.assertTrue(rt.state["commitment_history"])
        self.assertTrue(rt.r12.retractions)

    def test_03_misleading_feedback_retained(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_two(rt)
        b, a = reversed_states("ann", "bob", "apples", 2)
        r = rt.process_observation(obs(
            "mislead-1", ["ann", "gave", "bob", "2", "apples"], b, a))
        self.assertEqual(r["outcome"], "RETAIN")
        q = rt.query(["ann", "gave", "bob", "2", "apples"])
        self.assertEqual(q["commitment_status"], ACTIVE)
        self.assertEqual(q["event"]["lose"], "ann")
        self.assertEqual(q["event"]["gain"], "bob")

    def test_04_insufficient_conflicting_evidence_abstains_unresolved(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_one(rt)
        b, a = reversed_states("ann", "bob", "apples", 2)
        r = rt.process_observation(obs(
            "conflict-1", ["ann", "gave", "bob", "2", "apples"], b, a))
        self.assertEqual(r["outcome"], "ABSTAIN")
        q = rt.query(["ann", "gave", "bob", "2", "apples"])
        self.assertEqual(q["commitment_status"], UNRESOLVED)
        self.assertFalse(q["unquestionable_fact"])
        self.assertEqual(q["status"], "unresolved_commitment")

    def test_05_ambiguous_observation_requests_evidence(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_one(rt)
        ambiguous = obs(
            "ambig-1", ["ann", "gave", "bob", "2", "apples"],
            {"ann": {"apples": 2, "pears": 2}, "bob": {}},
            {"ann": {"apples": 1, "pears": 1}, "bob": {}})
        r = rt.process_observation(ambiguous)
        self.assertEqual(r["outcome"], "REQUEST_EVIDENCE")
        self.assertFalse(r["cognitive_change"])
        q = rt.query(["ann", "gave", "bob", "2", "apples"])
        self.assertEqual(q["commitment_status"], ACTIVE)

    def test_06_unrelated_knowledge_preserved_across_revision(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_one(rt)
        b6, a6 = old_states("ann", "bob", "apples", 2)
        longer_tokens = ["ann", "gave", "bob", "2", "apples", "extra"]
        exp6 = experience("boot-len6", longer_tokens, b6, a6)
        rt.bootstrap_from_experiences([exp6], use_hrl=False)
        before_q = rt.query(longer_tokens)
        self.assertEqual(before_q["commitment_status"], ACTIVE)
        b1, a1 = reversed_states("ann", "bob", "apples", 2)
        b2, a2 = reversed_states("cat", "dan", "pears", 4)
        rt.process_observation(obs("corr-1", ["ann", "gave", "bob", "2", "apples"], b1, a1))
        r = rt.process_observation(obs("corr-2", ["cat", "gave", "dan", "4", "pears"], b2, a2))
        self.assertEqual(r["outcome"], "REVISE")
        after_q = rt.query(longer_tokens)
        self.assertEqual(after_q["commitment_status"], ACTIVE)
        self.assertEqual(after_q["event"], before_q["event"])

    def test_07_cold_reload_retains_revision_and_digest(self):
        rt = make_runtime(self.tmp.name, mode="D")
        self._bootstrap_one(rt)
        b1, a1 = reversed_states("ann", "bob", "apples", 2)
        b2, a2 = reversed_states("cat", "dan", "pears", 4)
        rt.process_observation(obs("corr-1", ["ann", "gave", "bob", "2", "apples"], b1, a1))
        r = rt.process_observation(obs("corr-2", ["cat", "gave", "dan", "4", "pears"], b2, a2))
        self.assertEqual(r["outcome"], "REVISE")
        digest = rt.cognitive_content_digest()
        rt2 = ReconsiderationRuntime(
            REPO_ROOT, state_path=rt.state_path, mode="D")
        rt2.load_state(rt.state_path)
        self.assertEqual(rt2.cognitive_content_digest(), digest)
        q = rt2.query(["ann", "gave", "bob", "2", "apples"])
        self.assertEqual(q["commitment_status"], ACTIVE)
        self.assertEqual(q["event"]["lose"], "bob")
        self.assertTrue(rt2.state["decisions"])
        self.assertTrue(rt2.state["conflicts"])

    def test_08_duplicate_evidence_no_duplicate_cognition(self):
        rt = make_runtime(self.tmp.name, mode="D")
        before, after = old_states("ann", "bob", "apples", 2)
        tokens = ["ann", "gave", "bob", "2", "apples"]
        exp = experience("dup-boot", tokens, before, after)
        rt.bootstrap_from_experiences([exp], use_hrl=False)
        sequence = rt.state["transaction_sequence"]
        decisions = len(rt.state["decisions"])
        r1 = rt.process_observation(obs("dup-boot", tokens, before, after))
        self.assertTrue(r1["duplicate"])
        self.assertFalse(r1["cognitive_change"])
        r2 = rt.process_observation(obs("dup-copy", tokens, before, after))
        self.assertTrue(r2["duplicate"])
        self.assertFalse(r2["cognitive_change"])
        self.assertEqual(rt.state["transaction_sequence"], sequence)
        self.assertEqual(len(rt.state["decisions"]), decisions)

    def test_09_evidence_integrity_and_gold_rejection(self):
        rt = make_runtime(self.tmp.name, mode="D")
        with self.assertRaises(EvidenceIntegrityError):
            rt.process_observation({
                "evidence_id": "bad-gold",
                "tokens": ["a", "gave", "b", "1", "x"],
                "before": {}, "after": {},
                "gold_answer": "secret",
            })
        with self.assertRaises(EvidenceIntegrityError):
            validate_public_request({"action": "query", "tokens": ["x"],
                                     "expected_answer": "nope"})

    def test_10_controls_and_classical_reference_separation(self):
        controls = list_controls()
        self.assertEqual(set(controls.keys()), {"A", "B", "C", "D", "E", "F"})
        b_old, a_old = old_states("ann", "bob", "apples", 2)
        b1, a1 = reversed_states("ann", "bob", "apples", 2)
        b2, a2 = reversed_states("cat", "dan", "pears", 4)
        public_case = {
            "context": "default",
            "bootstrap_experiences": [experience(
                "ctl-boot", ["ann", "gave", "bob", "2", "apples"],
                b_old, a_old)],
            "observations": [
                obs("ctl-c1", ["ann", "gave", "bob", "2", "apples"], b1, a1),
                obs("ctl-c2", ["cat", "gave", "dan", "4", "pears"], b2, a2),
            ],
            "queries": [["ann", "gave", "bob", "2", "apples"]],
        }
        state_d = Path(self.tmp.name) / "control_d_state.json"
        result_d = run_control("D", public_case, REPO_ROOT, state_path=state_d)
        self.assertTrue(result_d["native"])
        self.assertEqual(result_d["last_decision"]["outcome"], "REVISE")
        reference = run_control("E", public_case, REPO_ROOT)
        self.assertFalse(reference["native"])
        self.assertTrue(reference["separate_from_native_learner"])
        self.assertIn(reference["reference_result"]["outcome"],
                      ("RETAIN", "RETRACT", "REVISE", "ABSTAIN", "REQUEST_EVIDENCE"))

    def test_11_evaluation_interface_public_only(self):
        rt = make_runtime(self.tmp.name, mode="D")
        before, after = old_states("ann", "bob", "apples", 2)
        tokens = ["ann", "gave", "bob", "2", "apples"]
        exp = experience("eval-boot", tokens, before, after)
        r = run_public_request(rt, {
            "action": "bootstrap",
            "experiences": [exp],
            "use_hrl": False,
        })
        self.assertEqual(r["action"], "bootstrap")
        self.assertTrue(r["result"]["schema_count"] >= 1)
        q = run_public_request(rt, {"action": "query", "tokens": tokens})
        self.assertEqual(q["result"]["commitment_status"], ACTIVE)
        with self.assertRaises(EvidenceIntegrityError):
            run_public_request(rt, {"action": "observe",
                                    "observation": {**exp, "gold": "x"}})

    def test_12_hrl_missing_checkpoints_fails_closed(self):
        missing = Path(self.tmp.name) / "missing-checkpoints"
        hrl = HRLFrontierIntegration(
            REPO_ROOT, checkpoints_dir=missing, enabled=True)
        with self.assertRaises(HRLUnavailableError):
            hrl.initialize()
        self.assertIn("MISSING", hrl.status)

    def test_13_classical_reference_no_native_import_required(self):
        prior = {
            "length": 5,
            "roles": ["lose", "gain", "object", "quantity"],
            "role_positions": {"lose": 0, "gain": 2, "object": 4, "quantity": 3},
            "open_positions": [1],
            "open_tokens": {"1": "gave"},
        }
        b1, a1 = reversed_states("ann", "bob", "apples", 2)
        b2, a2 = reversed_states("cat", "dan", "pears", 4)
        reference = ClassicalTruthMaintenanceReference(required_corroboration=2)
        result = reference.evaluate({
            "prior_schema": prior,
            "prior_contexts": ["default"],
            "observations": [
                obs("r-1", ["ann", "gave", "bob", "2", "apples"], b1, a1),
                obs("r-2", ["cat", "gave", "dan", "4", "pears"], b2, a2),
            ],
        })
        self.assertTrue(result["separate_from_native_learner"])
        self.assertEqual(result["outcome"], "REVISE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
