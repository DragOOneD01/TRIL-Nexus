# M1-R2 Static Review Against the Educational Contract

**Audit:** NEXUS-173-A — M1-R2 Review & Native Epistemic Reconsideration Audit  
**Mode:** STATIC ANALYSIS ONLY. No Python script, test, model, checkpoint, training run, adapter subprocess, or examination was executed by this audit.  
**Location of deliverables:** `D:\TRIL-Storage\Audits\NEXUS-173-A-DESIGN\` (outside the repository because the concurrent NEXUS-172A storage audit requires the repository to remain unchanged).

## 1. Source and evidence provenance

| Item | Exact reference | Audit treatment |
|---|---|---|
| Frozen native baseline | `5334647cba1ce42146328754347ecf628b49901b` | Local source inspection; no native file modified or executed |
| Educational contract | `NEXUS-170-DESIGN-B-R2R2-R1` @ `8b16ca157218c6e1a5d3c593f5cf97f295e971a1` | Local contract/specification/schema/fixture inspection |
| Pinned M1-R2 implementation | `tire0011/TRIL-Nexus` @ `8e660cd58ca5b12fdd60c3f2ed0d7d33b6f394a7`, `NEXUS-172-M1-R2` (`README.md`, `m1_adapter.py`, `m1_runtime.py`, `m1_wire.py`) | Read-only retrieval of pinned commit contents and static line inspection; Git blob SHA-1s from the pinned tree: README `e80ebd0c65bfd06215a812493b4dff7ad2d09981`, adapter `8604e015a15d8b586680bef0416cf90fb0e5a109`, runtime `a8bfc622891ec121ba89f16cd0bd5e4f108fa28f`, wire `45cd839a7c1eb05cdb349fd2e8134f42dcd2cee5` |
| Pinned evaluator evidence | `tire0011/tril-nexus-evaluation` @ `33e2bc4e0e74d30ef46374cb7ec6d77ccec2664b` | Read-only inspection of published Phase 19–23 reports/results; Phase 24 directory is **not present** at this pinned commit despite a publication note mentioning a Phase-24 rerun |
| Published phase evidence inspected | `phase21/results/phase21-results.json`, `phase22/results/phase22-results.json`, `phase23/results/phase23-results.json`, `phase23/results/phase23-enforcement-r2.json`, `phase23/results/phase23-enforcement-r2verify.json`, `phase23/results/phase23-hard-learning-results.json`, `PHASE19-23-PUBLICATION-NOTES.md`, Phase 21/22/23 reports | Treated as **externally reported/published evidence**, not independently reproduced by this audit |

**Separate status fields:**

- **Static source verification:** `COMPLETE` for available pinned sources.
- **Independent runtime reproduction:** `NOT_RUN` (forbidden by task).
- **Phase 24 evidence availability:** `UNAVAILABLE` at the pinned evaluator commit.
- **M1-R2 static contract conclusion:** `PARTIAL` — structurally recognizable M1 adapter with genuine native routing, but several concrete contract/accounting/lifecycle deviations below.
- **Capability promotion:** `NONE`; no implementation or change authorized.

## 2. Executive judgment

M1-R2 is a real, versioned adapter/runtime/wire package that reuses the frozen native components rather than replacing them with an LLM or a hidden parser. Static inspection supports the claims that:

- protocol/version/schema/profile constants match R2R2-R1 (`m1_wire.py:17-21`);
- native learner construction loads frozen L/W/P/C/S/Tier4/R12 sources (`m1_runtime.py:23-31,60-81`);
- HRL/Frontier selection is only initialized with frozen checkpoint configuration and is used on the R12 discovery path (`m1_runtime.py:84-140,276-291`);
- raw-language examination is declared unsupported and returns unsupported without fabricating an answer (`m1_adapter.py:653-662`, `m1_runtime.py:293-302`);
- autonomous reconsideration is explicitly declared unsupported (`CAPABILITY_DECLARATION`, `m1_adapter.py:62-69`) and feedback is evidence-only;
- the core save/reload path validates identity/inventory/hashes/manifest and swaps the learner only after verification (`m1_adapter.py:732-899`).

However, static inspection does **not** support treating M1-R2 as fully compliant or as evidence of autonomous epistemic reconsideration. Concrete deviations and gaps are recorded in §4. The most material are:

1. **Canonical numeric domain non-conformance** in `m1_wire.py` (rejects contract-admitted exponent-form numbers such as `1e21`).
2. **Incomplete continuation/session-change lifecycle** (`tril-continuation-v1` absent; reload requires identical `session_id`; snapshot namespace includes session).
3. **Incomplete `tril-mutable-state-v1` projection** in `op_save`.
4. **Resource/evidence accounting gaps** despite the claim that all nine per-event budgets are enforced.
5. **`op_feedback` returns `accepted/consistent` even when a native conflict is recorded**, and does not trigger reconsideration.
6. **No autonomous reconsideration**; this is a capability/integration gap, not merely a logging omission.

Published Phase 21–23 evidence is consistent with substantial Tier-4/resource/lifecycle behavior, but it is external evidence and does not reproduce the defects above; its own tests did not exercise the missing continuation/feedback/query/numeric cases.

## 3. Contract-by-contract static assessment

### 3.1 Protocol, schema and wire envelope — PASS (static)

- `PROTOCOL`, `VERSION`, `SCHEMA_VERSION`, `PROFILE`, `HASH_ALGO` match the R2R2-R1 constants (`m1_wire.py:17-21`).
- `SchemaSet` loads pinned R2R2-R1 schemas and validates request envelope, per-op payload and final response (`m1_wire.py:126-164`; `m1_adapter.py:918-923,980-984`).
- `handle` checks required envelope fields, protocol/version/profile and profile-not-supported behavior (`m1_adapter.py:902-923`).
- `max_wall_ms` exact alias check uses exact rational comparison (`m1_adapter.py:924-930`); static and published Phase-23 evidence agree this is checked.
- No external LLM/parser/semantic-repair generation was found in adapter/runtime source.

**Caveat:** Schema validation is structural; it does not verify semantic authenticity, lifecycle invariants or independent correctness, consistent with the contract's own statement.

### 3.2 Native cognitive authority and reuse — PASS with integration caveats

- `NativeLearner._build` constructs the frozen baseline components through their own constructors with the declared dependency topology `L -> W -> P -> C -> S`, Tier-4 and standalone R12 (`m1_runtime.py:60-81`).
- `route_teach_item` maps declared stage/shape to native `acquire`/`learn`/`learn_phrase`/`learn_structure`; annotation is passed only to native acquire as supervised evidence (`m1_runtime.py:194-258`).
- `route_observe` routes only public before/after observations to `R12.DiscoveryRuntime.observe_acquire`; single-world state and surface text abstain/unsupported rather than fabricating (`m1_runtime.py:260-274`).
- `route_discover` calls `R12.discover` with a real frozen HRL selector; when the selector is not initialized it returns a blocked route rather than a compatibility fallback (`m1_runtime.py:276-291`).
- `route_query` routes structured probes to `R12.predict_sentence`, `R12.equivalent` or `S.verify_claim`; raw language is unsupported (`m1_runtime.py:293-319`).
- No adapter-side hypothesis generation, answer key lookup, grading, semantic parsing or tutor-directed decision was found.

### 3.3 Hidden cognitive decisions — mostly clean; specific adapter policy issues

No hidden free-language/semantic/answer-generation decision was found. Routing by declared stage and observation type is integration logic, not semantic interpretation. However:

- `base_resp` always emits `examination_mode={is_examination: true, state_mutation_allowed: false, mutations_observed: false}` (`m1_adapter.py:199-201`), including education/mutating operations; this is at least semantically misleading relative to the education-vs-examination distinction in `EXAMINATION_ISOLATION_CONTRACT.md`, even if schema-valid.
- `op_feedback` hard-codes `loutcome="accepted", cstatus="consistent"` (`m1_adapter.py:617-621`) regardless of whether routed native observations returned `conflict`; the trace notes conflicts separately (`m1_adapter.py:609-616`). That under-reports conflict in the cognitive outcome.
- The main loop catches every exception (after `WireError`) as `rejected_invalid_request` with `request_id/event_id=None` (`m1_adapter.py:1070-1093`), so unexpected native execution/persistence failures can be misclassified as invalid requests rather than `execution_failure`.
- Response `response_text` is a serialization of the native result (`m1_adapter.py:663-675`), not new cognition; this is integration, not a hidden answer generator.

### 3.4 Evidence accounting — PARTIAL

The adapter does perform some real accounting: `_account` maps native result statuses to consumed/rejected items with reasons (`m1_adapter.py:220-236`); teach/observe payload counts are generally consistent on complete batches. Static gaps:

1. **Partial budget batches omit unexecuted offered items** from `evidence_accounting`: `op_teach`/`op_observe` call `_account` on `items[:len(results)]` after `BudgetExhausted` (`m1_adapter.py:425-437,498-509`) while payload `offered` is the full request count; the contract requires partial/deferred items to be explicit with budget/resource reason, not omitted.
2. **Feedback `public_evidence_refs` are marked `processed`, not `consumed` or `rejected`**, while only `public_observation` is routed natively (`m1_adapter.py:558-601`). The evidence contract requires final dispositions/reconciliation; ledger-only refs have neither a consumed nor rejected disposition; compatibility payload `offered` counts feedback objects, not the same evidence-item multiset as `evidence_accounting`.
3. **Feedback derives synthetic `ev-` target ids** from `fb-*` ids when `target_evidence_id` is absent (`m1_adapter.py:569-576`); those ids are not offered evidence ids from the request and provenance is synthetic administrative derivation.
4. **Query context refs are not accounted**: `op_query` ignores query context/evidence references and always emits zero evidence accounting (`m1_adapter.py:623-693`), contrary to the evidence contract's query context accounting requirement.
5. **Discovery acquisition is not accounted as consumed**: `op_observe` routes observations through `observe_acquire` and then separately through `route_discover` (`m1_adapter.py:476-511`); `_account` uses only observe results. The evaluator's own Phase-22 report explicitly records `offered=6, consumed=0` for observations that caused native discovery/acquisition. This is at least a serious accounting semantics inconsistency and should be resolved before Tier-5 claims.
6. **Duplicate evidence ids** are not assigned `repeat_of`/duplicate provenance in adapter item construction (contract §1/§3 requires duplicates tracked, not silently repeated).

### 3.5 Resource limits: enforced, measured, or overstated? — PARTIAL

Static inspection confirms real enforcement for several limits, but not all claims:

- **Pre-execution item/char limits:** `max_teach_items`, `max_observe_items` via `_check_pre_counts` (`m1_adapter.py:352-360,415-416,469-470`); `max_feedback_items` separately (`m1_adapter.py:548-552`); `max_query_chars` separately (`m1_adapter.py:626-631`). `max_evidence_items` is checked only in teach/observe, not feedback or query.
- **`max_query_chars` uses `len(json.dumps(q, ensure_ascii=False))`** (`m1_adapter.py:626-628`) rather than Unicode code points of canonical TRIL-CJ-1 JSON text; default `json.dumps` adds whitespace and does not enforce canonical formatting. This is a unit/measurement deviation from `RESOURCE_BUDGET_CONTRACT.md`.
- **`max_steps`** is pre-checked before each `_dispatch` (`m1_adapter.py:251-257`), and steps increments only when route does not contain `"unrouted"` (`268-269`). However `route_discover` returning the blocked route string does not contain `"unrouted"` and still increments a step even though no native discovery ran (`m1_adapter.py:493-495`, `m1_runtime.py:276-281`).
- **`max_wall_seconds`** is measured monotonic steady-state from first native dispatch; startup/checkpoint load is excluded via `startup_wall`/startup bucket (`m1_adapter.py:95-110,251-283,295-298,316,383-386`). Pre-check before later calls uses `>` rather than `>=`; first dispatch is not preempted when `t0 is None`; measured overrun is reported `resource_exhausted`, which is honest per code but must not be described as preemption.
- **`max_hrl_calls`** is pre-checked for discovery only when an HRL selector exists (`m1_adapter.py:482-492`) and measured as engine calls delta after calls (`270-277`); paths proven not to invoke HRL measured zero; active HRL path is covered. It is not a general pre-check for every possible native call path.
- **`max_candidate_evaluations`** is accumulated after discovery from `generator_proposals` (`m1_adapter.py:286-293,496-497`); measured overrun, no preemption.
- **`max_wall_ms`** alias exact equality is checked (`m1_adapter.py:924-930`).
- **`budget_enforcement_status` is hard-coded `"ENFORCED"` and `unavailable_metrics` hard-coded `[]`** in `_resource` (`m1_adapter.py:325-326`); it is not conditionally derived from which limits were observed/enforced. This is inconsistent with the contract requirement that status be `ENFORCED` only when every configured limit was actually enforced and that unobservable metrics be `UNAVAILABLE`/`NOT_ENFORCEABLE_UNAVAILABLE` (no UNAVAILABLE path exists in the adapter).
- **Cumulative session scope is incomplete:** `CUM_REPORT_KEYS` omits `startup_wall_seconds`, `cold_reload_wall_seconds` and `events`, and `_resource` builds `cumulative_session` only from `CUM_REPORT_KEYS` (`m1_adapter.py:75-82,305`). The contract requires cumulative scope to include unique events plus actual startup/cold-reload costs; the response reports startup separately and cumulative_session omits those fields. Phase-23 test only verifies selected durable steps/events.
- **Replay transport/admin cost:** idempotent replay increments `transport_attempts` in the returned copy (`m1_adapter.py:951-975`) but does not persist the updated replay/transport accounting to the durable ledger and does not add a new ledger entry; whether this counts as "recorded" is ambiguous/weak.
- **Persistence failure swallowed:** `handle` catches `_persist_ledger` exceptions and returns success (`m1_adapter.py:1007-1010`), contrary to fail-closed integrity expectations; the comment says not to fabricate success but the function still returns success.
- **Pre-execution `WireError(resource_exhausted)` responses** (`main`, `m1_adapter.py:1036-1069`) omit full `resource_consumption.accounting` scopes and item-level rejected budget accounting; schema-valid but not full R2R2 accounting.

### 3.6 Canonical serialization and numeric closure — FAIL (static defect)

**Concrete defect in `m1_wire.py:57-80`:**

```python
elif isinstance(v, float):
    if v != v or v in (float("inf"), float("-inf")):
        raise CanonicalizationError("non_finite_number")
    if v.is_integer() and abs(v) > SAFE_INT_MAX:
        raise CanonicalizationError("unsafe_integer")
