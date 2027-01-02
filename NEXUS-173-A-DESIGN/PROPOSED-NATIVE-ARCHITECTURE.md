# Proposed Native Architecture — Minimal Reconsideration Experiment

**Audit:** NEXUS-173-A  
**Status:** DESIGN PROPOSAL ONLY. No implementation, training, adapter modification, or experiment execution is authorized or performed by this document. A separately versioned experiment (proposed name `NEXUS-173-B`) requires explicit owner authorization.

## 1. Objective and invariants

Design the smallest native experiment that can produce evidence-grounded commitment reconsideration through the cycle:

**Observation → Conflict detection → Evidence assessment → Reconsideration → Verification → Justified decision → Persistent memory update**

Proposed decision categories (not mandated implementation names): `RETAIN`, `RETRACT`, `REVISE`, `ABSTAIN`, `REQUEST_EVIDENCE`.

Invariants:

- HRL/HRL Frontier remains the cognitive backbone / frozen selector where used; TRIL is not an LLM.
- Reuse existing L/W/P/C/S/Tier4/R12 and frozen HRL checkpoints; no new external model, parser, LLM, network cognition, or training.
- The decision must originate in native learner code using public evidence and native verification; educator/adapter/evaluator may not choose the correct outcome or supply gold/desired decisions.
- Parser/language interpretation is advisory and never vetoes HRL access to independently grounded evidence; this experiment uses structured public observations only.
- Preserve frozen baseline `5334647cba1ce42146328754347ecf628b49901b`, M1-R2, historical versions and all journals/checkpoints.
- Conflict detection is not the same as justified revision; retain all conflict/retraction provenance.
- HRL superiority is not assumed; evaluate causal contribution with ablations/classical reference.

## 2. Reuse plan

| Component | Source/proposed reuse | Frozen/learning status |
|---|---|---|
| Conflict detection | `NEXUS-167R12/hypothesis_runtime.py::DiscoveryRuntime.observe_acquire` (`461-560`), conflict list/journal | Frozen baseline; no edits |
| Candidate hypothesis generation | `HypothesisGenerator.generate` (`92-152`) | Frozen; reusable |
| Independent verification | `ObservableVerifier.verify` (`155-180`), `apply_hypothesis` (`65-91`) | Frozen; reusable |
| Commitment store / schema semantics | `DiscoveryRuntime.schemas`, `journal/save/load` (`579-638`) | Frozen; new experiment references/uses public APIs and preserves journal provenance |
| Explicit retraction | `DiscoveryRuntime.retract` (`562-577`); S/Tier4 `retract` for lexical commitments if applicable | Frozen; invoke only through native decision policy |
| HRL/Frontier decision primitive | `nexus039_frontier_core.FrozenFrontierEngine.distances` / `eval_academy_worlds` (`42-107`); `NEXUS-128/relational128.LocalRelationalSelector`; `NEXUS-126/frontier126.FrontierEvidenceSelector` | Frozen checkpoints (`runs/NEXUS-007/replay/selected.pt`, `runs/NEXUS-005R7/frontier_deep/selected.pt`, `runs/NEXUS-006/controller.pt`, `runs/NEXUS-008/verifier.pt`); no training |
| HRL planning/operations | `nexus021r1.graph` / `Composer.paths` (`15-38,82-99`) optional schedule of reconsideration contracts | Frozen; host/native catalog supplied; no truth authority |
| Persistent memory/provenance | Component journal formats; new versioned reconsideration journal around R12 schema journal; M1-R2 content-only `tril-state-v1` projection pattern (`m1_runtime.py:143-191`) | New versioned experiment state; baseline untouched |
| M1 adapter | M1-R2 remains untouched; a future new adapter version may expose accepted native reconsideration outcomes only after independent validation | Not modified/implemented now |

## 3. Minimal new mechanism and sufficiency justification

Existing R12 components provide detection, generation, verification, manual retraction and persistence, but no policy linking them. Existing historical reconsideration (`nexus076r2`, `nexus075r3`, `nexus090r4`) is domain-specific, uses explicit Python/verifier triggers, and does not operate on current R12 schema commitments. HRL/Frontier selects over caller-built graphs and does not generate/verify hypotheses or define truth-maintenance semantics.

The **minimal genuinely new mechanism** proposed is therefore a versioned native **Reconsideration Controller/Policy** (`NEXUS-173-B`, design sketch) that:

1. receives a native R12 conflict record and the prior commitment provenance;
2. assesses retained and corrective public evidence through existing `ObservableVerifier`/`apply_hypothesis`;
3. invokes existing R12 `HypothesisGenerator` for alternatives over retained+corrective public experiences;
4. verifies alternatives with existing `ObservableVerifier`;
5. uses existing HRL/Frontier selector/planner (or explicit native evidence policy where HRL is not technically meaningful) to select among verified options only;
6. emits a justified outcome (`RETAIN`/`RETRACT`/`REVISE`/`ABSTAIN`/`REQUEST_EVIDENCE`) with full provenance;
7. applies the outcome only through existing native commitment/retraction/journal operations and persists the decision record.

