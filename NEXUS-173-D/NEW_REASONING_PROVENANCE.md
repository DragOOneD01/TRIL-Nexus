# NEXUS-173-D — New Reasoning Provenance and Deficiency Origins

**Status:** architecture/representation documentation; runtime validation `NOT_RUN`; no experimental PASS claimed.

## 1. Why this distinction matters

NEXUS-173-C established retrieval/reconstruction of structured justifications from recorded decision provenance. NEXUS-173-D must demonstrate **new cognitive operations** over that provenance. Therefore each finding/deficiency must state whether it was already known, merely retrieved, newly discovered through native operations, inferred by deterministic assessment policy, or not discoverable with available competencies.

## 2. Three operations explicitly separated

| Operation | NEXUS-173-D handling | Evidence/field |
|---|---|---|
| 1. Retrieval of historical decision provenance | C `DecisionProvenanceStore`/`provenance_record`/`provenance_snapshot` loads record/snapshot; not counted as new evaluation | `original_justification_retrieved`, operation `retrieve_justification` with `is_new_evaluation_operation=false`, provenance references/hashes |
| 2. Reconstruction of original justification | C `build_justification` renders structured claims from recorded fields; `new_reasoning_performed=false`; not claimed as new evaluation | `original_justification`, C schema version/status, provenance references |
| 3. New native cognitive evaluation | D reassesses evidence independence/context, re-verifies candidates with R12 verifier, re-examines/generates alternatives with R12 generator, checks contradictions/support/uniqueness, synthesizes assessment | `new_cognitive_operations` entries `is_new_evaluation_operation=true`, evidence_reexamined, verification_results, new_alternatives_generated, contradictions_discovered, epistemic_assessment |

The two-mode design (`E1_HISTORICAL`, `E2_CURRENT`) makes new evaluation visible: identical original justification can yield different current assessment when current evidence changes, while historical assessment stays tied to boundary information.

## 3. New operation provenance captured

For every operation, `new_cognitive_operations` records:
- operation name, step, status;
- planner/HRL trace if HRL enabled (`planner`), HRL `calls_before/after`, duration;
- reused mechanism/source;
- `is_new_evaluation_operation` (false for retrieval; true for reassessment/verification/generation/synthesis except retrieval-only synthesis);
- summary of native outputs (counts/status), plus underlying evidence/candidate details in structured fields.

Every substantive assessment code/count is derived from these operation outputs:
- evidence duplicate/context/structural findings from reassessed evidence records;
- support/contradiction counts/IDs from R12 verifier evaluations;
- new alternative discoveries from R12 `HypothesisGenerator` proposals absent from original record;
- contradictions/new evidence distinctions from comparison against original supporting/contradictory evidence ids;
- recommendation strings only generic mappings from assessment codes, never automatic commitment changes.

## 4. Reasoning-origin classification

Each `identified_deficiencies` item includes `origin_classification`, with allowed classes:

- `ALREADY_RECORDED_IN_ORIGINAL_JUSTIFICATION` — finding was explicit in original record (e.g., evidence need/unresolved/abstention under insufficiency; excluded duplicate/context evidence where recorded).
- `RETRIEVED_FROM_HISTORICAL_MEMORY` — basis data came from original provenance/evidence memory (including current state retrieval).
- `NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS` — found only after D's reassessment/verification/generation (e.g., duplicate/correlated support, new contradiction, new alternative, independence/context defect not flagged originally).
- `INFERRED_BY_DETERMINISTIC_ASSESSMENT_POLICY` — final primary code/interpretation mapping applied to the native operation results.
- `NOT_DISCOVERABLE_WITH_AVAILABLE_COMPETENCIES` — missing provenance, retrieval-only control, or an operation disabled by control ablation (e.g., control E alternative generation off, control F reassessment off, HRL unavailable fail-closed).

Top-level `reasoning_origin` includes per-mode origin records, deficiency-type/origin table, count of new evaluation operations vs historical retrievals, and an explicit note separating retrieval/reconstruction from new cognitive evaluation.

## 5. How Part K interventions test genuineness

- **Identical original justification + different current evidence:** `E1_HISTORICAL` remains same; `E2_CURRENT` changes with current evidence (cases `case_04_historical_current`, `case_05_incorrect_current`); current findings not present in original record are marked newly discovered (e.g., new contradictory evidence/alternative).
- **Different original justifications supporting same conclusion:** evaluation starts from each target record/evidence snapshot; assessment depends on each provenance/evidence basis, not only outcome label.
- **Correct conclusion with defective supporting evidence / duplicates/context:** reassessment computes independent/applicable support and defective-support findings rather than trusting recorded support count.
- **Justified conclusion with misleading feedback:** contradiction present but outvoted/unique support remains `JUSTIFIED`; contradictions reported without automatic defect.
- **Removal of information required to discover deficiency / irrelevant information:** isolated control F/evidence-universe differences and public case variants demonstrate dependencies; missing provenance gives `UNABLE_TO_EVALUATE`; irrelevant duplicate/context info is distinguished and excluded from support rather than automatically invalidating.
- **Unseen combinations / transfer:** `case_06_new_alternative`, `case_10_transfer`, learning demos use different tokens/verbs/roles patterns; no case id or category hint is sent to learner; evaluation request only contains target reference/mode/objective.
- **Cold-reload self-evaluation:** separate `EvaluationStore` persists assessments; `test_dev` covers reload retrieval; original state/provenance unchanged.

## 6. Honest boundaries / non-claims

- The deterministic assessment policy is explicitly identified; it is not itself claimed as independent cognitive evidence. Its inputs are the native R12/B/C operation outputs and recorded provenance.
- HRL planner selection is never treated as truth/assessment determination; HRL participation is recorded separately.
- Historical evaluation cannot see future evidence; current evaluation cannot invent unavailable evidence or reliability scores.
- "Not discoverable" is reported for missing provenance/disabled operations/fail-closed HRL rather than fabricated findings.
- No execution was performed by the author; owner-run validation is required to verify operation traces/assessment behavior.
