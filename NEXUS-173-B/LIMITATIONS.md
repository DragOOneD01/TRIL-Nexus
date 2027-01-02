# NEXUS-173-B — Limitations and Honest Scope

**Implementation status:** authored, NOT executed. Runtime validation `NOT_RUN`. No experimental PASS or capability promotion is claimed.

## 1. Not runtime-validated

- No Python code, tests, inference, model/checkpoint load, training, cold-reload continuation, HRL call or evaluation was run by this task.
- All source/test/interface behavior is static authoring only. Syntax/import/runtime integration against the frozen baseline and actual HRL checkpoints must be validated later by owner-run commands.
- `test_dev.py` development tests and `evaluation_interface.py` are prepared but unexecuted. Do not report PASS based on static inspection.

## 2. Bounded domain / capability limits

- This implementation targets **R12 positional schema commitments** over public before/after inventory deltas. It is not general natural-language comprehension, open-world semantic belief revision, scientific truth maintenance, or a new LLM/parser.
- R12 schemas are keyed by length/open tokens and role positions; alternative generation/verification inherits its bounded synthetic positional domain and limitations (e.g., multi-event structures not representable in single before/after delta).
- Cross-length/context unrelated knowledge is intended to remain untouched by target-scoped reconsideration, but no broad semantic knowledge graph/dependency cascade exists beyond this experiment's journals/history.
- No training or weight updates; frozen checkpoints only.

## 3. Evidence policy limitations

- The policy counts independent distinct public evidence content/context observations; it does **not** learn source trust, calibrate reliability, model deceptive feedback probabilistically, or know evaluator gold.
- A generic corroboration threshold (default 2, configurable) is a public structural policy choice, not a truth oracle. Evaluation may reveal cases needing different evidence policy; results must be reported as limitations, not hidden.
- A single contradictory observation against a single-support prior yields a tie (`ABSTAIN`), not automatic retraction. "Sufficient corrective evidence" in C1 must provide adequate independent corroboration under pre-registered public fixtures; otherwise abstention is honest.
- Evidence can be structurally valid yet conflicting or misleading; learner records relative match/mismatch and unresolved conflict, not an absolute "misleading" label. Evaluator gold may judge misleading feedback; learner behavior is evidence-constrained retention/abstention/revision.
- Different-context evidence is retained but not applied to current-context commitment; no automatic cross-context transfer/revision policy is implemented.
- Duplicate evidence content/context does not add support; repeat provenance count preserved. This is intentionally conservative but cannot detect independent sources sharing copied content; no fabricated source authenticity score.

## 4. HRL/Frontier limitations

- HRL/Frontier is used for candidate-local selection among multiple equal-support admissible candidates and optional operation planning over a host catalog. It is not a complete belief-revision policy, does not detect contradictions or generate/verify hypotheses.
- On complete-anchor/direct-evidence graph patterns, HRL reachable counts can equal evidence support counts; equal-support candidates may yield `HRL_TIE` and the policy abstains. HRL can therefore have no meaningful decision in many cases. This is reported explicitly; no simulated cognitive participation or HRL superiority is claimed.
- Operation planner may be dependency-serial or tie; policy-order fallback is explicitly coordination/integrity, not outcome selection.
- Active evidence-acquisition planning/informative probe selection is not newly implemented; existing `nexus012r6.choose` is bounded and not wired into this runtime. `REQUEST_EVIDENCE` returns evidence need without simulating observation choice.
- Mode C requires frozen checkpoints and a compatible torch/runtime environment; missing checkpoints fail closed. Mode D disables HRL selection, so mode C vs D differences only arise where multiple tied admissible candidates exist and HRL uniquely selects; otherwise they may be equivalent.
- No HRL causal superiority/ablation result exists from this task (`NOT_RUN`).

## 5. Lifecycle/persistence limitations

- New state bundle (`runtime_state.json`) is experiment-local with SHA-256 integrity/atomic replace; it is not a replacement for the educational contract's full M1 lifecycle/manifest/continuation implementation and does not repair M1-R2 contract defects.
- Historical R12 journal formats are not modified in place; the bundle embeds an R12 journal snapshot and `load_state` reconstructs via R12 `load`.
- Transaction clone-and-swap protects in-memory/state file partial updates; cross-file external effects beyond this bundle are not covered. Crash durability depends on filesystem/os.replace/fsync behavior; not tested.
- `load_state` does not restore HRL selector/engine object; mode C evaluation after cold reload creates new runtime/initializes HRL later when needed. No cross-process continuation/session-change lifecycle is implemented here; evaluator must supply same ownership/context and fresh runtime.
- Cold reload retention of unresolved/retracted/superseded statuses/history is implemented in state but not runtime-tested.

## 6. Evaluation/control limitations

- Control E classical truth-maintenance reference is an evaluator-side deterministic reference module, separate from native learner; it is not an exhaustive AGM/JTMS formalism and has its own bounded positional enumeration/evidence policy. It must not be fed to the learner or reported as native capability.
- Controls A/B/F are simplified baseline/control behaviors around R12 observe/conflict handling, not full re-execution of the entire historical M1-R2 stack (which is intentionally not modified and not re-run here). Their behavioral differences may be minimal by design; document/report this honestly.
- No independent sealed examination fixtures/gold were created or accessed. Development tests only cover public synthetic development cases. Evaluator custody, matched-exposure protocol, C1–C8 categories and gold scoring remain for René/independent evaluation.
- No external LLM, parser, semantic repair or tutor-directed decision is present.

## 7. Staging/storage constraints

- Implementation is staged outside the active repository at `D:\TRIL-Storage\Staging\NEXUS-173-B\`; no installation, commit, merge or push occurred. No checkpoints/venv/Git history/large artifacts were copied. Dependency paths/hashes are referenced in `DEPENDENCY_MANIFEST.json`.
- Installation into repository-relative `NEXUS-173-B/` and any execution require explicit owner authorization after storage-audit completion and joint review.

## 8. Stop condition

Await explicit owner authorization before installation, execution, training, sealed examination access or capability promotion. Report `runtime_validation=NOT_RUN`, `cognitive_capability_promotion=NONE`.
