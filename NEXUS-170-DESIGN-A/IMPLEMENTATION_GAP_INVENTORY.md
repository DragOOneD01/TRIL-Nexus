# NEXUS-170-DESIGN-A — Implementation Gap Inventory

**Design only; no implementation authorized. `promotion=NONE`.**
Each gap is an implementation item for a future owner-approved version, not a
claim of current functionality.

| ID | Area | Existing native evidence/interface | Gap | Required future action | Owner/evaluator agreement needed |
|---|---|---|---|---|---|
| G01 | Envelope/protocol | None as unified operation API; only component callables in audits | No request/response envelope, no schema validator, no event/run/learner envelope implementation | Implement versioned request/response handlers after joint schema approval | Yes |
| G02 | Reset | Fresh constructors exist for L/W/P/C/S/Tier4/R12; no reset callable | No reset semantics/baseline declaration/initial state hash API | Define and implement fresh/from-baseline reset with manifests | Yes |
| G03 | Teach orchestration | Exact stage teaching callables validated; no unified orchestrator | No unified teach operation or English curriculum ingestion; no exposure accounting | Implement stage-neutral teach envelope/orchestrator preserving prerequisites | Yes |
| G04 | Observe evidence | R12 `extract_delta`/generator/verifier/discover/observe_acquire + HRL selection validated | Single-frame delta roles; no multi-event/context/noisy/ambiguous observation schema; R169-A limits | Implement observation evidence schema and capability extensions only after approval; keep honest unsupported/abstain | Yes |
| G05 | Feedback/recovery | R12 conflict/retract/evidence_need; 090R1/090R4 native references | No previous-commitment link, no unified feedback loop, no contradiction-driven rollback/recovery; conflict keeps old commitment | Implement explicit feedback event + conflict/retraction/recovery policy preserving evidence/provenance; no hidden tutor repair | Yes |
| G06 | Query/raw English | Controlled L/W/P/C/S/R12 query callables validated; R169-B raw-language FAIL/unsupported | No raw-English front-end/parser; no unified answer/abstain/unsupported envelope; no read-only exam flag | Keep raw-English unsupported unless an approved language interface is built; implement structured query envelope | Yes |
| G07 | Inspect | `journal()` methods exist; no inspect API | No diagnostic-only inspect callable, no canonical state hash/redaction policy | Implement read-only inspect with declared allowed fields and hashes | Yes |
| G08 | Save/reload | per-stage journal/save/load + R12 cold child validated | No unified multi-journal manifest, canonical state hash, atomic dependency validation, cross-version compatibility matrix | Implement manifest/snapshot/reload validation under explicit version compatibility | Yes |
| G09 | Learner state isolation | Per runtime/journal/run folder isolation only; HRL checkpoints immutable | No multi-learner/session/tenant isolation, merge/export/import or per-learner evidence scope API | Design and implement isolated learner journals/evidence scopes before sharing state | Yes |
| G10 | Examination isolation | R169-A/B sealed-gold evaluation patterns; R12R1 cold child no gold | No enforced read-only exam mode, no evaluator process boundary, no inspect redaction | Implement evaluator boundary, read-only flag/hash equality enforcement, gold isolation tests | Yes |
| G11 | HRL/Frontier integration | Frozen `FrozenFrontierEngine`, `FrontierEvidenceSelector`, `LocalRelationalSelector`, R12R1 HRL selection verified | HRL not wired into a unified educational loop or 151C-style semantic certification; external Phase 7A notes BFS-equivalent reachability/slower | Reuse frozen HRL as candidate selection; measure calls/costs; do not regress or claim causal language gains | Yes |
| G12 | Reference cognitive components | 090R1 access/gates, 090R4 runtime/evidence/dialogue, 144B/145B probes, 152B justification, nexus010 memory are separate | Not wired into a single native learner feedback/recovery loop | Integrate selected components only via fresh versioned implementation; preserve HRL/evidence authority | Yes |
| G13 | Defective historical source | `NEXUS-156A/synthesis156a.py` fails AST parse: unmatched `)` line 356 | Defective old source must not be imported as functional dependency | In any future implementation needing synthesis, create a fresh corrected file in new version, add AST/selfcheck tests, never edit/import old defective file | Owner note already required |
| G14 | Experiment arms | Design requirement only; no implementation | No Arm A/B/C/no-teaching/ablation/paired-seed matched-budget experiment harness | Implement arm-neutral protocol scheduling, exposure accounting and sealed evaluation after approval | Yes |
| G15 | Schema conformance | Proposed files are JSON documents only | No conformance test against a real implementation; no implementation exists | Do not claim conformance/integration until implemented and executed; validate later | Yes |

## Historical defect remediation note

The audit finding from `NEXUS-170-AUDIT-R1R2` is preserved: the historical
`NEXUS-156A/synthesis156a.py` has a genuine syntax defect at lines 354–356.
It is not part of the current cognitive chain and is **not** used as a
functional dependency in this design. Any future implementation must fix the
pattern in a **new versioned file** (never edit old files), with AST/selfcheck
validation, and must not propagate the defective source. This design task does
not modify `NEXUS-156A`.
