# Native Reconsideration Gap Analysis

**Audit:** NEXUS-173-A  
**Frozen baseline:** `5334647cba1ce42146328754347ecf628b49901b`  
**Pinned M1-R2 source:** `NEXUS-172-M1-R2` @ `8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7`  
**Method:** static trace of the commitment-linked contradictory-evidence path; published evaluator evidence cited separately and not independently reproduced. No code was executed.

## 1. Target path and exact source trace

### 1.1 Where contradictory evidence enters

There are two learner-visible routes in M1-R2:

1. **Structured observe route.** Request `op="observe"` carries one or more `before_after_world_state` observations. `Adapter.op_observe` (`m1_adapter.py:466-543`) loops each observation through `self.learner.route_observe` (`478-481`). `NativeLearner.route_observe` (`m1_runtime.py:260-274`) extracts tokens and calls `R12.DiscoveryRuntime.observe_acquire(tokens, obs["before"], obs["after"])`. After per-observation handling, `op_observe` also calls `route_discover` on all before/after observations when present (`m1_adapter.py:482-497`; `m1_runtime.py:276-291`).
2. **Feedback route.** Request `op="feedback"` with a feedback item whose `public_observation` is `before_after_world_state`. `Adapter.op_feedback` (`m1_adapter.py:545-621`) routes only that `public_observation` through `route_observe` (`563-566`). Feedback text/type/target fields are otherwise recorded as evidence-only/admin metadata (`577-579,602-616`); `op_feedback` does not call `retract`, `discover` or a revision policy.

For a contradictory observation targeting an existing commitment, the native entry point is therefore **`NEXUS-167R12/hypothesis_runtime.py::DiscoveryRuntime.observe_acquire`**.

### 1.2 Where conflict is detected

`DiscoveryRuntime.observe_acquire` (`NEXUS-167R12/hypothesis_runtime.py:461-560`):

1. `extract_delta(before, after)` derives the single-delta event; missing/ambiguous delta returns `no_commitment` with evidence need (`462-466`).
2. `direct = self._find_schema(tokens)` finds committed schemas matching token positions (`470`; `_find_schema` at `423-433`).
3. For each direct schema it computes expected role values from the observed delta and applies the schema (`472-482`).
4. If **exactly one** signature matches, it returns `status='consistent'` (`483-487`).
5. If none matches, it appends a conflict record to `self.conflicts` with `key` and `reason='observation_conflict'` and returns `status='conflict'` with the existing role positions (`491-498`).
6. Separately, in the schema-key path for a new/open schema, an existing key returns `status='conflict', reason='schema_key_conflict'` (`540-543`).
7. `_select_and_commit` (`240-312`) also records `conflicting_schema` and **does not overwrite** an existing schema with different role positions/roles (`291-299`).

### 1.3 How the existing commitment is represented

An R12 commitment is a Python dict in `DiscoveryRuntime.schemas`, keyed by `_schema_key(length, open_tokens)` (`214-217`). Its fields include:

- `length`, `roles`, `role_positions`, `open_positions`, `open_tokens`, `evidence_ids`, `source` (`300-310`, `546-554`).
- `roles` are the declared positional roles (`owner`, `item`, `quantity`, `ownership` in `ROLES`).
- `open_tokens` fixes observed surface tokens at non-role positions; `role_positions` maps roles to positions.
- `evidence_ids` stores verifier anchor IDs for discovered schemas or `['acquired_observation']` for observation-acquired schemas.

Prediction uses `_find_schema` and `apply_hypothesis` (`423-449`, `65-91`). The journal serializes the schema plus `conflicts`, `retractions`, `acquisitions`, `discovery_history`, `last_discovery` (`579-602`). `predict_sentence` (`435-449`) and `equivalent` (`451-459`) read **only `self.schemas`**, not `self.conflicts`.

### 1.4 Whether conflicting evidence is retained for later reasoning

