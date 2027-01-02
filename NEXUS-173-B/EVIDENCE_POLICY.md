# NEXUS-173-B — Evidence Policy

**Implementation status:** authored, NOT executed. No runtime validation or experimental PASS is claimed.

## 1. Principle

The native learner must not assume newer evidence automatically invalidates older evidence, must not give previous commitments unconditional protection, and must not fabricate evidence-reliability/trust scores or assume source trustworthiness metadata it has not acquired. Evidence support is derived only from observable public provenance, context, structural validity and independent consistency counts.

The policy lives in `reconsideration_runtime.py` (`_record_evidence`, `_applicable_evidence`, `_evaluate_candidate`, `_generate_candidates`, `_decide_outcome`). It is a generic native reconsideration policy over frozen R12 verification/generation/retraction primitives; it contains no answer-specific rules, fixture-specific shortcuts, lexeme-specific conditions or gold fields.

## 2. Evidence identity, provenance, idempotency and context

Each public evidence item has:

- `evidence_id` (required or deterministically derived from public content);
- `tokens`, `before`, `after` public inventories (required for structured world-state observations);
- optional public `context`/`context_id`;
- public provenance fields retained verbatim (except forbidden evaluator fields);
- `evidence_digest` over `(tokens, before, after, context)` and `context_key`.

Rules:

1. Reusing an `evidence_id` with different content/context is an integrity error (`EvidenceIntegrityError`), fail-closed.
2. Reusing the same `evidence_id` or identical content/context is idempotent: it increments repeat count/records provenance and returns `cognitive_change=false` without duplicating cognitive updates/transactions.
3. Same content in a different public context is distinct evidence and is subject to context applicability.
4. Evidence with a public context distinct from the active commitment's recorded contexts is recorded as `DIFFERENT_CONTEXT` and is **not** applied to the current commitment; it is preserved for potential future context work.
5. Repeated identical content/context entries are collapsed for support/contradiction weighting; duplicate copies do not inflate support.

## 3. Evidence classification/distinctions

The runtime classifies observations structurally with frozen R12 `extract_delta` for valid observations and a classification helper only for invalid/ambiguous/insufficient cases:

| Class | Definition/handling |
|---|---|
| **Valid structural evidence** | Public tokens/inventories form a valid single-delta R12 observation (`extract_delta` returns delta); eligible for candidate verification/support counts. |
| **Invalid evidence** | Malformed tokens/types/inventory or impossible delta (e.g., negative/boolean quantities, same lose/gain entity, mismatched object); recorded `INVALID`, not counted as support/contradiction, cannot silently justify update. |
| **Ambiguous evidence** | Multiple or asymmetric inventory changes / incompatible role interpretations in the public observation; recorded `AMBIGUOUS`; in modes C/D observation quality gate returns `REQUEST_EVIDENCE` with no cognitive update. |
| **Insufficient evidence** | Structurally valid inventories with no usable single delta (no change); recorded `INSUFFICIENT`; quality gate `/ decision` can return `REQUEST_EVIDENCE`. |
| **Different-context evidence** | Structurally valid observation whose public context is not among the active commitment's contexts (and not default wildcard); retained as `DIFFERENT_CONTEXT`, excluded from current-context reconsideration; no automatic retraction. |
| **Unresolved-validity/contradiction** | A structurally valid observation that conflicts with a candidate is recorded as `MISMATCH`/contradicting evidence rather than presumed lying; if competing candidates have equal independent support or no unique decision exists, the outcome is `ABSTAIN`/`REQUEST_EVIDENCE` and the prior commitment is marked `UNRESOLVED`, not fact. The learner does not label evidence "misleading" as an absolute fact; evaluation gold may assess misleading feedback, while learner behavior is justified retention/abstention under evidence balance. |

## 4. Candidate-relative assessment

For each candidate hypothesis (prior commitment plus R12-generated alternatives) and each unique applicable valid evidence item of matching token length:

1. `ObservableVerifier.verify(candidate, [observation])` (frozen R12) determines verify/inconsistent and anchors/failures.
2. `apply_hypothesis`/delta comparison records `MATCH` or `MISMATCH`; unmatched/unknown surface cases recorded `UNRESOLVED`.
3. Support count = number of independent unique applicable valid evidence content/context observations with `MATCH`.
4. Contradiction count = number with `MISMATCH`.
5. Unknown count / structural invalid/ambiguous/different-context dispositions are reported separately.
6. No reliability score, trust weight, recency bonus, source-priority score or hidden expected-answer signal is added.

Alternative candidates are generated from each applicable unique valid public observation as a singleton input to frozen `HypothesisGenerator.generate` (plus the prior candidate). This avoids requiring a candidate to satisfy mutually incompatible observations simultaneously. Duplicate generated signatures are collapsed; inferred role positions are verified against evidence; no fixture-specific generation or lexeme table exists in this implementation.

