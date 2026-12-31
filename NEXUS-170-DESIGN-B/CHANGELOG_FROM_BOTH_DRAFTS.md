# NEXUS-170-DESIGN-B — Changelog from Both Drafts

**Design reconciliation only; neither draft was authoritative/final; no
implementation; `promotion=NONE`.**

## From Learner-side NEXUS-170-DESIGN-A (0.2-proposed)

**Retained / adopted:**
- architecture_baseline richer identity, experiment_id/learner_id/run_id,
  per-operation payload taxonomies, explicit evidence boundaries, examination
  isolation default, learner-state isolation/lifecycle design, ordered-arm
  compatibility, RESET/teach/observe/feedback/query/save/reload/inspect mapping,
  state hash before/after and consumed evidence accounting.
- NEXUS-156A defect remediation policy (fresh corrected file in future version,
  never functional dependency on old defective source).

**Changed / qualified:**
- Added evaluator canonical `protocol`/`version`/`op`/`request_id`/`session_id`/
  `arm_id`/`baseline_ref`/`snapshot_id`/`evidence_id`/`feedback_id` patterns;
  joint version becomes `0.2-proposed-joint`.
- `schema_version` retained as joint schema identifier; `operation`/`event_id`
  become optional aliases requiring equality to canonical `op`/`request_id`.
- Budgets extended to union evaluator item/query/wall fields with learner
  resource limits; seconds canonical, wall_ms alias lifecycle-checked.
- Architecture baseline now includes primary `core_hash` plus evaluator
  `baseline_ref/expected_core_hash` compatibility fields.
- Teach payload canonical wire uses evaluator `items` plus joint required
  stage/track/target; learner `examples` optional alias; supplied annotation
  remains supervision-only.
- Observe payload must distinguish `world_state` vs `surface_text`; text-only
  observation cannot silently become structured native state.
- Feedback extended with evaluator target_evidence/feedback_type while adding
  commitment-linked fields and explicit mapping/revision semantics.
- Query retains evaluator `mode=evaluation`/text/context_refs plus query_kind/
  controlled fields; raw English remains unsupported/abstain.
- Save/reload/inspect retain evaluator identity/allow-list fields and add
  learner manifest/scopes/state hashes with lifecycle validation.
- Response explicitly retains both evaluator transport/learner projection and
  canonical protocol_status/cognitive_outcome with mapping rules; schema-only
  checks explicitly distinguished from lifecycle/semantic-isolation checks.

## From Evaluator-side Phase 14C (0.1-draft, commit `0c8636b...`)

**Retained / adopted:**
- tight `additionalProperties:false`, evidence_id/type/origin provenance,
  paired_annotation supervision rule, budgets/item accounting counts,
  reset arm/session isolation/core-hash pinning, save/reload identity checks,
  query read-only state hash invariants, inspect allow-list/diagnostic-only,
  feedback target_evidence_id/type/note, mock-transport lifecycle tests and
  caveats (schema ≠ semantic leakage detection; mock ≠ cognition; Tier 3
  skipped), negative-control fixtures, Phase 14B COGS 280 pilot caveats.

**Added / reconciled:**
- Joint protocol version/schema identity; preserve evaluator fields as
  compatibility projections while adding learner fields via explicit
  lifecycle equality checks instead of silently replacing one draft.
- Explicit explicit outcome semantics beyond accepted/abstain/unsupported/error:
  insufficient evidence, contradictory evidence, resource exhaustion,
  execution failure, protocol violation, with mapping to learner_outcome.
- Conditional schema/lifecycle constraints for response_text/answer,
  evidence_need, counts/lists, referential integrity, replay, snapshot identity,
  session/arm isolation, free-text leakage procedural control.
- Commitment-linked feedback fields and responsibility matrix mapping all
  seven WP-D learner steps to existing native components and gaps.
- Explicit state category separation (immutable mechanisms vs mutable acquired
  knowledge vs transient cognitive state) and examination read-only rule
  allowing transient cognition but not persistent knowledge modification.
- HRL/Frontier/evidence authority preservation requirement and frozen checkpoint
  checks; native evidence_usage/status mapping gaps.
- Minimal native conformance plan with 15 steps + negative controls and honest
  supported-subset/blocked-step classification; no fabricated success path.
- Joint fairness contract clarifying COGS 280 supervised form–meaning pilot is
  not grounded interaction/full L→W→P→C→S/native learning/prerequisite-legal
  shuffle.

## Explicitly not changed / not claimed

- No implementation, adapter, training or inference; no changes to frozen
  architecture/checkpoints/R169-A/B/R170-AUDIT artifacts; no new cognitive
  mechanism; no production adapter; no commit/push; `joint_approval=PENDING`;
  `native_conformance=NOT_RUN`; `cognitive_evaluation=NOT_RUN`;
  `promotion=NONE`.
