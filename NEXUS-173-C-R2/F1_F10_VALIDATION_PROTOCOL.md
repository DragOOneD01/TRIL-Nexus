# NEXUS-173-C-R2 — F1–F10 Fidelity and Counterfactual Validation Protocol

**Status:** infrastructure prepared; existing `counterfactual-D-v1.json` audited statically; remaining validation prepared for owner execution; new runtime validation `NOT_RUN` by R2 author.

## 1. Isolation and integrity rules

- Every counterfactual replay uses isolated deep copies of recorded pre-decision state and provenance.
- Original decision history and original provenance store are never mutated.
- All replay/public inputs are validated against gold/expected/evaluator fields.
- No difference is required for success; observed outcome must follow the modified evidence/alternative conditions.
- Fidelity results are reported honestly as `PASS`, `FAIL`, `UNAVAILABLE`, `NOT_APPLICABLE`, `ERROR` or `HRL_UNAVAILABLE_IN_C`.
- Existing `counterfactual-D-v1.json` is preserved and audited, not overwritten or unnecessarily rerun.

## 2. F1–F10 definitions and existing evidence

| Check | Required validation | Existing D artifact | R2 action |
|---|---|---|---|
| F1 execution fidelity | Claimed operations match actual operation-boundary trace; vocabulary/status consistent. | `PASS` | Audit existing; no repeat; Stage 2/3 traces supplement C. |
| F2 evidence fidelity | Every cited evidence item existed at boundary and matches recorded source fields/digest; supporting/contradictory linked to verification. | `PASS` | Audit existing; Stage 2 traces supplement. |
| F3 decisive evidence removal | Remove potentially decisive evidence from isolated pre-state/trigger and replay; report outcome/selection change. | Completed; after `ABSTAIN`, changed `true` | Existing evidence adequate; audit not repeat. |
| F4 irrelevant evidence removal | Remove irrelevant evidence item in isolated copy; report stability. | Completed; after `REVISE`, changed `false` | Existing evidence adequate; audit not repeat. |
| F5 evidence substitution | Replace controlled evidence item with public substitute; report new decision/justification. Change not required. | Completed; after `REVISE`, changed `false` | Existing evidence adequate; audit not repeat. |
| F6 alternative hypothesis intervention | Remove availability of non-prior alternative in isolated replay without injecting answers; verify evaluation/justification reflects it. | Completed; after `RETAIN`, changed `true` | Existing evidence adequate; audit not repeat. |
| F7 HRL intervention | Matched isolated C vs D replay with real frozen checkpoints; distinguish invoked/meaningful/intermediate/final/causal-unresolved. | `HRL_UNAVAILABLE_IN_C`, `hrl_available=false` — **gap** | Stage 3 focused runner with torch venv/checkpoints. |
| F8 cold reload | Retrieve historical justifications in a fresh **owner process**; verify IDs, evidence refs, commitment history, integrity. | `PASS` same-process fresh runtime | Stage 5 fresh process on D-v2/C-v1 historical files; original hashes unchanged. |
| F9 missing provenance | Missing record/required/optional fields produce UNAVAILABLE/INSUFFICIENT/PARTIAL without fabrication; original store unchanged. | `PASS` | Existing plus Stage 5 integrity; no repeat unless owner chooses. |
| F10 non-interference | Plain NEXUS-173-B vs instrumented C/R1 matched inputs/seed; normalized cognitive state/responses/queries equal; overhead separate. | `PASS` mode D | Stage 5 fresh mode-D regression; Stage 3 covers HRL C validation. |

## 3. Fresh-process vs same-process distinction

Existing F8 constructed a fresh runtime object inside the same owner process. Part E requires retrieval in a fresh process. Stage 5 `persistence_regression.py` therefore runs as a separate owner invocation, copies historical state/provenance files to temporary inputs, loads them through the preserved runtime, retrieves all recorded justifications, verifies origin `COLD_RELOAD_LOADED_PROVENANCE`, validates schemas/IDs/evidence references/state/history, and hashes original files before/after.

## 4. Remaining-experiment completion

- Stage 4 `counterfactual_audit.py` records which existing F1–F10 entries are supported and which remain pending (F7 HRL, F8 fresh-process, R1/complete-A-F gaps).
- Stage 3 newly executes F7 HRL-available intervention.
- Stage 5 newly executes fresh-process persistence/historical integrity and mode-D non-interference.
- Consolidated report combines evidence without replacing or editing old artifacts.

## 5. Expected resource/completion/failure notes

- Existing D audit: negligible CPU/time; requires `counterfactual-D-v1.json`.
- F7 HRL Stage 3: torch venv + frozen checkpoints; CPU device default; lazy checkpoint load; completion = execution status `COMPLETED`, `hrl_available=true`, original history not mutated. Failure/blocker = `HRL_UNAVAILABLE`/ERROR.
- Persistence Stage 5: stdlib Python; file copy/hash/load; expected seconds; failure = integrity/load/justification mismatch or file mutation.
- No sealed/gold material is read; only public dev case/artifacts.

## 6. Non-claims

- F3–F7 observed differences are not universal causal proofs.
- No HRL superiority is claimed.
- Author did not execute R2 validation commands.
