#!/usr/bin/env python3
"""NEXUS-173-C-R1 development test runner (test-only revision).

The delivered NEXUS-173-C files are preserved unchanged. This revision imports
the existing implementation/test suite from the base NEXUS-173-C staging (or
NEXUS_173C_ROOT) and overrides only the test that used the return value of
DecisionProvenanceStore.remove_record_isolated incorrectly. Not executed by the
author; owner reruns it separately.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

# Resolve the unchanged base implementation/test suite.
BASE_ROOT = Path(os.environ.get(
    "NEXUS_173C_ROOT", r"D:\TRIL-Storage\Staging\NEXUS-173-C"))
if not (BASE_ROOT / "test_dev.py").is_file():
    raise SystemExit(f"NEXUS-173-C base test suite not found: {BASE_ROOT / 'test_dev.py'}")
if str(BASE_ROOT) not in sys.path:
    sys.path.insert(0, str(BASE_ROOT))

# Load the delivered base test module under a private name so only the R1
# subclass below is collected by unittest.
_spec = importlib.util.spec_from_file_location(
    "_nexus173c_base_test_dev", str(BASE_ROOT / "test_dev.py"))
if _spec is None or _spec.loader is None:
    raise SystemExit("cannot load NEXUS-173-C base test suite")
_base_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base_mod)

# Imports used only by the corrected override.
from decision_provenance import DecisionProvenanceStore, ProvenanceError  # noqa: E402


class NEXUS173CR1DevTests(_base_mod.NEXUS173CDevTests):
    """Base dev suite with the remove_record_isolated return-value test fixed."""

    def test_01_provenance_store_in_memory_persistence_and_integrity(self):
        store = DecisionProvenanceStore(None)
        record = {"decision_id": "dec-test-1", "selected_outcome": "REVISE"}
        self.assertEqual(store.record_decision(record, {"snapshot": True}),
                         "dec-test-1")
        self.assertEqual(store.get_record("dec-test-1")["selected_outcome"],
                         "REVISE")
        self.assertEqual(store.get_snapshot("dec-test-1"), {"snapshot": True})
        clone = store.clone_isolated()
        # remove_record_isolated returns a new isolated clone; it does not
        # mutate the receiver. Assign the returned clone before asserting.
        clone = clone.remove_record_isolated("dec-test-1")
        self.assertIsNone(clone.get_record("dec-test-1"))
        self.assertIsNotNone(store.get_record("dec-test-1"))

        path = Path(self.tmp.name) / "provenance.json"
        store.record_decision({"decision_id": "dec-persist-1",
                               "selected_outcome": "RETAIN"})
        store.save(path)
        loaded = DecisionProvenanceStore(path)
        self.assertTrue(loaded.loaded_from_disk)
        self.assertIsNotNone(loaded.get_record("dec-persist-1"))
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["records"]["dec-persist-1"]["selected_outcome"] = "TAMPERED"
        path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(ProvenanceError):
            DecisionProvenanceStore(path)


# Do not leave the imported base class/module reachable as TestCase attributes
# of this module; otherwise unittest would also collect the old failing test.
del _base_mod
del _spec


if __name__ == "__main__":
    unittest.main(verbosity=2)