This is **not** a new trained neural module, parser, LLM, or hidden semantic solver. It is a bounded native orchestration/decision-policy layer over existing mechanisms. The experiment must explicitly test whether this new policy generalizes on independent public/held-out fixtures; if it encodes answer-specific conditions, it fails the task's non-negotiable rules.

## 4. Proposed cognitive cycle

### Step 1 — Observation

- Use only public structured evidence: `before_after_world_state` observations with public tokens/inventories, and (if later approved) structured public feedback observations. No raw-language hidden parse, no evaluator gold, no hidden answer/desired decision.
- Record provenance: observation id/type, tokens, before/after inventories, source/public/curriculum/session context, evidence hash/provenance.
- Existing route: R12 `observe_acquire` (native baseline public API).

### Step 2 — Conflict detection

- Existing `DiscoveryRuntime.observe_acquire` detects conflict against committed schema and returns `conflict`; record conflict id, prior schema key/roles/evidence anchors, new observation id(s), timestamp-free stable semantic fields.
- Conflict is retained in a new versioned journal linked to R12 journal; old schema/conflict history is not deleted.
- If observation is ambiguous/insufficient, retain `no_commitment`/evidence need and do not force conflict.

### Step 3 — Evidence assessment

- Re-run/verify existing public experiences plus corrective evidence using `ObservableVerifier.verify` and `apply_hypothesis`.
- Determine per candidate/prior:
  - supported (verified on retained public experiences);
  - contradicted (fails public observation replay);
  - insufficient/ambiguous (missing evidence or multiple worlds);
  - irrelevant/unrelated knowledge (must remain untouched).
- Use existing epistemic utilities only where domain fits; do not import a new external solver. Record verification trace and anchors/failures.
- Evidence assessment must distinguish evaluator gold from public observations; gold never enters learner processing.

### Step 4 — Reconsideration / alternative generation

- Invoke existing `HypothesisGenerator.generate` over retained plus corrective public experiences to propose alternative positional schemas (bounded).
- Also retain the prior schema as an explicit candidate hypothesis for comparison (`RETAIN` option).
- Do not let adapter/educator choose alternatives or desired outcome.
- Bound search/hypotheses by declared resource limits; report resource consumption/unavailable.

### Step 5 — Verification

- Each candidate hypothesis: `ObservableVerifier.verify`; schema consistency with all retained public experiences; `apply_hypothesis` prediction checks; optionally S/Tier4 verification for lexical commitments if the experiment scope includes them.
- Every outcome requires a verification trace: public evidence used, anchors, failures, ambiguity, prior schema provenance, candidate identity.
- If multiple alternatives remain verified and consistent, use frozen HRL/Frontier option graph selection (see §5) or explicit native abstention; never adapter/educator selection.
- For `RETRACT`, require sufficient corrective public evidence that falsifies prior commitment in the declared domain and no verified replacement; for `REVISE`, unique verified alternative consistent with retained evidence; for `RETAIN`, prior verified and alternatives not justified; for `REQUEST_EVIDENCE`/`ABSTAIN`, insufficient/ambiguous evidence or unresolved conflict.

### Step 6 — Justified native decision

Decision outcomes and generic preconditions (policy over verification state, not answer lookup):

| Outcome | Generic native condition | Persistent update |
|---|---|---|
| `RETAIN` | Prior schema verified against retained public evidence; corrective evidence is rejected/misleading or not sufficient to falsify; no justified alternative | Keep schema; append decision/evidence record; no schema deletion |
| `REVISE` | Unique alternative schema verified against retained + corrective public evidence; prior contradicted/less supported under declared evidence criteria | Record prior/alternative/verification; replace commitment only through native operation; retain old schema provenance and conflict |
| `RETRACT` | Sufficient public corrective evidence falsifies prior; no verified replacement schema | Invoke existing `retract` native operation; record retraction + provenance |
| `ABSTAIN` | Evidence contradictory/ambiguous or native verification cannot decide | No commitment change; record conflict/uncertainty/evidence need |
| `REQUEST_EVIDENCE` | Missing public evidence; neither prior nor alternative can be verified; evidence need identifiable from native structure | No commitment change; record explicit evidence request/need; do not fabricate zero/answer |

The policy must be generic and domain-structured; no condition may encode a particular test answer, phrase, expected outcome, or hidden hypothesis. If a new mechanism is judged necessary beyond generic policy, record its explicit necessity and test it separately; do not label orchestration as a new cognitive primitive without evidence.

### Step 7 — Persistent memory update and cold reload

