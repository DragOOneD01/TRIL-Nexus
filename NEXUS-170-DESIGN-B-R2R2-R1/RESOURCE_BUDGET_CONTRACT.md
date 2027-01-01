# NEXUS-170-DESIGN-B-R2R2-R1 — Resource Budget Units and Accounting Contract

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; `native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.

Authoritative for resource budgets/accounting. Evidence exposure accounting
remains in `EVIDENCE_ACCOUNTING_CONTRACT.md`; this document defines how
computational/resource usage is measured, scoped, accumulated, reset, reported
and checked without inventing metrics the current native mechanisms cannot
measure. Reference checker: `tests/resource_reference.py`; synthetic cases:
`fixtures/resource_cases.json` (`R01`–`R13`). No native adapter is implemented.

## 1. Existing request `budgets` fields (all required on every request)

All existing request `budgets` fields are **per-educational-event** limits for
one unique educational event execution (not cumulative session/arm limits and
not transport-hop limits). Type/range match `schemas/common.defs.json`.
Unavailable measurements must be reported as `UNAVAILABLE`, never fabricated as
zero. A request budget field whose value is exceeded produces
`protocol_status="resource_exhausted"` (learner error, cognitive
`resource_exhausted`/`unknown`), not a completed cognitive answer.

| Field | Unit | Numeric type / valid range | Measurement method | Enforcement responsibility | Scope / accumulation / reset | Exhaustion behavior | Directly measurable or learner-reported |
|---|---|---|---|---|---|---|---|
| `max_teach_items` | teach items (count of `payload.items` offered) | integer >= 1 | Request payload array length; adapter counts offered items | Adapter pre-execution validation; evaluator independent recount | Per teach educational event; one event only; resets each new event; retries of same event do not re-execute | If offered items > limit: reject before native execution, no exposure/consumption increment; `resource_exhausted` | Directly measurable from request |
| `max_observe_items` | observation items (count of `payload.observations`) | integer >= 1 | Request payload array length | Adapter pre-execution; evaluator recount | Per observe event; resets each event | Pre-execution reject as above | Directly measurable |
| `max_feedback_items` | feedback items (count of `payload.feedbacks`) | integer >= 1 | Request payload array length | Adapter pre-execution; evaluator recount | Per feedback event; resets each event | Pre-execution reject as above | Directly measurable |
| `max_query_chars` | Unicode code points (chars) of canonical TRIL-CJ-1 JSON text of the `query` payload | integer 1..100000 | Adapter canonicalizes query payload per TRIL-CJ-1 and counts Unicode code points; evaluator recomputes | Adapter pre-execution; evaluator | Per query event; reset each event | Pre-execution reject as above | Directly measurable |
| `max_wall_seconds` | wall-clock seconds (steady-state event execution) | number > 0 | Monotonic clock elapsed from native dispatch start to result/completion or timeout; excludes process startup/checkpoint/load/cold reload and transport wait | Adapter timer boundary; evaluator timeout/accounting | Per event; not cumulative; reset each event; startup/cold reload separate | Exceeding during native execution: `resource_exhausted`, partial actual consumption recorded; no completed conclusion | Directly measurable by adapter/evaluator (or `UNAVAILABLE` if unavailable) |
| `max_steps` | discrete cognitive/adapter-native step = one adapter-dispatched native cognitive callable invocation (not internal loop iterations) | integer >= 0 | Adapter invocation counter at native callable wrapper; evaluator recount from trace where available | Adapter wrapper; evaluator | Per event; reset each event | Runtime limit exceed/exhaustion -> `resource_exhausted`; actual partial steps counted | Directly measurable at adapter boundary; if wrapper cannot instrument report `UNAVAILABLE` |
| `max_hrl_calls` | HRL/Frontier engine reachability calls (engine `calls` delta) | integer >= 0 | Native HRL engine call counter where HRL is invoked (R12/R12R1/R169A); adapter call counter otherwise; paths proven not to invoke HRL may report measured 0 only when wrapper instrumentation confirms no call | Adapter/HRL wrapper; evaluator | Per event; reset each event | Runtime exceed/exhaustion -> `resource_exhausted` | Directly measurable via engine counter; otherwise `UNAVAILABLE` |
| `max_candidate_evaluations` | candidate hypotheses submitted to native verification/selection (e.g., R12 `generator_proposals` per discover case, summed per event) | integer >= 0 | Adapter wrapper counter around native verification/selection or native report count where exact; evaluator recomputes from native report | Adapter/native wrapper; evaluator | Per event; reset each event | Runtime exceed/exhaustion -> `resource_exhausted` | Directly measurable where native reports/ wrapper instruments; otherwise `UNAVAILABLE` |
| `max_evidence_items` | offered evidence items in the event (count of evidence/feedback/context items offered, multi-set entries counted) | integer >= 0 | Request payload evidence/feedback/context items; adapter counts; evaluator recount | Adapter pre-execution; evaluator | Per event; reset each event | Pre-execution reject as above; item-level rejected accounting with budget reason may be recorded; no native execution | Directly measurable |
| `max_wall_ms` (optional alias) | integer milliseconds | integer >= 0 | Must exactly equal `max_wall_seconds * 1000`; if supplied mismatch invalid request (`max_wall_ms_alias_mismatch`); canonical unit remains seconds | Adapter validation; evaluator | Alias only, no separate cumulative value | Invalid mismatch -> protocol invalid request; otherwise same wall enforcement | Directly measurable |

**Scope clarifications:** `budgets` are **per-request / per-educational-event**
limits. **Cumulative session budgets** and **cumulative experimental-arm
budgets** are evaluator/experiment-configuration budgets tracked from the
adapter/evaluator event ledger (sum over unique executed events plus actual
startup/cold-reload costs per declared scope), not inferred from a single
request's `budgets`. They reset only at a new session or new arm/run as
declared by the experiment config. **Per-request transport limits** (message
size/timeouts/retry attempts outside cognitive budgets) are separate from the
per-event cognitive budgets; transport retries do not create a new educational
event or reset cognitive budgets.

## 2. Response `resource_consumption` and explicit accounting scopes

Existing required response fields remain: `steps`, `hrl_calls`,
`candidate_evaluations`, `wall_seconds`, `evidence_items_consumed` (optional
`wall_ms`). R2R2 schema extends metric values to allow the explicit string
`"UNAVAILABLE"` in addition to non-negative numeric values; existing numeric
fixtures remain valid. R2R2 adds an optional `accounting` object
(`resourceAccounting`/`resourceScopeAccounting` definitions) for explicit
scope separation; it is optional for schema compatibility with historical
fixtures but required for R2R2 M1 full accounting when a field is relevant and
measurable:

- `cognitive_executions`: integer count (0 for idempotent replay/rejected
  duplicate/pre-execution limit; 1 for an executed/interrupted/runtime-exhausted
  native event execution attempt; cumulative scopes sum attempted native
  executions);
- `transport_attempts`: transport attempts (transport/admin scope; not cognitive
  steps);
- `startup`: process startup/checkpoint loading/learner initialization/cold
  reload cost bucket (startup wall seconds, counts; once per actual occurrence);
- `steady_state`: per-event native cognitive execution cost (`steps`,
  `hrl_calls`, `candidate_evaluations`, `wall_seconds`,
  `evidence_items_consumed`, optional `wall_ms`, `cognitive_executions`);
- `transport` and `administrative`: actual transport/administrative/verification
  costs (attempts, wall seconds), separate from cognitive steady state;
- `cumulative_session` / `cumulative_arm`: cumulative totals maintained by
  adapter/evaluator from unique events + actual startup/cold reload costs;
- `unavailable_metrics`: explicit list of metric names whose value is
  `UNAVAILABLE`; `budget_enforcement_status`: `ENFORCED` or
  `NOT_ENFORCEABLE_UNAVAILABLE`; no unavailable metric is replaced by zero.
- If an unavailable metric has a configured limit, enforcement status is
  `NOT_ENFORCEABLE_UNAVAILABLE`; evaluator records unknown compliance, not a
  successful budget check and not fabricated zero. Missing/unmeasured native
  metric must be reported explicitly; speculative metrics not measurable by
  current native mechanisms are not added.

`resource_consumption.evidence_items_consumed` must equal the evidence
accounting consumed count when measured (see `EVIDENCE_ACCOUNTING_CONTRACT.md`);
if impossible to measure, report `UNAVAILABLE` and do not invent zero, and
record the limitation.

## 3. Startup, cold reload, retry and failure accounting

- **Initial process startup:** measured once per actual process start
  (process startup/checkpoint loading/learner initialization wall seconds) in
  startup bucket; not charged to per-event steady-state `wall_seconds` unless
  experiment config explicitly declares otherwise; evaluator reports startup
  and steady-state separately.
- **Cold reload:** measured once per actual cold reload (fresh process,
  checkpoint/journal load, verification/restoration wall seconds) in startup/
  cold-reload bucket; report separately from steady-state event reasoning cost.
  Cold-reload cost is not hidden and does not count as a new educational
  exposure.
- **Original educational event execution:** steady-state cognitive execution
  counted once in `cognitive_executions` and per-event consumption; items
  offered/processed/consumed/rejected accounted per evidence contract.
- **Identical transport retry / duplicate educational event with new request
  ID (idempotent replay):** MUST NOT be reported as a second educational
  exposure or second cognitive execution; cognitive steady-state consumption is
  zero; cumulative exposure/consumption unchanged; `replayed:true`. Actual
  additional transport/verification/administrative costs MUST still be
  recorded in transport/administrative buckets (not concealed) and may be
  positive; transport retry does not reset or duplicate event budgets.
- **Rejected conflicting duplicate:** no exposure/consumption/cognitive
  execution; transport/admin cost recorded if incurred; protocol/identity
  integrity rejection recorded separately; distinct from unsupported/abstain.
- **Failed or interrupted execution:** actual partial exposure/consumption up
  to failure is reported (steps/HRL/candidate/wall/evidence consumed and
  item dispositions); outcome `interrupted_failure` or `resource_exhausted`;
  never reported as successful completed answer; no transactional rollback or
  exactly-once atomicity guarantee is claimed unless implemented and separately
  validated by future adapter (Tier 4 `NOT_RUN`).

## 4. Fair experimental comparison and accounting separation

Preserve five distinct quantities: **offered exposure**, **processed
exposure**, **consumed exposure**, **rejected exposure**, and **actual
computational consumption**. Identical offered exposure does not imply
identical processed/consumed exposure or equal computational cost; evaluate
conditions/curriculum arms by reporting all five separately together with
startup/cold-reload and transport/admin costs. Do not force artificial equality
of learner outcomes or consumed exposure across alternative arms; report
actual differences and reasons (e.g., budget exhaustion, rejected items,
different native path/HRL calls). Cumulative session/arm totals derive from
unique executed events (plus actual startup/cold reload), never simply from
requests received or retries.

## 5. Budget exhaustion vs cognitive outcome and interrupted states

Budget exhaustion is distinguishable from incorrect cognitive answer,
unsupported capability, insufficient evidence, contradictory evidence, protocol
failure and native execution failure:

- `protocol_status="resource_exhausted"`, `learner_outcome="error"`,
  `cognitive_outcome.status` `resource_exhausted`/`unknown`; never a completed
  verified/answer outcome.
- Pre-execution limit violation rejects before native execution: no new
  exposure/consumption/cognitive execution; offered items may be accounted as
  rejected with budget reason in evidence accounting; transport/admin cost
  recorded if incurred.
- Runtime exhaustion/interruption records actual partial consumption and
  exposure dispositions; state mutation/intent must be fail-closed or clearly
  marked unknown/pending explicit reconciliation; **no native transactional
  guarantee is claimed**.
- A wrong cognitive answer with no resource violation remains a cognitive
  result, not resource exhaustion; a resource-exhausted event remains resource
  exhaustion even if the partial/no answer would have been wrong; flag
  separation in synthetic cases `R09`/`R11`.

## 6. Reference validation (synthetic, non-cognitive)

`tests/resource_reference.py` validates R2R2 `R01`–`R13` covering: per-event
limit enforcement (`R01`); cumulative session accounting (`R02`); cumulative
arm accounting across prior sessions (`R03`); startup cost counted once per
actual startup (`R04`/`R04b`); cold reload cost (`R05`); idempotent retry
without duplicate educational exposure (`R06`); retry with legitimate additional
transport cost recorded (`R07`); rejected duplicate (`R08`); runtime budget
exhaustion with actual partial consumption (`R09`); unavailable resource
measurement reported `UNAVAILABLE` not zero (`R10`); separation of resource
exhaustion from cognitive correctness (`R11`); interrupted/failed execution
partial accounting (`R12`); transport/administrative cost separated from
cognitive steady-state wall seconds (`R13`). These are design reference tests
only; no native metering/adapter implementation is claimed. Local validation has
not been executed by the author; expected
`resource_accounting_reference_validation=PASS` only after owner-run validator.