- **Stored:** yes, conflict entries are appended to `self.conflicts` and serialized by `journal()` / `save()` and reloaded by `load()` (`493-498`, `579-602`, `611-638`). They are diagnostic provenance records.
- **Used for later reasoning:** **no** in the inspected R12 path. `_find_schema`, `predict_sentence`, `equivalent`, `observe_acquire` acquisition and `discover` do not consult `self.conflicts` or use it to score/select/revise schemas. `self.conflicts` is exposed for inspection, but is not an input to generator, verifier, selector, commitment policy or prediction.
- In `op_feedback`, the feedback path does not run discovery after routing (`m1_adapter.py:562-579`), so a contradictory feedback observation records a conflict but does not even trigger alternative generation.
- In `op_observe`, discovery runs over all before/after observations (`m1_adapter.py:482-497`); however, if the old schema key remains and a conflicting hypothesis has the same key, `_select_and_commit` records another conflict and preserves the old schema (`hypothesis_runtime.py:291-299`). Conflict evidence is not turned into a replacement policy.

### 1.5 Why autonomous reconsideration does not occur

The root cause is not absence of conflict detection. The missing link is a **native conflict-triggered reconsideration/decision policy** connecting existing pieces:

- R12 has no method that takes a conflict record, evaluates whether the old commitment is still justified, generates/verifies alternatives against corrective evidence, and chooses `RETAIN`/`RETRACT`/`REVISE`/`ABSTAIN`/`REQUEST_EVIDENCE`.
- `observe_acquire` is fail-closed and explicitly **preserves** the old schema on conflict (`491-498`); it is not a revision algorithm.
- `retract(tokens)` (`562-577`) exists but is an explicit caller action; M1-R2 never calls it.
- `_select_and_commit` refuses to overwrite an existing key with different role structure (`291-299`).
- R12 `discover` runs only when a caller supplies experiences/selector; the feedback path supplies no discovery call, and the observe path does not trigger a conflict-conditioned alternative/retraction decision.
- In M1-R2, `op_feedback` hard-codes `loutcome="accepted", cstatus="consistent"` (`m1_adapter.py:617-621`) even if the native trace records `conflicts_recorded>0` (`609-616`); the adapter neither selects nor requests a revised belief and declares `autonomous_reconsideration: unsupported` (`62-69`).
- The frozen HRL/Frontier selector can select over caller-supplied candidate/evidence graphs, but no current path builds a conflict-reconsideration option graph or calls HRL on conflicting evidence.

Published Phase-23 evaluator evidence is consistent with this static result (external evidence, not rerun): contradictory `observe`/feedback returned `conflict`/consumed=0 while old commitment persisted (`h4_after_conflict`/`h4_after_feedback` correct old belief across seeds); consistent re-observation restored/acquisitioned; T4-20 autonomous reconsideration is explicitly `not_run`/declared unsupported. This corroborates the source trace but is not independent runtime reproduction by this audit.

### 1.6 Whether existing retraction functionality can be invoked natively

- **Yes, as a native method:** `DiscoveryRuntime.retract(tokens)` (`NEXUS-167R12/hypothesis_runtime.py:562-577`) removes a uniquely matching schema, appends a retraction record and returns `status='retracted'`. It requires exact matching token schema and returns `no_commitment` on no/ambiguous match. `SemanticLexicon.retract(concept)` (`NEXUS-167R9/semantic_runtime.py:69-78`) and `Tier4SemanticLexicon.retract(concept)` (`NEXUS-167R11T4/tier4_runtime.py:63-72`) similarly remove concept entries and record retractions.
- **No automatic invocation in M1-R2:** `m1_adapter.py` and `m1_runtime.py` contain no call to `R12.retract` or S/Tier4 `retract`; there is no wire `feedback` field that executes retraction. The capability declaration marks autonomous reconsideration unsupported.
- **L/W/P/C:** no `retract` method was found in these stages; their conflict handling preserves old entries (fail-closed) with conflict lists but no explicit unlearning/retraction primitive.

### 1.7 Whether alternative hypotheses can already be generated and evaluated

