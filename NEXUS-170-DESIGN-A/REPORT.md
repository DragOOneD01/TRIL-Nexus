# NEXUS-170-DESIGN-A — Native Educational Interface Mapping

**Status:** DESIGN SPECIFICATION ONLY — NOT IMPLEMENTED, NOT TRAINED, NOT
CONFORMANCE-TESTED, `promotion=NONE`. Stop point: no implementation is
authorized until joint contract review with the independent evaluator and
explicit owner approval.

## 1. Objective and authoritative inputs

Prepare the learner-side technical specification for the jointly reviewed
TRIL Educational Interface contract, using:

- `NEXUS-170-AUDIT` (Native Educational Interface Inventory, L/W/P/C/S);
- `NEXUS-170-AUDIT-R1R2` (Cognitive Educational Interface Inventory:
  observations, HRL/Frontier, hypotheses, feedback/recovery, persistence);
- complete machine-readable `INTERFACE_INVENTORY.json` files from both audits;
- frozen R169-A/B baselines and prior architecture invariants;
- TRIL Educational Interface v0.1 and independent evaluator refinements in the
  task brief.

## 2. Deliverables in this version

1. `REPORT.md` — this overview and decision record.
2. `NATIVE_OPERATION_MAPPING.md` — operation-by-operation native mapping.
3. `native_operation_mapping.json` — machine-readable mapping.
4. `schemas/request_envelope.schema.json`,
   `schemas/response_envelope.schema.json`,
   `schemas/payloads.schema.json` — proposed versioned JSON schemas
   (`tril-educational-interface/0.2-proposed`), design only.
5. `LEARNER_STATE_CONTRACT.md` — reset, baselines, isolation, conflicts,
   persistence/cold reload, state integrity.
6. `EXAMINATION_ISOLATION_CONTRACT.md` — read-only exam, outcomes, evaluator
   boundary, no gold/scoring access, HRL/evidence access preservation.
7. `OPEN_INTERFACE_QUESTIONS.md` — questions requiring joint agreement.
8. `IMPLEMENTATION_GAP_INVENTORY.md` — implementation gap inventory.
9. `EVIDENCE_BOUNDARIES.md` — five distinct educational payload tracks.

## 3. Operation classifications at a glance

| Operation | Classification | Key existing native evidence | Key gap |
|---|---|---|---|
| reset | PARTIAL | fresh constructors, journal loads | no reset callable/baseline declaration |
| teach | AVAILABLE (component) | L/W/P/C/S/Tier4 teach/acquire methods validated | no unified envelope/English curriculum |
| observe | AVAILABLE (R12 bounded) | `observe_acquire`, `discover`, verifier, HRL selection | single-frame/no raw-English front-end; R169-A limits |
| feedback | PARTIAL | conflict/retract/evidence_need; 090R1/090R4 references | no unified previous-commitment/recovery loop; conflict keeps old commitment |
| query | PARTIAL | controlled token/structure/semantic queries | raw-English UNSUPPORTED; no read-only flag/envelope |
| save | AVAILABLE | per-stage journal/save | no unified manifest/state hash/isolation |
| reload | AVAILABLE | per-stage load + cold reload children | no atomic multi-journal reload contract |
| inspect | PARTIAL | journal() introspection | no diagnostic-only inspect/hash/redaction |

Static availability is separated from experimentally validated capability; no
missing callable has been invented.

## 4. Core design decisions proposed

- **No parser:** existing validated L/W/P/C/S concept/semantic interfaces and
  R12 observation-driven discovery are reused; raw-English queries stay
  honestly `unsupported`/`abstain` unless a future approved language interface
  is built.
- **Protocol status vs cognitive outcome:** response envelope separates
  protocol execution (`completed`/`rejected_invalid_request`/`error`/
  `unsupported_operation`) from cognitive outcome (`answer`/`abstain`/
  `unsupported`/`acquired`/`consistent`/`conflict`/`retracted`/...).
- **Evidence tracks separated:** supervised form–meaning teaching, observable
  world evidence, corrective feedback, raw-English examination queries and
  legitimately available examination context are distinct payloads.
- **Tutor boundary:** tutor supplies public evidence only; it must not
  generate the learner's hypotheses, perform semantic repairs, or supply
  hidden examination representations/gold.
- **Examination isolation:** read-only queries by default; independent
  evaluator owns sealed gold/scoring; inspect diagnostic-only; no persistent
  learning during examination unless separately declared; HRL/independent
  evidence access preserved even if linguistic interpretation fails.
- **State lifecycle:** isolated learner journals; explicit baselines/hashes;
  conflict/retraction records; save/reload/cold process; existing
  contradiction-recovery limitations documented, not silently patched.
- **Experiment compatibility:** order-neutral interface supports Arm A
  cumulative L→W→P→C→S, Arm B parallel form–meaning, Arm C shuffled-order where
  prerequisites permit, no-teaching control, selected-competency ablations,
  paired seeds, matched budgets, offered vs consumed evidence accounting and
  retention/cold-reload exams.
- **Historical defect:** `NEXUS-156A/synthesis156a.py` is defective historical
  source (`SyntaxError: unmatched ')'` line 356); it is excluded from
  functional dependencies. Any future implementation needing that pattern must
  create a fresh corrected file under its own version, pass AST/selfcheck
  tests, and never edit/import the old defective source.

## 5. Authority and restrictions

- HRL/Frontier remains the cognitive backbone; no parser/semantic veto.
- Reuse existing validated competencies before new mechanisms.
- No external LLM, external agent, hidden solver or task-specific fix at
  runtime; no training/inference in this design task.
- No changes to frozen architecture/checkpoints or R169-A/B; no in-place
  edits; all existing experiments/artifacts preserved.
- No curriculum-specific implementation in this version.
- `capability_result` is not claimed as PASS/PARTIAL: this is design-only;
  schema conformance and integrated functionality are not claimed before
  implementation and execution.

## 6. Decisions requiring joint agreement

See `OPEN_INTERFACE_QUESTIONS.md`. Main jointly agreed items needed before
implementation: reset baseline semantics; exact teach/observe/feedback/query
payloads; contradiction/recovery policy; raw-English tokenization/unsupported
semantics; read-only examination enforcement and evaluator process boundary;
save/reload manifest and state-hash canonicalization; multi-learner isolation;
experiment-arm exposure accounting; and future remediation of the historical
NEXUS-156A syntax defect in a fresh versioned file.

## 7. Stop point

Design specification delivered. No implementation, training, inference or
integration is authorized until joint contract review and explicit owner
approval.
