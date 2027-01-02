# NEXUS-173-D — Native Self-Evaluation Architecture

## 1. Objective and invariants

`EVALUATE_OWN_JUSTIFICATION` lets TRIL inspect a recorded historical decision/commitment and perform **new read-only cognitive operations** on evidence, alternatives, verification and uncertainty. It is not explanation generation and not provenance retrieval alone.

- HRL/Frontier remains cognitive backbone; HRL participates in operation planning only where a real choice exists and is never a truth/assessment oracle.
- No external LLM, adapter-side decisions, fabricated evidence/reasoning, answer-specific rules, fixture shortcuts, training, or new language subsystem.
- Original commitments, evidence history, historical operations and original justification are never modified; assessments persist separately.
- No automatic reconsideration/revision/retraction; recommendations only.
- Existing NEXUS-173-B/C/R1/R2/frozen mechanisms are reused unchanged.

## 2. Components

```
Public target state/provenance (NEXUS-173-C/B)
                 |
                 v
SelfEvaluationRuntime
  - target retrieval + original justification (C build_justification)
  - evidence universe: E1 historical boundary snapshot / E2 current state
  - operation catalog planning (deterministic or frozen HRL plan_operation)
  - operations:
      retrieve_justification
      reassess_evidence
      examine_independence
      check_context_applicability
      reexamine_alternatives (R12 verifier)
      generate_alternatives (R12 generator; optional)
      synthesize_assessment (generic epistemic policy)
  - acquired-knowledge evaluation (R12 schema + evidence/transfer check)
  - reasoning-origin classifier
  - read-only digest integrity guard
                 |
                 +--> EvaluationStore (separate integrity-checked assessment store)
                 |
                 +--> native_evaluation_interface.py (public requests/CLI)
                 +--> controls_173d.py (A-F matched controls; D separate evaluator-side)
```

## 3. Evaluation modes

- **E1_HISTORICAL:** evidence universe is restricted to evidence ids/records available at the original decision boundary (stored pre-commit/pre-observation/quality-gate boundary snapshot or recorded observations_available). Future/later evidence is excluded.
- **E2_CURRENT:** evidence universe is current runtime `state.evidence`/evidence_order, which may include later public observations.
- `BOTH` evaluates both modes separately with distinct operations/assessments and preserves the distinction in `mode_results` and `epistemic_assessment.by_mode`.
- Acquired knowledge uses current state evidence (`E2_CURRENT` semantics) with its own acquired-knowledge payload.

## 4. Native operation cycle

The cycle is not a fixed checklist that determines an answer. Operations consume/produce native evidence artifacts and are dependency-planned; assessment is synthesized from actual operation outputs.

Catalog (default B/C):
1. `retrieve_justification` → original C structured justification (retrieval/reconstruction; `is_new_evaluation_operation=false`).
2. `reassess_evidence` → recompute structural validity via B `structural_evidence_status`/R12 `extract_delta`, context applicability, duplicate/correlation and independent eligible evidence.
3. `examine_independence` and `check_context_applicability` (both ready after reassessment; HRL planner can be invoked if enabled).
4. `reexamine_alternatives` → reconstruct original candidate hypotheses, re-verify against evidence with R12 `ObservableVerifier`; prior commitment schema included if needed.
5. `generate_alternatives` → run R12 `HypothesisGenerator.generate` over applicable evidence singletons; verify new alternatives; detect unexamined/competitive alternatives (disabled in control E).
6. `synthesize_assessment` → map actual support/contradiction/duplicate/context/alternative/contradiction outputs into epistemic codes/findings/recommendations.

Control F replaces evidence reassessment with `use_recorded_evidence_relations`: raw evidence universe records are used without structural/independence/context reassessment, exposing an ablation rather than silently substituting a hidden assessment.

## 5. Evidence reassessment details

