# René Joint Review Brief — NEXUS-170-DESIGN-B-R2 M1 Joint Contract Finalization Candidate

**Status:** DESIGN ONLY; `joint_approval=PENDING`; `native_adapter_implementation=NOT_STARTED`; `native_inference=NOT_RUN`; `training=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`; `capability_promotion=NONE`. Trilateral baseline `5334647cba1ce42146328754347ecf628b49901b`; evaluator Phase15/16 pinned `61600d13970f1a258b73cf48118cec0fc0baf053`.

This candidate reconciles R1R1, your Phase15/16 review bundle and proposed M1 defaults into one proposed wire profile: **`0.4-proposed-joint-m1` / `tril-educational-interface/0.4-proposed-joint-m1` / `m1_profile="m1-candidate-r2"`**. It is not jointly approved and does not implement the adapter. Phase17 findings are treated as externally reported; only public Phase15/16 materials were inspected read-only and no sealed exams were accessed/generated.

## What is proposed

- **One envelope/profile:** required `m1_profile`, `request_id` (transport) and `event_id` (educational event) remain distinct; optional `retry_of_request_id`, response `replayed`/`request_content_sha256`; `profile_not_supported` is a distinct protocol error.
- **M1 capability declaration** required on reset response: eight operation statuses plus `raw_language_exam` and `autonomous_reconsideration` (both declared unsupported for current native chain/M1). Declared capability is not proof; unsupported behavior is exposed, not simulated.
- **TRIL-CJ-1 canonicalization:** restricted RFC 8785 JCS profile with explicit key ordering, UTF-8, duplicate-key/non-finite/unsafe-integer/lone-surrogate rejection, domain-separated SHA-256 (`tril-cj1-sha256-v1`), raw artifact byte hashes separate from canonical manifest hashing; 12 public synthetic vectors V01–V12.
- **Lifecycle integrity:** frozen components vs mutable learner state vs transient cognition separated; manifest/byte/state/identity checks; cold reload fail closed; durable event ledger/idempotency; schema-valid wrong state hash and other-learner identity explicitly rejected by lifecycle (synthetic reference cases L01–L11; test-only, not native adapter). No exactly-once claim without durable transaction guarantees.
- **Evidence accounting/resource units:** offered/processed/consumed/rejected item-level reconciliation, retry/cold-reload no double count, provenance categories, startup vs steady-state separation.
- **Feedback/autonomy:** R1R1 autonomy preserved unchanged; no tutor-directed retract/replace/accept-correction/recovery-policy/forced-abstention fields; autonomous reconsideration not demonstrated and stays unsupported; manual retraction not autonomous revision.
- **Examination isolation:** education vs raw-language exam vs structured diagnostic kept separate; persistent state immutable during examination while transient cognition allowed; no sealed items/keys created/accessed.
- **Minimal M1 adapter scope:** isolated reset, bounded teach, bounded observe, structured diagnostics/queries, inspect, save, cold reload from existing native callables; feedback partial/evidence-only; raw-English query unsupported. Adapter routes/enforces identity/integrity/exposes native results only; no new cognition. Tier 4/5 `NOT_RUN`.

## Compatibility

R1R1 originals (26 positive + 37 negative) are preserved immutable and validated against frozen R1R1 schemas; explicit mechanical migrated counterparts are produced by a test-only helper and validated against R2 schemas (no runtime legacy projection). R2 own fixtures cover new profile/retry/capability/hash-algorithm/feedback/raw-query cases. New R2 version rejects older wire versions rather than silently selecting one side.

## Decisions requiring your joint approval (see `JOINT_DECISION_REGISTER.md`)

1. Accept R2 version/profile naming and supersession of Phase15 `0.3-joint-proposed`.
2. Confirm separate transport `request_id` / educational `event_id`, retry/correlation and durable idempotency semantics (Phase15 D3 rename not adopted).
3. Approve TRIL-CJ-1 canonical profile/domain separation/vector digests and state/manifest field sets.
4. Confirm lifecycle acceptance of schema-valid wrong state hash and other-learner identity cases; approve reset/save/cold-reload atomicity and replay-ledger expectations.
5. Confirm deferred-evidence policy, resource units and startup vs steady-state cost reporting.
6. Confirm M1 feedback partial/evidence-only/unsupported autonomous revision and raw-language exam unsupported boundaries.
7. Approve the minimal M1 native adapter scope before any adapter implementation.
8. Any legacy compatibility projection or raw-language front-end requires separate explicit design/approval.

No adapter implementation, native inference, training, sealed examination access, historical modification or capability promotion is authorized by this brief. Suggested next step: joint response on the decisions above; only after explicit approval, implement a bounded M1 adapter in a new versioned task. Run design validation locally with the README command; it checks package/schema/synthetic lifecycle consistency, **not** cognitive validation.
