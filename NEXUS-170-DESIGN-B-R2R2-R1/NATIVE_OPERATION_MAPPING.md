# NEXUS-170-DESIGN-B-R2R2-R1 — Native Operation Mapping (Summary; baseline unchanged from R2R1)

**DESIGN ONLY.** Machine-readable exact mapping:
`NATIVE_OPERATION_MAPPING.json` (8 operations, source paths/line references,
callables/signatures, dependencies, supported inputs, native output, existing
evidence, adapter responsibility, missing lifecycle infrastructure, unsupported
behavior, proposed acceptance criteria, classification). Native source baseline
`5334647cba1ce42146328754347ecf628b49901b`; R2R2-R1 base local HEAD
`30bd65984748d0dbd0ba7994a14a82b016361689` (R2R1 publication; design/audit
additions only; no native source change); informational references `NEXUS-171-AUDIT-R1`,
`NEXUS-170-AUDIT-R1R2`, `NEXUS-168-AUDIT`, `NEXUS-169-AUDIT`.

**Verified baseline conclusion:** no single existing native learner entry point
exposes all eight operations. The component callables below are reused;
future adapter work is integration/routing/lifecycle/accounting only. Exact
baseline: `CURRENT_LEARNER_BASELINE.json` / `CURRENT_LEARNER_BASELINE.md`.

| Operation | R1R1 native | M1 declaration | Native callables (summary) | Adapter vs cognitive boundary | Unsupported / gap |
|---|---|---|---|---|---|
| reset | PARTIAL | supported | fresh constructors L/W/P/C/S/Tier4/R12 (`__init__`) | adapter validates baseline/core/identity and creates isolated runtime; no new cognition | no unified reset/baseline manifest, durable ledger |
| teach | AVAILABLE | supported | L `acquire`/`teach`; W `learn`; P `learn_phrase`; C `learn_structure`; S/Tier4 `acquire` | adapter routes declared stage items and accounting; supplied annotation never grounded | no unified orchestrator; raw-English mapping/COGS→native missing |
| observe | AVAILABLE | supported | R12 `extract_delta`/`discover`/`observe_acquire`/`predict_sentence`/`equivalent` | adapter routes public before/after/tokens; no hidden text→state conversion | surface_text unsupported natively; conflicts do not autonomously revise |
| feedback | PARTIAL | partial | R12 `observe_acquire` conflict, `retract`; Semantic/Tier4 `retract`; 090R4 `adjudicate_r4` | adapter carries evidence/challenge only; never prescribes retraction/recovery | no commitment registry/autonomous reconsideration; manual retract not autonomous |
| query | PARTIAL | partial | W `predict`; P/C `compose`; S `verify_claim`/`compose_semantic`; R12 `predict_sentence`/`equivalent` | adapter enforces read-only/state hashes, routes structured probes; no parsing/answering | raw-English front-end unsupported; structured success not raw comprehension |
| inspect | PARTIAL | supported | per-component `journal()` methods | adapter allow-list/redaction, non-mutating outside learner decisions | no unified diagnostic-only inspect callable/redaction implementation |
| save | AVAILABLE | supported | per-component `save(path)`; R12 `save` | adapter isolated writes, manifest/byte hashes/identity/event ledger | no atomic multi-journal save; canonical state implementation missing |
| reload | AVAILABLE | supported | per-component `load(path)`; R12 `load`/cold-child precedent | adapter independent manifest/byte verification, fail-closed cold restore | no unified atomic reload/identity verifier/production cold harness |

**Adapter work is separate from cognitive development.** An adapter may route
operations, enforce identity/integrity/lifecycle and expose native results; it
must not generate hypotheses, repair representations, parse raw English or
choose cognitive answers on TRIL's behalf. All existing native mechanisms and
checkpoints remain unmodified; no new cognitive module/parser/transformer is
introduced. Tier 4 native integration and Tier 5 cognitive evaluation are
`NOT_RUN`; capability promotion `NONE`.
