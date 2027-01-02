# NEXUS-173-C-R2 — R1 Static Review

**Scope:** static inspection of `NEXUS-173-C-R1` against preserved `NEXUS-173-C`; no execution by author.  
**Result:** correction addresses the original test defect and does not change cognitive behavior or weaken acceptance; owner runtime rerun is still required.

## 1. Original defect observed by owner

Owner test run of the delivered C suite reported:

```
FAIL: test_01_provenance_store_in_memory_persistence_and_integrity
  File "...NEXUS-173-C\test_dev.py", line 132
    self.assertIsNone(clone.get_record("dec-test-1"))
AssertionError: {'decision_id': 'dec-test-1', 'selected_outcome': 'REVISE'} is not None
```

Cause in preserved `NEXUS-173-C/decision_provenance.py`:

- `DecisionProvenanceStore.remove_record_isolated(decision_id)` returns a **new isolated clone** with that record removed; it does not mutate the receiver.
- Preserved `NEXUS-173-C/test_dev.py` called `clone.remove_record_isolated("dec-test-1")` and discarded the return value, then asserted on the unchanged original `clone`.

This is a test-code usage defect, not a failure of the provenance store's removal semantics.

## 2. R1 correction

R1 is preserved at `D:\TRIL-Storage\Staging\NEXUS-173-C-R1\`:

- `test_dev_r1.py` loads the preserved base `NEXUS-173-C/test_dev.py` under a private module name and imports the preserved C implementation.
- It subclasses the base test class and overrides **only** `test_01_provenance_store_in_memory_persistence_and_integrity`.
- Corrected line:
  `clone = clone.remove_record_isolated("dec-test-1")`
- The test still checks:
  - removed clone returns `None` for `dec-test-1`;
  - original store still has `dec-test-1`;
  - persisted store loads from disk and tamper raises `ProvenanceError`.
- All other inherited tests remain unchanged and run against the preserved C implementation.
- The imported base test class/module is deleted from R1 module globals so unittest does not also collect the old failing method.

## 3. Invariants verified statically

| Check | Finding |
|---|---|
| Addresses original defect | Yes: uses returned isolated clone before asserting `None`. |
| Cognitive behavior changed | No: no NEXUS-173-C implementation file edited; R1 only test wrapper. |
| Acceptance criterion weakened | No: both assertions remain; no skipTest; tamper test remains. |
| Genuine failure converted to passing | No: this was a test API misuse; store semantics preserved and isolated copy behavior still asserted. |
| Original and corrected test preserved | Yes: `NEXUS-173-C/test_dev.py` unchanged; `NEXUS-173-C-R1/test_dev_r1.py` separate versioned file. |
| NEXUS-173-B / frozen baseline / M1-R2 modified | No. |
| Repository modified | No. |
| Owner rerun evidence | Not present yet; Stage 1 runs B regression, R1 corrected suite and R2 static tests and records logs. |

## 4. Static review verdict

- **Correction validity:** `STATIC_REVIEW_PASS`.
- **Runtime rerun status:** `NOT_EVIDENCED_IN_ARTIFACTS`; pending Stage 1 owner execution.
- **Acceptance unchanged:** confirmed by source comparison; no claim of runtime PASS is made here.

## 5. Completion evidence required

Stage 1 (`validation_runner.py --stage 1`) must record return codes 0 for:

1. preserved NEXUS-173-B `test_dev.py` regression;
2. `NEXUS-173-C-R1/test_dev_r1.py` corrected suite;
3. R2 static validation tests.

Any failure is a blocker to consolidation; the old C test output remains historically preserved and is not silently rewritten.
