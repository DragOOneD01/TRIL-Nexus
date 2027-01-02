# NEXUS-173-C-R1 — Test Revision

**Revision version:** `NEXUS-173-C-R1`  
**Parent:** `NEXUS-173-C` staged at `D:\TRIL-Storage\Staging\NEXUS-173-C` (preserved unchanged)  
**Staging location:** `D:\TRIL-Storage\Staging\NEXUS-173-C-R1\`  
**Intended repository-relative path after authorization:** `NEXUS-173-C-R1/` (not installed).

## Owner-reported failure

At owner test execution, `test_01_provenance_store_in_memory_persistence_and_integrity` failed at:

```
self.assertIsNone(clone.get_record("dec-test-1"))
AssertionError: {'decision_id': 'dec-test-1', 'selected_outcome': 'REVISE'} is not None
```

Cause: `DecisionProvenanceStore.remove_record_isolated()` returns a new isolated clone and does not mutate its receiver. The test ignored the returned clone. This was a test-code defect, not a native provenance implementation failure. Per immutability/versioning rules, the delivered `NEXUS-173-C` file was not edited.

## Change in R1

- New file: `test_dev_r1.py` (versioned, outside old stage).
- It imports the preserved NEXUS-173-C implementation and base test suite from `D:\TRIL-Storage\Staging\NEXUS-173-C` (or `NEXUS_173C_ROOT`).
- It overrides only `test_01_provenance_store_in_memory_persistence_and_integrity` with:
  `clone = clone.remove_record_isolated("dec-test-1")`.
- All other inherited tests are unchanged and run against the preserved NEXUS-173-C implementation.
- No NEXUS-173-C implementation/config/fixture/schema/report file was modified.

## Status

- Revision completeness: `AUTHORED_FOR_REVIEW`
- Owner-run rerun after this fix: `NOT_RUN` (author forbidden to execute)
- Prior owner-run result: one test failure reported; other test outcomes were not reported in the supplied output.
- Experimental PASS: `NOT_CLAIMED`
- Cognitive capability promotion: `NONE`
- NEXUS-173-B / frozen baseline / M1-R2 / active repository modifications: `NONE`

## Owner rerun command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R1\test_dev_r1.py'
```
