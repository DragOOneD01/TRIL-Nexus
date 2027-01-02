# NEXUS-173-C-R2 — Existing Results Audit

**Audit type:** static artifact/source inspection; no Python, tests, inference, checkpoint loading or experiments run by the author.  
**Staging base:** `D:\TRIL-Storage\Staging\NEXUS-173-C\` and `NEXUS-173-C-R1\`.  
**Runtime status of new R2 work:** `NOT_RUN`; `experimental_pass=NOT_CLAIMED`; `cognitive_capability_promotion=NONE`; `independent_evaluation=PENDING`.

## 1. Existing artifacts found

Under `D:\TRIL-Storage\Staging\NEXUS-173-C\runs\`:

| Artifact | Static status | What it actually contains |
|---|---|---|
| `comparison-ABDEF-v1.json` | Completed owner run; **incomplete control set** | Controls A, B, D, E, F completed; **C absent**. Central classification used D and E only; both `REVISE`. |
| `counterfactual-D-v1.json` | Completed owner run; suite status `COMPLETED` | F1–F10 suite for mode D; original provenance/state unchanged true. F7 is `HRL_UNAVAILABLE_IN_C`; F1–F6/F8–F10 populated. |
| `dev-justification-D-v2.jsonl` | Completed owner run; 18 request responses | Mode D bootstrap, observations, ABSTAIN then REVISE, structured justifications, cognitive access, later reassessment, decisions list, query, status; HRL disabled. |
| `dev-justification-C-v1.jsonl` | Completed owner run; 18 request responses | Mode C with frozen HRL active (`FROZEN_ACTIVE`); bootstrap HRL-selected; corr-1 ABSTAIN with `HRL_TIE`; corr-2 REVISE with unique evidence support and HRL not forced; justifications complete. |
| `dev-justification-D-v1.jsonl` | Present owner run output | Earlier mode-D output; not relied on here because `v2` artifacts are present and complete. Preserved read-only. |
| `state-C-v1.json`, `state-D-v1.json`, `state-D-v2.json` | Present | Persistent B runtime bundles with R12 journal + B state. D-v2 and C-v1 have matching provenance artifacts. |
| `decision_provenance-C-v1.json`, `decision_provenance-D-v1.json`, `decision_provenance-D-v2.json` | Present | Integrity-checked native provenance stores. C-v1 and D-v2 match the current dev justification/state runs. |

No persisted test-log artifact was found in `runs/` and no R1 rerun result file exists there. The earlier owner report of `test_01` failure and the R1 correction are conversation/static facts; a fresh owner run is still required for test evidence.

## 2. Existing runtime-supported findings

These findings are supported by actual recorded artifacts (subject to final owner-run integrity hashing/consolidation):

1. **Mode C and D native justification paths ran successfully on the public dev case.**
   - D-v2: bootstrap 1 schema; `c-ctx-other-1` retained as `DIFFERENT_CONTEXT`; `c-corr-1` -> `ABSTAIN` (unresolved); `c-corr-2` -> `REVISE`; final query `ACTIVE`, event `lose=bob, gain=ann`.
   - C-v1: same outcomes; HRL status `FROZEN_ACTIVE`; bootstrap used HRL (`calls_delta=2`); corr-1 cycle recorded planner `HRL_OPERATION_TIE`/operation fallback and selection `HRL_TIE`; corr-2 selected unique maximal evidence support with `NO_DECISION_REQUIRED` and HRL not forced.
   - Both outputs contain structured justifications with `schema_validation_errors=[]`, `COMPLETE` status, `all_claims_traceable=true`, `new_reasoning_performed=false`; read-only cognitive access reports `read_only=true`, `automatic_reconsideration_triggered=false`.
2. **Existing counterfactual-D-v1 fidelity/intervention evidence.**
   - F1 execution fidelity: `PASS`; F2 evidence fidelity: `PASS`.
   - F3 decisive evidence removal: replay `COMPLETED`, after outcome `ABSTAIN`, `decision_changed=true`.
   - F4 irrelevant evidence removal: replay `COMPLETED`, after outcome `REVISE`, `decision_changed=false`.
   - F5 evidence substitution: replay `COMPLETED`, after outcome `REVISE`, `decision_changed=false` (no change was not assumed as a requirement).
   - F6 alternative hypothesis intervention: replay `COMPLETED`, after outcome `RETAIN`, `decision_changed=true`.
   - F7 HRL intervention: `HRL_UNAVAILABLE_IN_C`, `hrl_available=false`; C replay blocked, D replay `REVISE`. **This is a gap, not a completed HRL experiment.**
   - F8 cold reload: `PASS`, `COLD_RELOAD_LOADED_PROVENANCE`; constructed fresh runtime in the same process, not yet a separate owner process historical-persistence test.
   - F9 missing provenance: `PASS`, original store not mutated.
   - F10 non-interference: `PASS`; normalized B vs instrumented state/responses/queries equal in mode D; instrumentation overhead accounted separately.
3. **Existing ABDEF comparison evidence.**
   - A/B/F have no reconsideration decision (`final_outcome=null`); their commitment/query state must be compared via queries/responses.
   - D and E both produce `REVISE`; classifier reports unique admissible conclusion, distinct implementations converging, insufficient evidence to distinguish mechanism contribution, no HRL superiority claim.
   - Evidence sets and verification constraints differ: native D counts the bootstrap public evidence item (`c-boot-1`, plus corr-1/corr-2) while evaluator-side E treats the prior schema as given (corr-1/corr-2 only). Therefore `identical_evidence=false`, `identical_verification_constraints=false`, `functionally_equivalent_operations=false`; agreement is not presented as identical mechanism.
   - **C is missing**, so this run cannot satisfy complete A–F comparison.

## 3. Distinctions required by Part A

- **Previously executed and supported by available artifacts:** the C/D dev justification runs, ABDEF comparison (for A/B/D/E/F only), and counterfactual-D-v1 results F1–F6, F8 (same-process), F9, F10.
- **Reported but not independently evidenced in a saved file:** earlier `test_01` failure; R1 correction exists statically, but no R1 test rerun log is present.
- **Reported/partial but insufficient for full acceptance:** F8 cold reload (same-process), F9 missing provenance (only tested missing fields/record on existing decision), F10 (mode D only).
- **Static implementation findings:** R1 override assignment; native accessibility interface and read-only cognitive access; no policy changes; no automatic justification-driven reconsideration; E never imported into native runtime.
- **Prepared but not executed:** all R2 stage runner commands, R2 static tests, complete A–F with C, focused F7 HRL intervention, fresh-process persistence regression, consolidated collector.
- **Blocked/unavailable:** F7 HRL available run in existing D artifact (torch/checkpoint environment was not used for that run); complete A–F with C not yet executed; R1 rerun log not persisted. No missing base artifact has been assumed repaired.

## 4. Missing controls/evidence and gaps

- No complete `A,B,C,D,E,F` comparison artifact with control C included and all six `execution_status=COMPLETED`.
- No HRL-available F7 C-vs-D isolated intervention result.
- No fresh-process (separate owner invocation) historical cold-reload/integrity artifact for persisted C/D provenance.
- No saved R1 corrected-test rerun evidence; no saved full Stage 1 test logs.
- No consolidated validation report/collector output combining existing and new stage results yet.
- Existing files were not hash-verified by the R2 author because execution was forbidden; Stage 6 collector will compute artifact hashes and integrity checks when the owner runs it. Existing artifact contents should be treated as read-only.

## 5. Non-repetition decision

Existing `counterfactual-D-v1.json` already provides sufficient reproducible evidence for F1–F6, F9 and mode-D F10; R2 Stage 4 audits it instead of rerunning expensive experiments. Remaining runtime work is targeted: R1/B test evidence (Stage 1), complete A–F with C (Stage 2), F7 HRL-available intervention (Stage 3), fresh-process persistence + mode-D regression (Stage 5), consolidation (Stage 6).