```

This rejects every finite float with an integer value whose absolute value exceeds `2^53-1`, regardless of its canonical text. The R2R2-R1 contract (`CANONICAL_NUMERIC_CLOSURE_REPORT.md` §2; `tests/tril_canonical.py:94-106,212-218`) rejects only when the **canonical serialization is a bare decimal integer token** outside the safe range. Therefore:

- `1e21` is contract-admitted (`1e+21` canonical exponent form), but `m1_wire._check_value` rejects it.
- `1.7976931348623157e308` and other large finite exponent-form values are contract-admitted, but rejected by the adapter.
- `1e20`, `-1e20`, `9007199254740992.0` are correctly rejected by both, but for the wrong general reason in the adapter.
- `canonical_bytes` uses `rfc8785.dumps` directly; it is not the restricted TRIL-CJ-1 implementation and depends on `_check_value` to add the restriction. The evaluator's Phase-21 compatibility report says the evaluator's own `canonical.py` was refined to reject only bare-unsafe integers; that does not change the pinned M1-R2 `m1_wire.py` source.

Static consequence: the adapter's canonical/wire implementation does not implement the R2R2-R1 numeric domain consistently. No claim of numeric contract compliance should be made until corrected in a new version and tested.

### 3.7 Persistence, replay and state integrity — PARTIAL

**Strengths (static source):**

- `tril-state-v1` is computed over a content-only projection excluding volatile counters/discovery history and identity/session/admin fields (`m1_runtime.py:143-191`), consistent with R2R2 Clarification D.
- Save writes component journals manually via native `save()` formats, copies the durable admin ledger, computes raw file SHA-256s, manifest sub-digests, writes a manifest atomically in a temp directory and promotes with `os.replace` (`m1_adapter.py:732-770`).
- Duplicate `snapshot_id` is rejected (`738-740`).
- Reload checks request/manifest identity, directory presence, exact expected file inventory, file symlink/file type, raw file hashes, manifest digest, loads into a new learner, recomputes content state digest and only swaps on success (`m1_adapter.py:780-868`).
- Reconstruction and idempotent replay are covered by static code: ledger loading, cross-scope identity rejection, conflicting duplicate rejection, replay zero cognitive consumption (`m1_adapter.py:133-170,932-975`).
- Corrupt on-disk admin ledger now raises `execution_failure` for non-reset operations; reset reinitializes (`m1_adapter.py:133-146`, `handle` `allow_reset` at `932-934`).

**Gaps (static source):**

1. **No authorized continuation/session-change support:** `ns(req)` includes `session_id` (`m1_adapter.py:126-128`), so a new session gets a separate event ledger namespace; `op_reload` identity check includes `session_id` equality (`797-803`) and rejects any snapshot manifest with a different session. There is no `tril-continuation-v1` record, no `old_session_id`/`new_session_id` binding, and no continuation persistence. This conflicts with `SNAPSHOT_MANIFEST_REQUIREMENTS.json` `session_policy` and R2R2 D01/D07/D12 authorized continuation semantics. Published Phase-21/22 tests only exercised same-session cold reload.
2. **`tril-mutable-state-v1` projection is incomplete:** `op_save` computes `"mutable_state_manifest_sha256": domain_digest("tril-mutable-state-v1", {"components": journals})` (`m1_adapter.py:759-760`). The contract requires stable ownership scope (`experiment_id`, `learner_id`, `run_id`, `arm_id`, `seed`), `state_schema_version`, `tril-state-v1` content digest, per-component raw journal byte hashes, admin ledger digest and capability profile, excluding session/snapshot ids (`CANONICAL_SERIALIZATION_SPEC.md` §4). The adapter passes full journal objects instead and omits ownership, state/admin digests and capability profile. This is a digest-scope non-conformance.
3. **Snapshot manifest does not include a verified frozen-component artifact inventory** derived from the approved baseline manifest; it includes `component_hashes` source hashes and `frozen_component_manifest_sha256` over those hashes (`749-765`), but not the full required frozen artifact list/inventory required by `SNAPSHOT_MANIFEST_REQUIREMENTS.json` (which includes frozen source/checkpoint files). It relies on a hard-coded `EXPECTED_SNAPSHOT_FILES` list of learner files rather than deriving expected inventory from the approved baseline manifest (`71-73,816-820`). This is a partial lifecycle conformance gap.
4. **Manifest `files` completeness check on reload only compares present directory entries to expected list, then hashes entries in `manifest["files"]`; it does not explicitly assert `set(manifest["files"]) == set(expected minus manifest)`** (`822-828`). The manifest digest check prevents undetected edits, but independent expected-inventory/manifest correspondence is weaker than contract language requires.
5. **Reload catches a corrupt `event_ledger.json` inside a verified snapshot and silently resets to `{"events": {}}`** (`864-867`), rather than failing closed; if the manifest hash matched a corrupt ledger, this would lose admin event/replay integrity silently. Low probability given hash verification but still contrary to fail-closed spirit.
6. **Admin ledger persistence errors are swallowed** (`1007-1010`); response may claim success while durable replay/state bookkeeping was not persisted.
7. **`state_schema_version` is integer `1`** in `state_hash` (`m1_runtime.py:188-191`) while the R2R2 design fixtures use `"tril-state/1"`; no fixture in the M1-R2 package locks this value; integration compatibility should be verified rather than assumed.
8. **Replay update is not persisted to the ledger** (see resource section), and synthetic replay/transport accounting could diverge from durable admin state.

### 3.8 M1-R2 published claims vs available evidence

The evaluator's pinned commit contains published Phase 19–23 reports/results; no Phase 24 directory exists at `33e2bc4e...`. Treating all evaluator statements as **external evidence, not independently reproduced**:

- Phase-21 compatibility/compat results report **13 pass / 0 fail / 1 unavailable**; the unavailable is historical R1R1 tree-digest reproduction because the evaluator's blob-filtered clone lacked 76/96 blobs (missing evidence, not mismatch).
- Phase-21/22/23 Tier-4 results report **18 pass / 0 fail / 2 not_run**; T4-19 Tier-5 exam and T4-20 autonomous reconsideration are `not_run`/unsupported.
- Phase-22 adversarial review on R1 reports **8 pass / 3 gap / 1 unavailable**: A3 resource enforcement gap, A9 feedback accounting gap, A10 in-memory budget gap, A5 symlink unavailable (`WinError 1314`), plus A4/A2 notes. M1-R2 claims to fix A2/A4/A9/A10/A3; static inspection confirms some fixes but finds residual gaps above (especially max_evidence_items scope, canonical query chars, cumulative accounting, status hard-coding, numeric closure).
- Phase-23 enforcement results on R2 report **18 pass / 0 fail / 2 info** and `phase23-enforcement-r2verify.json` reports the same; the matrix exercises selected cases (`max_hrl_calls`, `max_steps`, `max_candidate_evaluations`, `max_wall_seconds`, `max_wall_ms`, evidence reconciliation, replay, durable cumulative steps/events) but does **not** cover all nine keys on all operations, canonical query length, continuation/session change, mutable manifest projection, or numeric closure of `m1_wire`.
- Phase-23 hard learning reports **15/15 per arm across 5 seeds** (educated outcomes 35 correct + 10 expected abstentions per arm; cold arm expected abstentions on unsupported/unknown; cold reload 45/45 restored), with contradictory observations returning `conflict`, consumed=0, and old commitment persisting; consistent re-observation restores. This supports the limitation diagnosis; it is published evidence, not reproduced here. No HRL-superiority or general-learning/Tier-5 promotion is claimed there.
- The publication notes mention an independent Phase-24 rerun (18/2/0) but the pinned evidence commit contains no Phase-24 artifacts; report that exact limitation instead of treating it as verified. The Phase-23 `r2verify` result exists and reports 18 pass / 2 info.

## 4. Capability status under available static evidence

| Capability/area | Status | Basis |
|---|---|---|
| Native L/W/P/C/S/Tier4/R12 construction and routing | `SOURCE_SUPPORTED` | Frozen constructors and routing inspected; no runtime reproduction |
| Wire protocol/schema validation | `SOURCE_SUPPORTED` | SchemaSet and handle checks; schema fixtures external evidence |
| Frozen HRL initialization on R12 discovery | `SOURCE_SUPPORTED` | `init_hrl` verify frozen config/checkpoint hashes; Phase-21/23 published evidence external |
| Frozen native checkpoint preservation | `VERIFIED_STATICALLY` | Baseline hashes/paths; no files modified; runtime hash checks external |
| Raw-language examination | `UNSUPPORTED` | Explicit unsupported route and capability declaration |
| Structured native probes | `SOURCE_SUPPORTED` | R12 predict/equivalent and S verify_claim routing |
| Autonomous epistemic reconsideration | `UNSUPPORTED` | Capability declaration; feedback evidence-only; R12 preserves old schema; no continuation/revision policy |
| Commitment-linked contradiction handling | `PARTIAL` | Conflict detection/record exists; old commitment persists; restore by consistent observation only; Phase-23 external evidence matches |
| Resource enforcement | `PARTIAL` | Several limits enforced; missing coverage/accounting/status issues listed above |
| Evidence accounting | `PARTIAL` | Basic accounting present; partial/feedback/query/discovery gaps |
| Persistence/cold reload | `PARTIAL` | Strong same-session verify/load; missing continuation/continuation digest/mutable projection completeness |
| Tier-5 independent cognitive evaluation | `NOT_RUN` | No sealed exam/execution; external Phase-23 T4-19 not_run |
| HRL superiority | `NOT_ESTABLISHED` | Existing source/evaluator evidence does not isolate or establish HRL advantage; classical BFS equivalence noted |

## 5. Required static-review verdict

**Overall: `PARTIAL`.** M1-R2 is source-supported as a native-component adapter with real routing and lifecycle checks, and external Phase-21–23 evidence supports bounded Tier-4 operation. It is **not** fully contract-compliant as pinned: the numeric closure defect, missing authorized continuation/session-change lifecycle, incomplete mutable manifest digest projection, and resource/evidence accounting gaps are concrete source findings. Autonomous reconsideration is not implemented and must not be inferred from conflict recording or from historical bounded reconsideration mechanisms. No runtime reproduction or capability promotion is claimed. Stop after this analysis; await explicit authorization before any implementation.
