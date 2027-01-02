# NEXUS-173-C — Reused Competencies and Provenance Inventory

**Status:** implementation documentation; runtime validation `NOT_RUN`. This inventory records what already exists, what is reused, what information is retained/lost, and what is new in NEXUS-173-C. It does not claim runtime validation.

## 1. Baseline and parent references

- Frozen native baseline commit: `5334647cba1ce42146328754347ecf628b49901b`.
- Educational contract reference: `NEXUS-170-DESIGN-B-R2R2-R1 @ 8b16ca157218c6e1a5d3c593f5cf97f295e971a1`.
- Immediate reference implementation: `D:\TRIL-Storage\Staging\NEXUS-173-B\` (preserved unchanged; intended repo path `NEXUS-173-B/`).
- Static design/reuse audit: `D:\TRIL-Storage\Audits\NEXUS-173-A-DESIGN\`.
- M1-R2 reference: `NEXUS-172-M1-R2 @ 8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7` (not modified, repaired or copied).

No frozen baseline source, NEXUS-173-B file, M1-R2 file, historical journal/checkpoint or active repository file was modified. No checkpoint, virtual environment, Git history or LFS bulk artifact was copied.

## 2. Existing mechanism inventory relevant to self-justification

| Mechanism | Existing source / entry point | Already recorded | Available during execution | Lost after execution / before 173-C | Retained after cold reload | Reuse in NEXUS-173-C |
|---|---|---|---|---|---|---|
| Epistemic evidence memory | `NEXUS-173-B/reconsideration_runtime.py` (`state.evidence`, `evidence_order`, `processed_evidence`, evidence records) | Evidence id, digest, context, tokens, before/after, structural status/detail, source kind, public provenance, duplicate/repeat info | New observation ingestion, dedup, applicability/context assessment, prior evidence records | Operation-by-operation reasoning trace and which evidence was actually examined/excluded for each decision were not separately persisted | Yes, inside B `runtime_state.json` bundle (R12 journal + state) | Reused as source of observations available/cited; copied into provenance records; not duplicated as a second evidence store |
| R12 hypothesis generation | `NEXUS-167R12/hypothesis_runtime.py::HypothesisGenerator.generate` via NEXUS-173-B | Generated candidate hypotheses during reconsideration cycle in memory | Candidate generation over public singleton evidence | Generated candidates/rejected alternatives were only inside B decision record, not a unified provenance/justification representation | B decision records persisted, but no dedicated provenance/justification schema/store | Reused unchanged through B; provenance instrumentation records generated hypotheses and evaluated alternatives at the actual boundary |
| Alternative evaluation / observable verification | `NEXUS-167R12/hypothesis_runtime.py::ObservableVerifier.verify`, `apply_hypothesis`, `extract_delta` via B | Per-candidate support/contradiction/unknown evidence, relations, full verifier status/anchors/failures in B decision record | Verification during cycle | Causal role of individual evidence was not separated from presence/examination; no intervention-established category | B decision records persisted | Reused unchanged via B; NEXUS-173-C records verification results in provenance and distinguishes causal status categories |
| Conflict detection | `NEXUS-167R12/hypothesis_runtime.py::DiscoveryRuntime.observe_acquire` via B | R12 conflict details and B conflict record with prior schema, evidence, context, native result | On contradictory public observation | Previously no unified cross-cycle provenance/justification view | Yes, R12 journal + B state | Reused unchanged; provenance records actual conflict and previous/current commitment |
| Commitment formation / retraction / revision | R12 `discover_fixed`, `retract`, B `_commit_outcome_transaction` | Native R12 schemas/retractions/acquisitions, B commitment statuses/history | Commitment update transaction | Justification for commitment change had to be inferred from final B decision records | Yes | Reused unchanged; provenance records commitment changes, native commit, operation trace |
| HRL/Frontier operation planning / selection traces | `NEXUS-173-B/reconsideration_runtime.py::HRLFrontierIntegration`, frozen `NEXUS-126/frontier126.py`, `NEXUS-128/relational128.py`, `nexus039_frontier_core.py`, `nexus021r1.py` | HRL status/calls, selection trace, planner trace per cycle in B decision/operation events | Selection among tied admissible alternatives and operation planning in mode C | HRL causal decisiveness cannot be inferred from call count/selection; needs intervention comparison | B decision records persisted, no dedicated HRL provenance field | Reused unchanged; NEXUS-173-C records actual HRL enabled/status/calls delta/selection/planner traces and marks causal status unknown pending intervention |
| Cognitive journal / persistence | R12 `DiscoveryRuntime.journal/save/load`; B bundle `runtime_state.json` | Full R12 schemas/conflicts/retractions/acquisitions and B state/decisions/history | Cold reload via B `load_state` | B state did not include operation-boundary provenance or structured justification store | Yes for B state; NEXUS-173-C adds a separate provenance store | Reused B bundle for snapshots/cold reload; added separate atomic integrity-checked `decision_provenance.json` without changing R12/B formats |
| Classical reference (control E) | `NEXUS-173-B/classical_reference.py` | Classical truth-maintenance evaluation result | Evaluator-side only | Not part of native learner | N/A | Reused as separate evaluator-side reference in comparison infrastructure; never imported by native runtime |
| Existing controls A–F | `NEXUS-173-B/controls.py` | Control configs A–F and matched-evidence runner | Evaluator/test selection | No comparable provenance/trace view across controls | N/A | Control configs reused unchanged through NEXUS-173-B module; NEXUS-173-C supplies instrumented native runner and comparable views |
| Existing epistemic / acquisition mechanisms reviewed in 173-A | `nexus010.py`, `nexus012r6.py`, `NEXUS-078/native.py`, `nexus076r2.py`, `nexus075r3_core.py`, `NEXUS-090R4/runtime090r4.py` | Prior art for evidence provenance/uncertainty/acquisition | Not imported as hidden cognition in NEXUS-173-C | Not a direct replacement for R12 commitment self-justification | N/A | Inspected/inventoried only; not duplicated or falsely claimed as new NEXUS-173-C mechanisms |

## 3. Information provenance categories now separated

For each reconsideration decision, NEXUS-173-C distinguishes:

1. **Available at decision time** — evidence records in the pre-decision state (including the triggering observation at the boundary).
2. **Examined by the learner** — evidence actually passed through the B assessment/verification path for that decision (considering applicability/dedup/context).
3. **Used by the decision mechanism** — evidence considered by native verification/support policy; this is a recorded participation statement, not proof of causal necessity.
4. **Causally decisive through intervention** — only populated from separately recorded isolated intervention results where decision outcome/selection changed with a cited evidence item; not inferred from mere presence.
5. **Causal role unknown / not established** — all evidence without such intervention evidence; default for live decisions.

At live decision time category 4 is explicitly empty, and `causal_status` is `NOT_LABELLED_DECISIVE_WITHOUT_INTERVENTION`.

## 4. New versioned NEXUS-173-C components

These are new instrumentation/policy/analysis layers, not claimed as pre-existing native competencies:

- **Decision provenance store and schema** (`decision_provenance.py`, `DECISION_PROVENANCE_SCHEMA.json`): operation-boundary provenance records, snapshots, integrity-checked persistence, justification builder, later reassessment separation.
- **Instrumented runtime subclass** (`instrumented_runtime.py`): observes actual NEXUS-173-B operation boundaries, captures pre-decision snapshots, and exposes native justification/access methods without altering B decision policy or cognitive state.
- **Native justification request interface and read-only access view** (`native_justification.py`, `JUSTIFICATION_SCHEMA.json`): structured semantic requests, claims traceable to recorded provenance, explicit incompleteness, rejection of supplied justification content.
- **Decision comparison infrastructure** (`decision_comparison.py`): comparable views across controls A–F and trace-supported agreement classification.
- **Counterfactual/fidelity infrastructure** (`counterfactual_evaluation.py`): isolated-state F1–F10 probes.
- **Development tests and public dev fixtures** (`test_dev.py`, `fixtures/*`): authored only; not executed.

## 5. Reuse boundaries and non-claims

- NEXUS-173-C does not add a new cognitive decision policy; it observes and justifies the preserved NEXUS-173-B policy. B's evidence-support/corroboration behavior and its limitations remain.
- NEXUS-173-C does not repair M1-R2 contract defects and does not modify R12/HRL/M1-R2.
- HRL/Frontier is reused as-is. No HRL superiority, causal decisiveness or new HRL competence is claimed.
- The classical reference E is evaluator-side only and separate from the native learner.
- No external LLM, semantic repair, language model, training or hidden solver was introduced.
- Static inspection and code authoring do not constitute runtime validation or capability promotion.
