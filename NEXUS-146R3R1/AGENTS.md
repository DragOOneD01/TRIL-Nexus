# NEXUS-146R3R1

Fix for NEXUS-146R3 failure: `r4.verify()` raised `Seal mismatch at
F:\...\TRIL-Nexus\AGENTS.md` because the historical NEXUS-090R4 manifest pins
the repository root `AGENTS.md` hash and that documentation file changed
legitimately after the 090R4 release. Root TRIL-Nexus instructions apply;
NEXUS-146R3 and all earlier artifacts/runs remain read-only.

- R3R1 no longer calls `NEXUS-090R4/run.py:verify()` as a single abort-on-first
  check. It verifies the complete manifest chain (NEXUS-090R4/R3/R2/R1 `files`
  and `sources`) plus the frozen checkpoint hash and classifies mismatches:
  - runtime-critical (code/data/manifests/checkpoint): any mismatch fails
    closed and the session does not start;
  - documentation (`.md`): mismatch is recorded explicitly as
    `documentation_drift`; docs are not executable runtime and do not block
    the session. `provenance_status` stays `MISMATCH` unless the full historical
    manifest matches; `runtime_provenance_status` records runtime integrity.
- Runtime reuse unchanged from R3: read-only NEXUS-090R4 `setup` +
  `dialogue090r4.Dialogue` open-vocabulary conversation stack; frozen
  NEXUS-090R1 recovery-032.pt; no training, no external LLM, no internet, no
  hardcoded answer lookup.
- Honest limits unchanged: no learned identity/self-model; cross-item aggregate
  "items in total" unsupported by validated core; out-of-contract input stays
  UNRESOLVED with explanation; `/about` is harness metadata only.
- Taxonomy fields: `capability_result=NOT_RUN` (exploratory live session),
  `provenance_status`/`runtime_provenance_status`, `promotion=NONE`.
- New outputs use fresh folders under `NEXUS-146R3R1/runs`.
