# NEXUS-173-B — Reused Competencies

**Status:** implementation documentation; runtime validation `NOT_RUN`. This document records what is reused from the frozen native baseline and what is new orchestration/policy.

## 1. Frozen native baseline references (read-only; no copies of checkpoints/large artifacts)

Baseline commit: `5334647cba1ce42146328754347ecf628b49901b`.
Source hashes below are from the existing immutable `NEXUS-171-AUDIT-R1/SOURCE_MANIFEST.json` audited-sources record and `NEXUS-170-DESIGN-B-R2R2-R1` baseline metadata; runtime uses these repository-relative paths under `--repo-root` (no files copied into staging).

| Reused mechanism | Repository-relative source | Entry points used by NEXUS-173-B | Existing hash/ref | Reuse in implementation |
|---|---|---|---|---|
| R12 discovery/conflict/commitment runtime | `NEXUS-167R12/hypothesis_runtime.py` | `DiscoveryRuntime`, `observe_acquire`, `retract`, `discover`, `discover_fixed`, `journal`, `save/load` (via journal snapshot/load) | SHA-256 `636386dcf0ac737d715fbf5018461632c582b85c5ad7ce91b51a4aa2da55aaba` | Native observation conflict detection, schema storage, native retraction, native fixed-candidate commitment, R12 journal persistence format |
| R12 hypothesis generation | `NEXUS-167R12/hypothesis_runtime.py` | `HypothesisGenerator.generate` | same file/hash | Alternative generation over each public evidence observation singleton; avoids requiring candidate satisfy incompatible observations |
| R12 observable verification | `NEXUS-167R12/hypothesis_runtime.py` | `ObservableVerifier.verify`, `apply_hypothesis`, `extract_delta` | same file/hash | Independent per-candidate/per-evidence replay verification and valid-delta extraction; no adapter/fixture-specific answer check |
| R12 explicit retraction | `NEXUS-167R12/hypothesis_runtime.py` | `DiscoveryRuntime.retract` | same file/hash | Translates justified `RETRACT`/`REVISE` policy decisions into native schema retraction records |
| Frozen HRL Frontier engine | `nexus039_frontier_core.py`, `nexus009.py` | `FrozenFrontierEngine.distances`, `nexus009.load_models` checkpoint hash verification | `nexus039_frontier_core.py` SHA-256 `895ef8dbf611653c5c4d995425ea5739fc0dec537a3c2d3839808c1d0e44223b`; `nexus009.py` SHA-256 `c05634275224bb750c14f32b6ff9a2191a4854232d0dcdb566deab19173c2cdb` | Frozen HRL distances for operation planning and candidate-local selector engine |
| HRL evidence selector | `NEXUS-126/frontier126.py` | `FrontierEvidenceSelector(config/evaluate/engine)` | SHA-256 `1b60320fe04f17d88378609fee641c33db1b66653a46e2b86feb17b66bc1a634` | Frozen selector engine/checkpoint config initialization; no Python fallback HRL |
| HRL relational selector | `NEXUS-128/relational128.py` | `LocalRelationalSelector.select` | SHA-256 `8386461331cf8b7bc11ee58d47bb9d4e75e8d12f6af4aba261e86f1b167b4b13` | Candidate-local reachability selection among multiple equal-support admissible alternatives |
| HRL contract operation planning graph | `nexus021r1.py` | `graph` | SHA-256 `551d77208c0f7b049f3e7a43ae0b14f741f7e2eec7a94899b1c08a31d6188c41` | Host reconsideration operation catalog dependency graph; combined with frozen HRL distances for meaningful operation ordering |
| Frozen HRL checkpoints | `runs/NEXUS-007/replay/selected.pt`, `runs/NEXUS-005R7/frontier_deep/selected.pt`, `runs/NEXUS-006/controller.pt`, `runs/NEXUS-008/verifier.pt`, `nexus009_reference.json` | Ref passed via `--checkpoints`; `FrontierEvidenceSelector` / `FrozenFrontierEngine` loads and verifies | Baseline metadata SHA-256: core `191335831268c26aff17016de8cc5eacf044763f2dbab33de4b6998372c747a8`, head `58257403a8ffad6c53d874a1b708a3716e568c99fcc0e9ce5129341e9ba2e0f6`, controller `2f11d212e863b8dc65f31f99505cc217a968b5956128622e43134771b58850c4`, verifier `5fb9087d1ac99c28a50ad4859f9e6148a4abc4effe0f106a0eb7b2a3e39aef81` | Frozen selector/planner inference only; no training/weight updates; lazy load; missing checkpoints fail closed in mode C |
| Existing journal/persistence pattern | R12 `DiscoveryRuntime.journal/save/load`; R5/R6/R7/R8/R9/TIER4 native `journal/save/load` patterns | R12 `journal()` output embedded in new versioned bundle; R12 `load()` used for cold load | Baseline source paths unchanged | Preserves historical journal formats untouched; new versioned reconsideration bundle has SHA-256 integrity and atomic replace |
| Existing epistemic memory/evidence-acquisition/consideration mechanisms | `nexus010.py`, `nexus012r6.py`, `NEXUS-078/native.py`, `nexus076r2.py`, `nexus075r3_core.py`, `NEXUS-090R4/runtime090r4.py` | Inspected/used as design/interfaces; not imported as hidden cognition | Hashes/line references in NEXUS-173-A `REUSE-MATRIX.json` and `COGNITIVE-COMPETENCY-INVENTORY.md` | Reused conceptual patterns/provenance rules and documented alternatives; not silently duplicated as new engine; active evidence acquisition remains bounded/not simulated |
| Stage S/Tier4 conflict/retract and L/W/P/C conflict/verification/repair | `NEXUS-167R9/semantic_runtime.py`, `NEXUS-167R11T4/tier4_runtime.py`, `NEXUS-167R5..R8` | Inspected interfaces; future lexical extension possible; current implementation targets R12 commitment reconsideration | Current baseline source paths; no modifications | Avoids duplicating lexical conflict/retraction primitives; scope is R12 commitments per NEXUS-173-A minimal experiment proposal |

