# NEXUS-170-DESIGN-B-R1 — Joint Review Questions

**Design only.** `execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`training_calls: 0` · `inference_calls: 0` · `promotion: NONE`.

Questions distinguish agreed invariants, proposed resolutions (requiring joint
approval), unresolved disagreements carried from DESIGN-B, missing native
capabilities and approval decisions. No unresolved question is silently closed.

## A. Agreed invariants (not open for silent change)

1. HRL/Frontier is the cognitive backbone; every linguistic interpretation is
   a revisable hypothesis; no parser, semantic encoder, lexical matcher,
   confidence threshold or recovery adapter may veto access to independent
   legitimate evidence.
2. Learner epistemic autonomy: educator supplies information, instruction,
   observations, demonstrations and feedback; learner remains responsible for
   forming, evaluating, revising and justifying its own conclusions. Tutor
   assertions never automatically become verified knowledge.
3. No external LLM/parser-as-oracle/agent/hidden solver/evaluator cognition at
   runtime; supplied semantic annotations are supervision only, never grounded
   or independently acquired knowledge.
4. Independent evaluator owns examination construction, held-out items, gold
   keys, scoring/correctness and result interpretation; learner never sees
   gold/scoring and never scores its own exam.
5. Frozen artifacts/checkpoints/R169-A/B/audits/NEXUS-156A remain untouched;
   unsupported capabilities stay honestly unsupported; no conformance or
   cognitive success claim without executed evidence.
6. `DESIGN_ONLY`; no adapter, training, inference, examination execution,
   promotion or automatic commit/push in this task.

## B. Proposed resolutions (for joint approval)

1. Protocol/version/schema identity
   `0.3-proposed-joint-r1` / `tril-educational-interface/0.3-proposed-joint-r1`.
2. Executable entry points split into shared defs, request, response and eight
   operation payload schemas; Draft 2020-12 + standard Python `jsonschema`.
3. `request_id` (UUID transport) and `event_id` (`evt-*` educational event) are
   distinct required identities; `learner_response_id`/`commitment_id` are
   learner-owned; no `operation` alias.
4. Remove all tutor-directed policy fields (`requested_policy`, directive
   `feedback_kind: retraction`, `revision.policy_outcome`); feedback carries
   reported information and evidence only.
5. Raw-language examination and structured native probe are mutually exclusive
   `oneOf` contracts; structured probe labelled diagnostic; separate metrics;
   raw-language current limitation not permanent architecture ban; no mandatory
   parser dependency.
6. Teach paired-annotation exact requirement; observe observation_type
   conditionals; no annotations in observations.
7. Reload manifest required; `verify_hashes` field removed (always verify);
   identity mismatch fails closed.
8. Four status dimensions with learner_outcome as derived compatibility
   projection; allowed/prohibited matrix; answer provenance/response_text and
   evidence_need conditionals.
9. Evidence accounting item-level with rejected reason/consumed used flag;
   arithmetic/referential integrity lifecycle.
10. Three-way state distinction with transient cognition allowed during
    read-only examination; persistent mutation prohibited and checked by
    lifecycle state-hash equality.
11. Arm D = no additional educational exposure; baseline answers permitted;
    no mandatory abstention; Arms A/B/C/D kept with separate order, supervision
    type, exposure, prerequisites and resource axes.
12. Validation suite reports expected vs actual outcomes, no hardcoded success;
    Tier 4 NOT_RUN (requires adapter), Tier 5 NOT_RUN (requires approved
    experiment); parent reproduction recorded separately.

## C. Unresolved questions retained from DESIGN-B (unless explicitly noted)

1. Exact canonical state-hash serialization/fields and whether per-component
   journal hashes + manifest define global state hash; evaluator mock core hash
   is test-only, not joint baseline formula. **Still open.**
2. Final joint version identifier and migration rules for old 0.1/0.2 fixtures.
   **Proposed 0.3-proposed-joint-r1; migration not defined.**
3. Whether to retain evaluator compatibility projections long-term
   (`learner_outcome` derived) or eventually keep only transport/protocol/
   cognitive dimensions. **Proposal retains four dimensions with strict
   derivation pending joint decision.**
4. Contradiction/reconsideration policy: record conflict and preserve old
   commitment vs retract/abstain/retract-then-reobserve; automatic vs
   learner-decided. **R1 removes tutor policy; learner owns decision; exact
   native recovery policy still open (R12 currently preserves old commitment).**
5. Exact `feedback_type` ↔ `feedback_kind` legal combinations and reporting
   semantics. **Still open; R1 lists safe kinds only.**
6. How raw-language tokens/LF annotations map to native L/W/P/C/S lessons
   without a parser; who supplies tokenization/structure representation; whether
   COGS pilot can be used at all without approved front-end. **Still open.**
7. Inspect field allow-list union/redaction semantics and whether `scope`
   duplicates/aliases `include`. **Still open; R1 keeps both typed.**
8. Whether core hash includes frozen mechanism hashes vs only mutable journals/
   baseline refs; explicit state vs mechanism distinction. **Still open; R1
   separates architecture_baseline/core_hash from state_hashes.**
9. Exact state isolation contract beyond separate runtime/journal/folder
   (namespace, merge/export/import, evidence scope). **Still open.**
10. Whether `practice` query mode appears in joint schema or is excluded from
    sealed exam/evaluation mode; how read-only enforced. **R1 schema only
    `evaluation` mode for probes; practice not in exam contract.**
11. Error/failure semantics and resource-exhaustion attribution across
    transport/protocol/cognitive layers. **Status matrix proposed; lifecycle
    attribution still open.**
12. How evaluator free-text leakage tripwires/content review are performed and
    logged; schema cannot prove semantic isolation. **Still open procedural.**
13. Relationship between `event_id` replay/idempotency ledger and transport
    `request_id` retries; exact deduplication semantics. **New from R1 identity
    separation; still open lifecycle design.**
14. Exact canonical feedback/evidence accounting arithmetic checks and
    duplicate/repeat reason vocabulary. **Still open.**
15. Which experiment policy configurations (if any) may be declared immutable
    and jointly approved; they must never become per-event control. **Still open.**

## D. Missing native capabilities (honest, not schema-solvable)

Unified reset/baseline manifest/canonical state hash; unified adapter/envelopes/
teach/observe/feedback/query/inspect; item-level evidence ledger; raw-English
front-end; text-only observation interpretation; commitment registry and
unified reconsideration/recovery (R12 conflict retains old commitment; R169-A
false accepts; 090R1/090R4 references not wired); multi-learner/session/arm
isolation manager; atomic multi-journal save/reload and snapshot identity
enforcement; enforced read-only examination process; inspect allow-list
serializer; arm scheduler/prerequisite-legal shuffle/exposure/resource/retention
harness; HRL/Frontier integration and call accounting in educational loop.
No new cognitive mechanisms were added in this task.

## E. Approval decisions required

1. Approve/reject R1 contract version, schema entry points and alias removal.
2. Approve identity separation and learner-generated commitment provenance.
3. Approve removal of tutor cognitive-policy fields and the autonomy invariant
   as contractual requirements.
4. Approve mutually exclusive raw-language/structured-probe contract and
   current raw-language limitation wording (any future front-end separately).
5. Approve status compatibility matrix, evidence accounting and lifecycle/
   evaluator responsibility split.
6. Approve Arm D correction and fairness axes plan.
7. Decide whether/how to implement missing native integration capabilities in a
   future separately versioned task; no implementation is authorized now.
8. Confirm `promotion: NONE`, native conformance `NOT_RUN`, cognitive evaluation
   `NOT_RUN` until approved adapter/experiment is executed and reviewed.