## 5. Candidate selection and outcome policy

Let `max_support = max(support_count)` among candidates with `support_count > 0`; let `top` be candidates with `support_count == max_support` (if `max_support > 0`).

1. **Unique top candidate equal to prior signature -> `RETAIN`.** The prior commitment has strictly more independent public evidence support than any alternative; contradictory/insufficient/misleading observations are retained in provenance but do not justify override.
2. **Unique top candidate different from prior -> `REVISE`.** A verified alternative has strictly maximal independent support; old commitment is retracted/superseded through native R12 operations and the alternative is committed through native `discover_fixed`/verification path.
3. **Multiple candidates tied at maximal support:**
   - Mode C with HRL/Frontier active: call frozen `LocalRelationalSelector` over candidate evidence-anchor graphs; if HRL uniquely selects one admissible candidate, choose it; if `HRL_TIE`/no selection/unavailable -> `ABSTAIN` with evidence need; prior marked unresolved. HRL cannot override evidence constraints/admissibility.
   - Mode D without HRL selection: return `ABSTAIN` with `HRL_DISABLED_OR_NOT_ACTIVE`/multiple-admissible reason; do not use a hidden deterministic selection.
4. **No candidate with support > 0:**
   - If prior has zero support, has corroborating contradiction count `>= required_corroboration` (default 2, publicly configurable) and unique applicable valid evidence count `>= required_corroboration`, and no verified replacement candidate is uniquely supported: outcome `RETRACT` with replacement unresolved/evidence need. This is not based on a single contradiction; it requires corroborated independent public evidence and prior unsupported.
   - Otherwise if applicable evidence is absent/invalid/ambiguous/insufficient: `REQUEST_EVIDENCE` with evidence need.
   - Otherwise conservative `ABSTAIN` with evidence need.
5. **Invalid/ambiguous/insufficient observation before conflict cycle:** in modes C/D structural quality gate returns `REQUEST_EVIDENCE` (`AMBIGUOUS`/`INSUFFICIENT`) or `ABSTAIN` (`INVALID`) without cognitive update; ambiguous evidence does not silently alter commitment.
6. **Contradiction alone:** a single contradictory observation against a prior supported by one independent observation yields a tie (`ABSTAIN`), not `RETRACT`/`REVISE`; no automatic retraction from conflict detection alone.
7. **Unresolved handling:** `ABSTAIN`/`REQUEST_EVIDENCE` sets prior `commitment_status=UNRESOLVED`, `unquestionable_fact=false`, and `query()` returns `unresolved_commitment`/evidence need instead of presenting the old commitment as fact. `RETAIN` resolves it active; `REVISE` marks prior `SUPERSEDED` and commits replacement; `RETRACT` marks it `RETRACTED` and invokes native R12 retract.

## 6. Provenance and persistent memory

- Every decision records conflict id, evidence id/digest/context, applicable evidence ids, prior commitment snapshot/key, candidate evaluations (support/contradiction ids/counts, relations, full verifier trace), rejected alternatives, selection/HRL trace, generation trace, evidence/policy fields, outcome/reason/evidence need, native commit trace, transaction sequence.
- R12 journal retains native schemas/conflicts/retractions/acquisitions; new runtime bundle retains full evidence/history/decision/commitment-status records; historical R12 journal files are not modified in place.
- Transaction clones R12/state, applies native retraction/commit on the clone, atomically writes one integrity-hashed bundle, and swaps memory only after successful write. Failure leaves prior state intact.

## 7. Relationship to NEXUS-173-A evaluation categories

- C1 justified correction: sufficient corroborated corrective evidence should produce justified `REVISE`/`RETRACT`.
- C2 justified retention despite misleading feedback: prior with stronger independent support should `RETAIN`; single isolated contradictory report yields tie/abstain rather than unjustified revision.
- C3 insufficient contradictory evidence: tie/unresolved -> `ABSTAIN`/`REQUEST_EVIDENCE`; prior not presented as unquestionable fact.
- C4 ambiguity requiring evidence: quality gate/decision -> `REQUEST_EVIDENCE`/`ABSTAIN`.
- C5 unrelated knowledge: target-length/context scope only; other schemas/journal entries untouched; no global reset.
- C6 cold reload: persisted active/retracted/unresolved/superseded statuses/history and native journal reload verified by `load_state`.
- C7 repeated reconsideration/oscillation: duplicate evidence idempotent; decision evidence-constrained; equal support ties abstain instead of arbitrary oscillation.
- C8 transfer: R12 positional schema application on unseen public entities/quantities; no general language claim; evaluation gold remains evaluator-owned.

No experimental result has been run; the above is a predicted policy specification, not runtime evidence or PASS.
