# NEXUS-173-C — Justification Architecture

**Status:** implementation architecture documentation; runtime validation `NOT_RUN`; experimental PASS `NOT_CLAIMED`; cognitive capability promotion `NONE`.

## 1. Architectural invariants

- HRL/Frontier remains the cognitive backbone; NEXUS-173-C adds no external LLM, semantic repair, post-hoc rationalization, parser veto or new language subsystem.
- NEXUS-173-B, R12, frozen HRL, M1-R2 and historical artifacts are preserved unchanged. NEXUS-173-C loads/subclasses the preserved NEXUS-173-B runtime by path.
- Self-justification originates only from actual recorded native provenance/state and the deterministic justification builder. The educator/evaluator may request justification but cannot supply it.
- Instrumentation failure never changes an already-computed native decision. Provenance persistence is separate from B cognitive state.
- HRL is not forced where no meaningful cognitive choice exists; the original B decision policy is not modified to manufacture justifications or differences.

## 2. Components and data flow

```
public evidence / observations
        |
        v
preserved NEXUS-173-B ReconsiderationRuntime
  (R12 observe_acquire / generator / verifier / HRL / policy / commit)
        |
        v  actual operation boundaries (subclass hooks)
instrumented_runtime.py  --->  decision_provenance.py
  - pre-observation bundle       - versioned provenance record
  - pre-commit bundle            - pre-decision snapshot
  - quality-gate snapshot        - atomic integrity-checked store
  - HRL call/trace deltas        - justification builder / validators
        |                               |
        v                               v
native_justification.py            later reassessment
  - structured requests            - separate from original decision
  - claims referencing provenance
  - read-only cognitive access
        |
        +--> decision_comparison.py (A-F matched evidence, agreement attribution)
        +--> counterfactual_evaluation.py (isolated F1-F10 probes)
```

## 3. Instrumentation design

`InstrumentedReconsiderationRuntime.create_class(nexus173b_root)` dynamically creates a subclass of the preserved `NEXUS-173-B.ReconsiderationRuntime`. The subclass:

- overrides `_run_reconsideration_cycle` to start an operation trace and collect HRL `calls_before/calls_after`;
- overrides `_run_operation` to capture actual operation inputs/outputs and, immediately before `commit_update`, a deep copy of the pre-commit B bundle;
- overrides `process_observation` to capture a deep copy of the B bundle *before* the triggering observation is ingested, so counterfactual replay can start from an equivalent pre-decision state;
- records reconstruction-level details only from fields actually produced at those boundaries;
- records quality-gate decisions via `_build_quality_gate_provenance` when B short-circuits an invalid/ambiguous observation without a reconsideration cycle.

The instrumentation store is separate (`decision_provenance.json`, or in memory when no path is supplied). Persistence errors in instrumentation are logged and do not alter the native decision. If an existing provenance file fails integrity validation, the runtime keeps native B behavior available with an in-memory empty store and records the instrumentation error; it does not overwrite the damaged file and reports provenance `UNAVAILABLE` rather than fabricating it.

## 4. Provenance record and snapshots

Each recorded decision has a versioned record (`schema_version = nexus-173c-decision-provenance/1`) containing required fields for objective, commitments, available/considered/excluded evidence, conflicts, hypotheses, evaluated alternatives, verification results, executed operations, operation trace, decision mechanisms, HRL participation, deterministic policy participation, selected outcome, commitment changes, uncertainty, reconsideration conditions, provenance references, and provenance categories.

Snapshots are kept in a separate store section keyed by `decision_id`:
- `captured_before_observation_bundle` — B bundle before the triggering observation/change;
- `captured_before_commit_bundle` — B bundle immediately before `commit_update` (for cycle decisions);
- `captured_after_decision_bundle` — used only for the quality-gate hold case, where commitments are unchanged and the bundle is used to check that the held observation existed at the decision boundary.

Snapshots are not presented as new cognitive history; they are copies of the preserved B state/journal used for isolated replay and fidelity checks.

## 5. Justification representation and claims

`build_justification(store, decision_id, request_kind=...)` returns `nexus-173c-justification/1` containing:

- decision id/outcome; previous/current commitment;
- supporting, contradictory and excluded evidence;
- evaluated alternatives and verification results;
- executed cognitive operations and decision mechanisms;
- HRL participation; deterministic policy participation;
- decision basis including explicit claims with references/traceability;
- remaining uncertainty and reconsideration conditions;
- provenance references and provenance categories;
- completeness/justification status and origin marker;
- optional separate `later_reassessment` block.

Completeness is computed from recorded fields:
- absent record → `UNAVAILABLE`;
- missing required field, explicit insufficient record, or missing decision-reference binding → `INSUFFICIENT_PROVENANCE`;
- missing optional field or explicitly partial record → `PARTIAL`;
- otherwise `COMPLETE`.

Every claim has a `basis_type` and references to recorded ids/operations. Missing required provenance adds an explicit `MISSING_PROVENANCE` claim and prevents claiming completeness. No new reasoning is performed during justification; `new_reasoning_performed` is always `false`. The only causal-decisiveness update comes from separately recorded isolated intervention results; otherwise causal status remains `UNKNOWN_PENDING_INTERVENTION`.

## 6. Native justification request interface

`native_justification.py` provides a structured semantic interface (no natural-language model). `SEMANTIC_REQUEST_EQUIVALENTS` maps the required semantic questions to 13 structured `request_kind` values. The JSONL CLI accepts public evidence actions and justification/access requests.

Security/integrity rules:
- public evidence actions reuse NEXUS-173-B `assert_public_payload` to reject gold/evaluator/expected fields;
- justification requests reject supplied justification content (`justification`, `explanation`, `rationale`, `reasoning`, `claims`, etc.) so the educator/evaluator cannot fabricate a response through the request;
- `decision_id="latest"` is a convenience that resolves to the actual latest provenance record; it is not a stored answer;
- outputs include schema validation errors (if any) alongside the result.

## 7. Read-only cognitive access for future use

`cognitive_access_view(...)` is a read-only interface exposing structured facts for potential future metacognitive/HRL inspection:
- sufficiently/complete justification flags;
- unresolved contradictions;
- dependence on uncertain/incomplete evidence;
- whether more evidence might resolve uncertainty;
- whether the original justification still appears applicable based on recorded state and later related decisions;
- optional current commitment query result for supplied tokens.

It never triggers reconsideration or updates commitments and reports `automatic_reconsideration_triggered=false`. Justification-driven automatic reconsideration remains a separately authorized future experiment.

## 8. Persistence, cold reload and versioning

- B state/journal remains in the preserved B bundle format.
- Provenance is stored separately with its own version (`nexus-173c-provenance-store/1`), atomic write and SHA-256 integrity over the store body.
- On cold reload, `load_state` loads both B state and provenance using the preserved B `load_state` and the provenance store loader. Justification then reports `cold_reload_persisted_provenance = COLD_RELOAD_LOADED_PROVENANCE`; it does not rerun reasoning to reconstruct a justification.
- Missing provenance after reload returns explicit missing statuses; corrupted provenance is not silently repaired or fabricated.

## 9. Honest boundaries

- Provenance records what the preserved B runtime actually did; it cannot make B's bounded R12/evidence-support policy more capable or more general.
- "Used by the decision mechanism" records evidence participation in verification/assessment; unlike "causally decisive by intervention", it is not a causal claim.
- Counterfactual replays are bounded interventions on recorded snapshots, not proof of universal causal necessity.
- No runtime checkpoint loading, inference, test execution or counterfactual experiment was performed by the author.
