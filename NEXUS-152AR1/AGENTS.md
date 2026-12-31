# NEXUS-152AR1

Fix for NEXUS-152A static inventory false-negative check. Root instructions
apply; NEXUS-152A and all earlier artifacts/runs read-only.

- NEXUS-152A only failure: `all_expected_symbols_present=False` because the
  AST scanner collected functions/classes but not module-level assignments;
  `nexus021r1.py` defines CATALOG as a top-level tuple assignment.
- R1 scanner records top-level Assign/AnnAssign names as symbols, validates
  CATALOG presence, and uses version `NEXUS-152AR1` / fresh output path.
- Same design/protocol/René review docs reused read-only; no training,
  inference, weight/threshold/core change, GSM8K access, or external solver.
- New outputs under `NEXUS-152AR1/runs`; `promotion = NONE`.
