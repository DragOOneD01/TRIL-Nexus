# NEXUS-173-B — Implementation Report

**Implementation version:** `NEXUS-173-B`  
**Status:** IMPLEMENTATION ONLY — NO EXECUTION. Runtime validation: `NOT_RUN`. Cognitive capability promotion: `NONE`.  
**Staging location:** `D:\TRIL-Storage\Staging\NEXUS-173-B\` (required because NEXUS-172A repository storage audit is still in progress).  
**Intended repository-relative installation path:** `NEXUS-173-B/` under `F:\Project Wall-E\components\TRIL-Nexus`. No file was copied into the active repository.

## 1. Scope delivered

A separately versioned native integration implementing autonomous, evidence-grounded reconsideration of previously established R12 commitments, reusing the frozen baseline mechanisms identified by NEXUS-173-A:

- `reconsideration_runtime.py` — native evidence assessment, alternative generation, verification, reconsideration policy, commitment outcome application, transactional persistence, query status wrapper, and frozen HRL/Frontier integration hooks.
- `classical_reference.py` — evaluator-side classical belief-revision/truth-maintenance reference (control E), separate from the native runtime and never imported by it.
- `controls.py` — independently selectable configurations A–F and matched-public-evidence runner.
- `evaluation_interface.py` — public-only request validation, public case runner, JSONL CLI for owner-run evaluation later; rejects gold/evaluator/expected fields.
- `test_dev.py` — development unittest suite covering bootstrap/query, justified REVISE, RETAIN, unresolved ABSTAIN, ambiguous REQUEST_EVIDENCE, unrelated knowledge preservation, cold reload, duplicate evidence idempotency, gold rejection, controls/classical separation, evaluation interface, HRL missing-checkpoint fail-closed behavior, and classical reference smoke.
- `DEPENDENCY_MANIFEST.json`, `REUSED_COMPETENCIES.md`, `HRL_CAUSAL_ROLE.md`, `EVIDENCE_POLICY.md`, `RUN_INSTRUCTIONS.md`, `LIMITATIONS.md`, `SUMMARY.md`.

No sealed examination or gold files were read or created; independent examination fixtures and gold remain under evaluator custody. No Python script, test, inference, checkpoint load, training, commit, push, merge, LFS download, or storage-audit action was executed by this implementation task.

## 2. Native cognitive cycle implemented

`ReconsiderationRuntime.process_observation(...)` implements:

1. **Observation:** validates public payload (forbids gold/expected/evaluator keys), stores evidence with public provenance/context and structural classification; duplicate evidence id/content is idempotent and does not create duplicate cognitive changes; context-inapplicable evidence is retained as `DIFFERENT_CONTEXT` and not applied to the current commitment.
2. **Conflict detection:** invokes frozen `NEXUS-167R12.DiscoveryRuntime.observe_acquire`; captures native `conflict` status and registers a conflict with prior commitment snapshot/provenance and context; marks prior commitment unresolved (not silently an unquestionable fact).
3. **Evidence assessment:** uses frozen R12 `ObservableVerifier.verify` per candidate/singleton evidence and frozen `extract_delta`/classification helper to distinguish structurally valid, invalid, ambiguous, insufficient, different-context and unresolved evidence; does not invent reliability scores or source trust.
4. **Alternative generation:** reuses frozen `HypothesisGenerator.generate` on each distinct public evidence observation (singleton generation) so mutually incompatible observations do not need to be satisfied by one candidate; includes prior commitment as a candidate; preserves rejected alternatives.
5. **Verification:** reuses frozen `ObservableVerifier.verify` and `apply_hypothesis`; evaluates support/contradiction counts over independent unique evidence content/context; multiple tied admissible candidates require frozen HRL/Frontier selection in mode C, abstain in mode D, and never force HRL when only one admissible candidate exists.
6. **Reconsideration/justified decision:** produces `RETAIN`, `RETRACT`, `REVISE`, `ABSTAIN`, or `REQUEST_EVIDENCE` using a generic evidence-support/corroboration policy (newer evidence does not automatically win; older commitment is not unconditionally protected; contradiction alone does not authorize retraction; ties/insufficiency abstain/request evidence).
7. **Persistent memory update:** transactional clone-then-commit: applies native R12 retract/commit operations on a copy, builds new R12 journal + new reconsideration state, writes a single versioned bundle atomically (`os.replace`), and swaps in-memory state only after persistence succeeds. Preserves active/retracted/unresolved statuses, conflicts, prior commitments, rejected alternatives, evidence provenance and decision history. New versioned state/journal format is not an in-place mutation of historical R12 journal files.

## 3. Critical evidence reconsideration behavior

- Evidence is evaluated per candidate against individual public observations/contexts; incompatible observations are not required to all be satisfied by one candidate.
- Support/contradiction weighting is the count of **independent distinct public evidence content/context observations**; duplicate content ids/contexts are collapsed and never inflate support. No latent reliability/trust score is fabricated.
- A single contradictory observation against a prior supported by one observation yields an unresolved tie (`ABSTAIN`), not automatic retraction/revision.
- Corroborated corrective evidence (`>= required_corroboration`, default 2, configurable publicly) can justify `REVISE`; if prior is unsupported and corroborated contradiction exists without a unique replacement, policy can `RETRACT`; a contradicted prior supported by more independent evidence than an isolated contradictory report can be `RETAIN`.
- `ABSTAIN`/`REQUEST_EVIDENCE` marks prior unresolved; `query()` returns `commitment_status=UNRESOLVED`, `unquestionable_fact=false`, `status=unresolved_commitment`, not the old fact.
- `RETAIN` resolves unresolved status; `REVISE` supersedes prior with native R12 commit; `RETRACT` uses native R12 retract and records retraction; prior/rejected/history preserved.

## 4. HRL/Frontier integration status

Actual frozen integration is implemented in `HRLFrontierIntegration`:

- `FrontierEvidenceSelector` + `LocalRelationalSelector` (existing NEXUS-126/128 selectors) with frozen checkpoints; verifies config `frozen=true`, `new_parameters=0`, `weight_updates=0`; lazy initialization; fail-closed if checkpoints missing/unavailable.
- **Alternative selection:** invoked only when multiple verified/admissible candidates tie on maximal independent-evidence support and mode C is active; HRL readout selects among them; ties/no selection -> `ABSTAIN`; HRL never overrides evidence constraints or verifier admissibility. If only one admissible candidate exists, HRL is explicitly not forced (`NO_DECISION_REQUIRED`).
- **Operation planning:** `plan_operation` reuses `nexus021r1.graph` operation catalog topology + frozen HRL Frontier path distances for ready reconsideration operations; where only one operation is dependency-ready, no HRL choice is forced. Planner limitations/tie behavior are recorded; policy order fallback is coordination/integrity only, not evidence/outcome selection.
- **Limitations:** Existing R12/selector graphs can make HRL structurally redundant for tied support sets; in this implementation HRL selection may often return `HRL_TIE` and lead to abstention. The actual HRL decision cases, lack-of-decision cases, and insufficiency are documented in `HRL_CAUSAL_ROLE.md`; no HRL superiority is claimed. Evidence acquisition planning remains bounded (no new active probe enumerator beyond existing R12/012R6 mechanisms; not simulated).

## 5. Commitment integrity implementation

- Transactional update clone-and-swap; atomic bundle write with SHA-256 integrity; old state remains on failure; no partial commitment update.
- Active/retracted/unresolved/superseded commitment statuses tracked in `commitment_status` and `unresolved`.
- Prior commitment snapshots, evidence ids/digests, rejected alternatives, conflict records, decision records, native R12 retractions/conflicts, and branch options retained.
- Duplicate evidence id/content returns duplicate/idempotent result with `cognitive_change=false`; no duplicate decision/transaction.
- Cold reload via `load_state()` verifies bundle digest and reconstructs frozen R12 `DiscoveryRuntime` via its native `load`/journal format; content digest `cognitive_content_digest()` is versioned for this experiment (not M1 contract `tril-state-v1`).
- Historical journal formats are not modified in place; new runtime bundle embeds an exported R12 journal snapshot.

## 6. Controls A–F

`controls.py` exposes independently selectable configurations; `run_control` feeds identical public bootstrap/observation/query data to every native configuration:

- **A** frozen native baseline: R12 observe_acquire path only; no reconsideration policy.
- **B** no-reconsideration baseline: conflicts recorded; old commitment persists; no reconsideration update.
- **C** native reconsideration with frozen HRL/Frontier hooks.
- **D** native reconsideration without HRL/Frontier selection: unique evidence-selected outcomes proceed; multiple tied admissible candidates abstain rather than use hidden Python selection.
- **E** evaluator-side classical belief-revision/truth-maintenance reference (`classical_reference.py`), separate process/module, never learner-visible/imported by native runtime.
- **F** no-conflict-trigger control: conflict recorded but no conflict-to-reconsideration cycle.

B and F may be behaviorally similar on simple cases by design (both preserve old commitment); traces/configuration identity are distinct and B/F are separately addressable for evaluation. Full frozen M1 baseline A/B/C/D/E/F comparison in the evaluator workspace is not executed here.

## 7. Implementation completeness vs runtime validation

- **Implementation completeness:** `COMPLETE_FOR_REVIEW` (authored source/tests/interfaces/docs staged).
- **Runtime validation:** `NOT_RUN` (forbidden by task).
- **Experimental PASS:** `NOT_CLAIMED`; no experimental result exists from this task.
- **Cognitive capability promotion:** `NONE`.
- **Repository install:** not installed; intended mapping in `DEPENDENCY_MANIFEST.json`.
- **Known limitations/gaps:** see `LIMITATIONS.md`. Important: static code has not been executed; actual R12/HRL import/checkpoint/runtime integration and dev tests must be validated later by owner-run commands in `RUN_INSTRUCTIONS.md`. The classical reference is evaluator-side only. Evidence support policy is a generic structural count/corroboration policy, not a general semantic truth-maintenance or reliability-learning system. No modification/repair of M1-R2 contract defects was attempted.

## 8. Stop condition

This task authorizes implementation only. Stop after implementation and documentation. Await explicit owner authorization before installation into the repository, execution, training, sealed examination use or capability promotion.