- Append to new versioned reconsideration journal: conflict id, prior schema, evidence ids/provenance, generated alternatives, verifier traces, HRL/planner traces (calls/checkpoint hashes if used), chosen outcome, applied retraction/revision record, decision rationale fields (generic evidence-state fields, not gold).
- Preserve R12 journal schemas/conflicts/retractions in existing formats; do not rewrite historical journals; save via new versioned snapshot/manifest path compatible with `tril-state-v1` content-only semantics (excluding ownership/session/admin/transient from content digest as applicable).
- Verify cold reload in new process reproduces content state digest, journal integrity, conflict/retraction provenance and decision outcome; no partial restore; no evaluator/admin state enters cognitive content.
- `tril-state-v1` content hash should change only with actual persistent cognitive content change; admin/reconsideration logs kept in appropriate separate scope/provenance; do not conflate.

## 5. Can existing HRL/Frontier govern this without new training?

**Answer: partially, as a frozen selector/planner; not as a complete belief-revision policy.**

- **Can be reused without training (yes):**
  - `FrozenFrontierEngine.distances` (`nexus039_frontier_core.py:42-69`) for bounded reachability over candidate/evidence/option graphs;
  - `eval_academy_worlds` (`71-107`) for conjunction-world candidate verification if worlds encode public evidence/constraints;
  - `LocalRelationalSelector`/`FrontierEvidenceSelector` for candidate-local evidence selection if graph construction is transparent;
  - `nexus021r1.Composer` for scheduling `observe -> verify -> reconsider -> retract/commit` operations over a native catalog.
- **What HRL cannot do alone:**
  - detect contradiction or represent commitment truth/uncertainty;
  - generate hypotheses or decide what is independent evidence;
  - implement generic truth maintenance/retraction semantics without a policy;
  - guarantee causal advantage over exact BFS/classical graph checkers. Existing source audit shows graph-encoded semantics already determine reachability in inspected R12/Academy/planner patterns; HRL can have genuine decision responsibility within encoded constraints but superiority is unestablished.
- **Proposed governance design:**
  - Use HRL/Frontier for a **bounded option-selection step** among already-generated, independently verified candidate outcomes/evidence graphs, with explicit public graph construction; require real frozen checkpoints, fail closed if unavailable.
  - Also use HRL planner (optional) to schedule reconsideration suboperations, but keep the evidence/verification policy native and transparent; HRL does not decide what counts as truth.
  - **No hidden fallback:** if HRL unavailable, experiment reports `BLOCKED`/`ABSTAIN` unless a separately declared control arm (compatibility/classical/random/edge-ablated) is being evaluated; no undeclared Python fallback claimed as HRL.
  - **Causal isolation:** include HRL-active vs disabled/BFS/ablated arms; do not claim HRL superiority unless controlled comparison isolates contribution. If graph is complete-clique/structurally redundant, report that honestly.

If the experiment's bounded graph cannot make HRL causally meaningful, the design should still test the native reconsideration policy and report HRL as a baseline/selection component, not force HRL into a redundant role.

## 6. Minimal experiment boundary and non-goals

**Proposed experiment package (future, not created now):** `NEXUS-173-B/` (separate version; read-only baseline parent; no edits to NEXUS-167R12, frozen components, HRL checkpoints, or NEXUS-172-M1-R2).

Scope:
- bounded structured R12 schema commitments on public before/after synthetic experiences (small declared delta primitive world; exact domain from R12 baseline);
- conflict-linked corrective public observations via native `observe_acquire`;
- native reconsideration cycle and versioned journal;
- public dev fixtures + evaluator-custody independent exam (protocol in `JOINT-EVALUATION-PROTOCOL.md`).

Non-goals:
- no general natural-language belief revision or raw-language exam;
- no new training or neural architecture;
- no replacement of L/W/P/C/S/Tier4/R12 or M1 adapter;
- no capability promotion, sealed exam access, external LLM, or automatic change to M1-R2;
- no claim of HRL superiority without ablation/classical isolation;
- no implementation until separate explicit authorization.

## 7. Risks and falsification

- **Hardcoded policy risk:** outcome mapping could accidentally encode test answers. Mitigation: generic evidence-state policy, public specification, independent evaluator fixtures, negative controls, no fixture-specific branches, source audit.
- **HRL redundancy risk:** graph construction may pre-encode outcome; mitigate with independent BFS/classical reference and graph ablations; report equivalence honestly.
- **Knowledge-loss risk:** revision/retraction could delete unrelated schemas; test preservation category and provenance journals.
- **Persistent identity risk:** new journals must remain content-only for cognitive digest and separate admin/session; cold-reload checks; no continuation mistakes.
- **Conflict conflation risk:** do not report conflict recorded as revision; report `ABSTAIN`/`RETAIN`/`REVISE`/`RETRACT` separately with evidence.
- **Scalability/domain risk:** bounded R12 synthetic mini-world; results do not establish general cognition or M1 raw-language competence.

Stop after design; await owner authorization for implementation and René's independent evaluation protocol.
