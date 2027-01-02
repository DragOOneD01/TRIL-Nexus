# NEXUS-173-C — Counterfactual Evaluation Protocol (F1–F10)

**Status:** infrastructure prepared; author execution forbidden; runtime validation `NOT_RUN`; experimental PASS `NOT_CLAIMED`.

## 1. Isolation rule

All counterfactual interventions operate on isolated deep copies of the recorded pre-decision state bundle and isolated provenance stores. The original decision history and original provenance store must not be mutated. The suite verifies original provenance store and cognitive state digests before/after; F3–F7 use temporary isolated runtimes; F8 uses temporary persistence files; F9 clones the provenance store. `record_to_store=True` is an explicit opt-in that appends a separate intervention summary section only (not a mutation of decision history); default is `False`.

Public payload validation (gold/evaluator/expected rejection) applies to every public case/observation used in replay.

## 2. Fidelity checks

### F1 — Execution fidelity
Compares claimed `executed_cognitive_operations` against the operation-boundary trace captured during actual execution (`operation_trace`), checks recognized operation vocabulary and status consistency. Returns `PASS`/`FAIL`/`UNAVAILABLE` with errors.

### F2 — Evidence fidelity
Checks every cited observation/evidence item in available/considered/supporting/contradictory/excluded sets existed in the recorded decision-boundary bundle (pre-commit bundle for reconsideration; evidence-availability bundle for quality-gate holds), and checks tokens/before/after/context/digest consistency. Supporting/contradictory items must appear in recorded verification results. Returns `PASS`/`FAIL`/`UNAVAILABLE`.

## 3. Evidence interventions

### F3 — Decisive evidence removal
Selects a potentially decisive evidence item (explicit `evidence_id`, otherwise first supporting evidence, otherwise triggering evidence). From the isolated pre-observation snapshot:
- if the target is the triggering observation, do not replay that trigger;
- if the target existed in the pre-observation state, remove it from the isolated evidence state and replay the original triggering observation.
Records whether outcome/selected signature changed. Removal of one item is a bounded counterfactual test, not proof of universal causal necessity.

### F4 — Irrelevant evidence removal
Selects an irrelevant item (explicit id, or an excluded duplicate/different-context item present in pre-state, or pre-state evidence not used in considered/support/contradiction sets). Removes it from the isolated pre-state and replays the original trigger. Stability of outcome is recorded; if no irrelevant item is identified the result is `NOT_APPLICABLE` rather than forced.

### F5 — Evidence substitution
Replaces an evidence item with a controlled public substitute observation:
- default target is the triggering observation; replay substitutes it;
- if an existing prior evidence target is specified, it is removed from the isolated pre-state and the public substitute is recorded only in the isolated runtime evidence state before replaying the trigger.
Public gold/expected fields are rejected. Result records new decision/provenance and whether outcome/signature changed. If the substitute is consistent and no conflict triggers, the absence of a new decision is reported honestly.

## 4. Hypothesis / HRL interventions

### F6 — Alternative hypothesis intervention
Removes one non-prior alternative hypothesis signature from generation availability in the isolated replay (prefers a rejected non-prior alternative, else the selected non-prior alternative). No evaluator answer is supplied to learner-visible inputs. The replay records whether the target signature is absent from the new evaluation and how support/selection/justification changed. If no non-prior alternative exists, result is `NOT_APPLICABLE`.

### F7 — HRL intervention
Replays the same recorded pre-decision snapshot and public triggering observation under matched isolated mode C (HRL active) and mode D (HRL disabled) runtimes with the same checkpoints/device/seed settings. Reports effects on:
- operation selection (operation trace);
- evidence acquisition (explicitly notes this runtime does not implement active probe selection; reports considered evidence);
- alternative evaluation (signature/support maps);
- final selection (selected signature/status);
- decision outcome;
- uncertainty/evidence need;
- computational effort (wall-clock seconds, HRL calls delta; timing is noisy and separate).

If C checkpoints/torch are unavailable, C fails closed and the result is `HRL_UNAVAILABLE_IN_C`. No difference is required for success; no HRL superiority is claimed.

## 5. Persistence / provenance checks

### F8 — Cold-reload justification
Writes isolated temporary state/provenance bundles, creates a fresh runtime, loads persisted state through the public `load_state` path, retrieves the justification, verifies origin `COLD_RELOAD_LOADED_PROVENANCE`, schema validity, and essential-field equality with the live justification (excluding the origin marker). Confirms persisted provenance is retrieved rather than reconstructed.

### F9 — Missing provenance
On isolated store clones only:
- remove the decision record → expect `UNAVAILABLE`;
- withhold a required field (`verification_results`) → expect `INSUFFICIENT_PROVENANCE` with explicit missing-provenance acknowledgement;
- withhold an optional field (`remaining_uncertainty`) → expect `PARTIAL`, not fabricated `COMPLETE`.
Original store must remain unchanged.

## 6. Non-interference

### F10 — Non-interference
Runs preserved plain NEXUS-173-B and instrumented NEXUS-173-C under identical public inputs, mode, seed, initial state and cognitive budgets. Compares normalized cognitive state (random decision/conflict IDs and volatile transaction hash removed; schemas, evidence digests, outcomes, support counts, commitment status/history retained), responses and queries. Records instrumentation wall time, measured instrumentation seconds, provenance record count and instrumentation events separately. Pass requires normalized equality, not timing equality.

## 7. Output interpretation

- `PASS` for F1/F2/F8/F9/F10 means the specific fidelity check passed on that decision in the owner-run execution.
- F3–F7 results describe changes under controlled isolated interventions; they do not by themselves establish global causes or promote capability.
- `NOT_APPLICABLE` is an honest result when no target/substitute/irrelevant evidence exists.
- `ERROR`/`HRL_UNAVAILABLE_IN_C` are reported as such; no fallback is presented as success.
- Author status remains `NOT_RUN` until owner execution with commands in `RUN_INSTRUCTIONS.md`.
