# NEXUS-173-C-R2 — Limitations and Non-Claims

**Author execution:** STATIC REVIEW AND VALIDATION PREPARATION ONLY. No Python, tests, inference, model/checkpoint load, training, counterfactual experiment or background process was launched by the R2 author.

## 1. Validation-state limitations

- **New runtime validation by R2 author:** `NOT_RUN`. All R2 scripts/tests are prepared for owner execution only.
- **Validation infrastructure completeness:** `COMPLETE_FOR_REVIEW`; this is not runtime PASS.
- **Experimental PASS:** `NOT_CLAIMED`.
- **Cognitive capability promotion:** `NONE`.
- **Independent evaluation:** `PENDING`; owner review required before any sharing; no contact/publish/modification of René's repository.
- Existing runs are owner-produced artifacts inspected statically. They were not re-executed or cryptographically re-hashed by the author (execution/hash commands forbidden); Stage 6 collector will hash/check them when owner runs it.
- Existing `counterfactual-D-v1.json` F8 was a fresh runtime object in the same process; true fresh-process cold reload requires Stage 5.
- Existing F7 result is `HRL_UNAVAILABLE_IN_C`; it is a gap, not HRL validation. Stage 3 requires torch venv/frozen checkpoints and may block fail-closed.
- Existing `comparison-ABDEF-v1.json` omits control C and cannot satisfy complete A–F comparison; Stage 2 must produce all six controls completed.
- No persisted R1 rerun log exists in the inspected runs; Stage 1 must provide it.

## 2. Static-review and acceptance limitations

- R1 review verifies the test-only return-value correction statically; no runtime PASS is claimed until Stage 1 rerun returns 0.
- `VALIDATION_MATRIX.json` distinguishes supported/partial/pending criteria; no criterion is marked experimental PASS solely from plausibility or final-decision agreement.
- Completeness statuses are not redefined: quality-gate null commitment fields remain `PARTIAL`; missing required provenance yields `INSUFFICIENT_PROVENANCE`/`UNAVAILABLE`. No silent concealment is implemented or claimed.
- Existing ABDEF evidence and E reference comparisons show representation/evidence-accounting differences (e.g., native counting bootstrap evidence vs E treating prior schema as given). Agreement is not causal equivalence or mechanism identity.

## 3. Cognitive/policy limitations preserved

- NEXUS-173-C-R2 does not change reconsideration policy, HRL integration, R12/frozen mechanisms or cognitive behavior.
- No new training, external LLM, semantic repair, hidden solver or justification-triggered automatic reconsideration is added.
- Native decision competence remains bounded R12 positional/delta evidence domain; self-justification exposes what the preserved runtime actually did, not general natural-language explanation.
- Native accessibility supports provenance retrieval and deterministic structured reconstruction; it does **not** claim new cognitive reasoning about previous decisions.
- HRL participation is reported from actual traces; planner ties/fallback and no-force unique-candidate cases are not labeled meaningful HRL selection. No HRL superiority/causal-decisiveness claim is made.

## 4. Counterfactual/agreement analysis limitations

- F3–F7 isolated interventions are bounded tests on recorded snapshots, not universal causal proofs.
- F7 focuses on matched C-vs-D replay for the dev case; no active evidence-acquisition probe selection is implemented. No difference is required for success.
- Decision-level E prefix analysis is an evaluator-side classical reference on public prefixes from the initial prior schema; it is not an exact iterative replica of native state. Such differences are reported.
- Stage 4 audits existing F1–F10 artifacts rather than repeating expensive experiments; if owner wants a fresh counterfactual run, existing NEXUS-173-C CLI remains available unchanged.

## 5. Storage/dependency limitations

- Parent B/C/R1 implementations and existing runs are preserved unchanged; R2 references them by path.
- Staged parent file hashes were not computed by author due execution prohibition; immutable frozen baseline/checkpoint hashes are recorded in manifest; owner/independent evaluator can compute staged-file hashes.
- R2 commands write only to new unique `NEXUS-173-C-R2\runs\...` directories under staging; active repository remains unmodified.
- No sealed examination material or learner-visible gold is included; independent exam gold/acceptance remains under evaluator custody.

## 6. Identified blockers

- No static/code blocker to preparing validation.
- Runtime evidence gaps (not code blockers) remain until owner executes: R1 rerun/test logs (Stage 1), complete A–F with C (Stage 2), HRL-available F7 (Stage 3), existing F1–F10 audit (Stage 4), fresh-process persistence + mode-D non-interference (Stage 5), consolidation (Stage 6).
- Stage 2/3 are blocked if torch/checkpoints are unavailable; owner C-v1 run suggests the environment worked, but each new owner invocation must verify completion indicators; missing HRL must remain fail-closed/blocked, not fallback success.