## 2. Existing mechanisms not modified

No file under the frozen native baseline, `NEXUS-167R12`, `NEXUS-172-M1-R2`, historical journals, checkpoints, M1-R2 adapter, or active repository was edited. No checkpoint/LFS/venv/Git history was copied into staging. The runtime dynamically loads R12 by repository-relative path; HRL sources are imported by their existing module names from the configured `--repo-root`/dependency paths.

## 3. New versioned implementation components (not claimed as existing competencies)

- **Reconsideration controller/evidence policy** (`reconsideration_runtime.py`): generic evidence applicability/quality assessment, independent-support corroboration policy, outcome mapping, transactional clone/atomic-persist/swap, unresolved/retracted/superseded status tracking, provenance/decision history. This is the minimal missing orchestration/policy layer identified by NEXUS-173-A; it contains no answer-specific or fixture-specific rules.
- **Versioned state bundle** (`runtime_state.json` with SHA-256 integrity, R12 journal snapshot + reconsideration evidence/decisions/history): new experiment persistence format; old journal formats untouched. `cognitive_content_digest()` is experiment-local, not a replacement for M1 contract `tril-state-v1`.
- **HRL integration adapter** (`HRLFrontierIntegration`): frozen selector/checkpoint config/fail-closed wiring, candidate-local selection call, operation-plan hook; no new trained model.
- **Controls A–F** (`controls.py`) and **evaluator-side classical truth-maintenance reference** (`classical_reference.py`, separate module/process; never native runtime input) plus public-only evaluation interface (`evaluation_interface.py`).
- **Development test suite** (`test_dev.py`): authored, not executed.

## 4. Reuse boundaries and non-claims

- Reusing R12 `observe_acquire`/`retract`/`discover_fixed` does not make M1-R2 contract defects disappear; M1-R2 was intentionally not modified/repaired.
- R12/HRL evidence graph structures are bounded synthetic positional structures (token lengths/roles/delta primitives); this is not general natural-language belief revision.
- HRL is not claimed superior or always causally decisive; see `HRL_CAUSAL_ROLE.md` and `LIMITATIONS.md`.
- Existing `nexus012r6` epistemic probe chooser and `nexus076r2`/`nexus075r3` reconsideration patterns were reviewed as prior art; they are not claimed as general R12 commitment reconsideration and are not silently substituted for HRL.
