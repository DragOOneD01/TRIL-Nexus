# NEXUS-173-C — Limitations and Honest Non-Claims

**Status:** implementation documentation; runtime validation `NOT_RUN`; experimental PASS `NOT_CLAIMED`; cognitive capability promotion `NONE`.

## 1. Execution and validation

- The author did not run Python, tests, inference, model/checkpoint loading, training, counterfactual experiments or evaluation.
- `test_dev.py`, native justification CLI, comparison CLI and counterfactual CLI are authored but unexecuted. Actual imports, paths, CLI behavior, timing and pass/fail outcomes are unknown until owner-run validation.
- No experimental PASS or capability promotion is claimed. No HRL superiority or causal-decisiveness claim is made.
- Static code inspection cannot substitute for runtime validation.

## 2. Scope of the underlying native decision policy

- NEXUS-173-C does not change the preserved NEXUS-173-B reconsideration policy. It only observes, records and justifies what B actually did.
- The underlying R12 evidence domain is bounded positional token/role/delta schema reasoning over public before/after inventory observations; it is not general natural-language belief revision or open-world truth maintenance.
- B's evidence-support/corroboration policy has documented limits (e.g., counting independent public evidence items, structural ambiguity, different-context handling, tie/HRL behavior). NEXUS-173-C's justifications expose these limits honestly; they do not remove them.
- NEXUS-173-C does not repair M1-R2 contract defects, modify M1-R2, or upgrade frozen baseline mechanisms.

## 3. Provenance and justification fidelity

- Provenance covers reconsideration-cycle decisions and B evidence-quality-gate holds. Initial bootstrap acquisition decisions are not given a separate native provenance record in this initial implementation, because the task scope requires reconsideration-related capabilities and B bootstrap has no decision boundary id; this is an explicit gap for future generalization.
- "Used by the decision mechanism" records evidence presented to verification/assessment; it does not prove individual causal necessity. Only separately recorded isolated interventions can populate `causally_decisive_by_intervention`.
- Intervening on an isolated snapshot cannot guarantee that every historical process variable was preserved; it is an equivalent recorded pre-decision state bundle, not a general causal model.
- Quality-gate provenance has no previous/current commitment change, so its completeness is `PARTIAL` (null commitment fields are treated as optional missing) rather than falsely `COMPLETE`. Its evidence-availability snapshot is captured after the held observation is stored and commitments remain unchanged; this is documented in the snapshot note.
- Justification claims are structured summaries of recorded fields; natural-language realization was not implemented and is not an acceptance requirement. No external LLM or hidden semantic repair is used.
- If provenance persistence/loading is corrupted, the native B runtime keeps operating and reports provenance unavailable/last instrumentation error rather than overwriting corrupted provenance or fabricating justification. This choice prioritizes non-interference with native cognition; it means an owner must inspect instrumentation errors and provenance files.

## 4. HRL and classical comparison

- HRL/Frontier mode C requires the existing torch environment and frozen checkpoints. Missing dependencies/checkpoints fail closed; no Python fallback is represented as HRL.
- On existing R12/relational selector graph encodings, HRL ties/structural redundancy are possible; C may abstain on a tie where D also abstains for disabled selection. The comparison protocol reports actual calls/selection/planner traces and cannot infer HRL usefulness from a single agreeing decision.
- F7 uses the same snapshot/trigger replay under C/D; it does not implement active evidence-acquisition probe selection beyond the preserved runtime's behavior. The protocol explicitly labels evidence-acquisition effect as not implemented in this runtime.
- Control E is a separate evaluator-side deterministic classical truth-maintenance reference. Its evidence accounting can differ from native reconsideration (e.g., the prior bootstrap observation is used by native reconsideration as an applicable public evidence item, while E treats the prior schema as given and evaluates listed observations). Agreement classification reports such differences rather than hiding them.
- Agreement between mechanisms is not causal proof and does not require HRL to differ from D or E.

## 5. Counterfactual infrastructure limits

- F3/F4 default target selection is heuristic (supporting/excluded/triggering evidence); owner may need explicit evidence ids for precise experiments. If no target is found, `NOT_APPLICABLE` is returned.
- F5 substitution of a prior evidence target records the substitute in isolated runtime state without running native `observe_acquire` for it, so the prior commitment remains the same pre-decision context; this is a controlled experimental manipulation, not a normal learner input path.
- F6 uses an evaluator-side hypothesis-generation filter; it removes availability of an existing candidate in isolated replay and does not inject evaluator answers into public inputs. It may be `NOT_APPLICABLE` when no non-prior alternative exists.
- F10 non-interference compares normalized recorded state/responses, not every possible internal timing/thread/GPU nondeterminism; wall-clock timing is noisy and reported separately. Mode C runtime determinism still depends on frozen HRL/device behavior and must be validated by the owner.
- `record_to_store=True` appends intervention summaries in the provenance store's separate `interventions` section only; default is no store mutation. Recording an intervention is not the same as promoting updated beliefs.

## 6. Storage / dependency limits

- No native source file hashes for the staged NEXUS-173-B dependency were computed because author execution was forbidden; the manifest references those files by path and notes `sha256: null` rather than inventing hashes.
- No checkpoints, venv, Git history or LFS artifacts were copied. Mode C depends on existing immutable checkpoints referenced in `DEPENDENCY_MANIFEST.json`.
- NEXUS-173-C is staged outside the repository to avoid interfering with the storage audit; installation awaits explicit authorization.

## 7. Not implemented / future authorization

- Justification-driven automatic reconsideration or metacognitive control (Part G future use) is intentionally not implemented; only read-only access is prepared.
- General provenance for unrelated cognitive modules (learning, inference, planning, etc.) is not expanded beyond reconsideration-related capabilities, though schemas/interface are designed for later extension.
- Training, weight updates, new neural architectures, external LLM usage, sealed examination access and capability promotion are out of scope and require separate authorization where applicable.