- **Generation exists (bounded):** `HypothesisGenerator.generate` (`hypothesis_runtime.py:92-152`) enumerates positional role hypotheses consistent with supplied public experiences. `DiscoveryRuntime.discover` (`314-353`) and `discover_fixed` (`355-420`) pass proposals through `ObservableVerifier.verify` and `_select_and_commit`.
- **Evaluation exists (bounded):** `ObservableVerifier.verify` (`155-180`) replays each hypothesis; `apply_hypothesis` (`65-91`); `_candidate_infos` (`219-238`) creates anchors/goals/relations; `_select_and_commit` selects unique full-goal candidate else compatible_set/inconsistent; optional frozen HRL selector via `LocalRelationalSelector` (`NEXUS-128/relational128.py`) / `FrontierEvidenceSelector` (`NEXUS-126/frontier126.py`) evaluates candidate-to-goal reachability.
- **Not currently triggered by conflict:** `op_feedback` never invokes discovery/generator; `op_observe` discovery is not conflict-conditioned and preserves old schema on same-key conflict; conflicts are not included as an explicit contradiction input/alternative criterion. There is no native ranking of candidate outcomes `RETAIN` vs `REVISE` vs `RETRACT` etc.
- **Other bounded alternative evaluators:** `nexus076r2.propose` (`74-103`) proposes initial+alternate per coordinate via E1; `Revision.run` evaluates via native route/verification; `nexus012r6` chooses/queries in 8-world toy model; Academy `eval_academy_worlds` evaluates all rule-branch worlds. These are domain-specific historical mechanisms, not a general R12 reconsideration evaluator.

### 1.8 Missing cognitive capability vs missing integration/architecture/orchestration

**Distinguish the layers:**

| Layer | Evidence status | Assessment |
|---|---|---|
| Contradiction detection | EXISTS natively (R12 `observe_acquire`, S/Tier4 `acquire`, L/W/P/C conflict fail-closed, `nexus012r6` contradiction abstention) | Not the missing primitive |
| Verification/replay | EXISTS natively in bounded domains (R12 `ObservableVerifier`, native `nexus009` verify/repair, S/Tier4 semantic verification, VM/formula verifiers) | Reusable; not general truth maintenance |
| Hypothesis/alternative generation | EXISTS boundedly (R12 generator; E1 proposals; R12 `discover`; Academy branch worlds) | Reusable for candidate alternatives; no conflict trigger |
| Commitment storage/provenance | EXISTS (R12 schemas/journal; component journals; `nexus010`) | Reusable; conflict list currently diagnostic only |
| Commitment retraction | EXISTS manual (R12/S/Tier4 `retract`) | Execution primitive present; no decision policy |
| Reconsideration decision policy / conflict resolution | **MISSING in current R12/M1 chain** | **Architectural/orchestration/policy gap** — no native mechanism uses conflict evidence to decide retain/retract/revise/abstain/request-evidence; conflict detection is not resolution |
| HRL/Frontier decision authority | EXISTS for bounded graph selection/planning/Academy worlds | Could govern candidate/option selection over an explicit graph; currently not connected to conflict reconsideration; no HRL superiority established |
| General truth maintenance / belief revision | **NOT PRESENT** in baseline; historical bounded reconsideration patterns exist in `nexus076r2`, `nexus075r3`, `nexus090r4` | New native experiment/policy needed; cannot claim existing autonomous reconsideration capability |

**Conclusion:** The Phase-23 persistence of old commitment is primarily a **missing native reconsideration policy/integration** over existing conflict detection, verification, generator, retraction and journal primitives, not evidence that contradiction detection itself is absent. At the same time, a truly autonomous evidence-weighted belief-revision capability is not present in the current M1-R2 chain; historical reconsideration implementations are bounded/domain-specific with explicit verifier-failure triggers and cannot be claimed as general. A minimal versioned native experiment should reuse existing primitives and add only the missing native policy/orchestration, with HRL/Frontier evaluated as a selector/planner rather than assumed to be a revision oracle.

## 2. Decision-path failure summary

```
public contradictory observation/feedback
  -> R12.observe_acquire
     -> conflict detected + self.conflicts.append(...)
     -> return status='conflict' (old self.schemas unchanged)
  -> R12 journal persists conflict record
  -> predict_sentence/equivalent still read old schema
  -> no conflict-triggered generator/verifier/selector/retraction policy
  -> old commitment persists
```

To obtain justified reconsideration, the missing path is:

```
conflict record + prior commitment provenance + public corrective/retained evidence
  -> evidence assessment (what is supported/insufficient/contradictory)
  -> alternative hypotheses generated by existing native generator
  -> alternatives independently verified by existing native verifier
  -> native decision (HRL/Frontier where technically meaningful, or explicit native epistemic policy)
  -> persistent decision/journal update (retain/retract/revise/abstain/request-evidence)
  -> verification and cold-reload reproducibility
```

No implementation of this path is created by NEXUS-173-A. Await explicit authorization before implementation.