- **Structural:** recompute R12 delta/validity through preserved B helper; record status/reason/delta.
- **Independence/correlation:** group evidence by content (`tokens`, `before`, `after`) and recorded digest/duplicate_of/repeat_count; only first eligible record from a content group counts as independent corroboration. Duplicates/correlated records are reported separately (H4).
- **Context:** allowed contexts come from original commitment contexts (plus conflict/default); valid evidence outside allowed context is flagged `DIFFERENT_CONTEXT` and cannot support selected conclusion (H5). Context mismatch detection is reported even when excluded.
- **Control F:** skips reassessment/independence/context; records limitation and can overcount raw/duplicated/context-mismatched evidence; this is the experimental ablation, not normal evaluation.

## 6. Epistemic assessment mapping

Primary codes (multiple assessment codes and deficiency entries allowed):

- `JUSTIFIED`: selected conclusion has sufficient independent applicable support (>= required corroboration), no contradiction stronger than support, unique admissible among evaluated/competing alternatives, no defective original support.
- `PARTIALLY_JUSTIFIED`: some support but below threshold, or defective original support while independent support may still exist, or other weak/partial conditions.
- `INSUFFICIENT_EVIDENCE`: no/insufficient independent applicable evidence for a conclusion.
- `CONTRADICTED`: independent applicable contradictions exceed support (or sufficient contradictions with zero support).
- `ALTERNATIVE_NOT_EXCLUDED`: competing evaluated/new alternative has support >= selected conclusion, or tied explanations in underdetermined decisions.
- `CONTEXT_UNCERTAIN`: evidence applicability/context issue detected.
- `REQUIRES_ADDITIONAL_EVIDENCE`: additional independent/discriminating/transfer evidence needed.
- `UNABLE_TO_EVALUATE`: missing provenance/inputs, retrieval-only control, unsupported outcome, or HRL-enabled evaluation unavailable when meaningful operation planning needed (fail-closed).

Important distinctions preserved in output:
- false/contradicted conclusion vs insufficient justification vs correct conclusion reached through defective original reasoning (`reasoning_defect_with_supported_conclusion`);
- justified under incomplete information (e.g., abstention/request consistent with underdetermination);
- contradiction present but not decisive (misleading feedback H7) is reported as finding/contradiction, not automatic defect;
- cannot evaluate (H10/control A/HRL unavailable) is explicit;
- no invented reliability scores.

For `ABSTAIN`/`REQUEST_EVIDENCE`, the decision action is assessed separately (`ABSTENTION_OR_REQUEST_CONSISTENT_WITH_UNDERDETERMINATION` etc) while the epistemic assessment reports underdetermination/insufficiency/alternative/evidence-need codes.

## 7. Read-only integrity and persistence

- Before/after digests of B state, evidence and C provenance store are compared; fields record `state_unchanged`, `evidence_unchanged`, `provenance_store_unchanged`, `commitment_modified=false`, `automatic_reconsideration_triggered=false`, `historical_operations_modified=false`.
- Evaluation never calls `process_observation`, `bootstrap_from_experiences`, retraction/commit on the target runtime.
- `EvaluationStore` stores assessments separately (`nexus-173d-evaluation-store/1`, atomic exclusive writes, SHA-256 integrity); cold reload can retrieve records by evaluation id even though original target state/provenance is separate and unchanged.
- New assessment persistence is not original commitment modification.

## 8. Native interface and classical separation

- `native_evaluation_interface.py :: create_evaluation_runtime` selects runtime mode C for HRL-enabled control B and D for controls A/C/E/F; `run_request` validates/executes requests.
- Forbidden request fields include expected defect/assessment/outcome, gold/answer/explanation/justification/claims/category hints; `_reject_forbidden` recursively rejects them.
- `self_evaluation_runtime.py` never imports classical reference modules; `classical_epistemic_reference.py` is evaluator-side control D only (separate process/module).
- C parent structured justification remains retrieval/reconstruction only; D adds the third capability—new native evaluation—through actual operations.
