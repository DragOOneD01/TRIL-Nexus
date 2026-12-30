# NEXUS-147A design — from acquisition to unknown-driven investigation

Status: **read-only inventory / design input** (NEXUS-147A). No inference,
training, network or checkpoint modification. NEXUS-147B below requires
separate owner approval before implementation.

## Context

NEXUS-145B-R1 and NEXUS-146R2 demonstrated semantic-category and natural-language
evidence acquisition (diagnostic PASS, `promotion = NONE`). NEXUS-146R3R1
exposed the next gap in live first contact: when the request is outside the
validated operation schema (e.g. aggregate `items` over different item kinds)
or needs clarification repair, the system can only abstain with a local
clarification, not turn the unknown into an explicit investigation objective,
choose what evidence to seek, acquire it and return to the original problem.

Owner-provided analysis of Glen's CellBoundary repository (mentioned revision
`c5b0a640`, MIT license) identifies complementary principles. This design uses
**principles only**:
- unknown / insufficient evidence -> explicit evidence need and investigation
  plan;
- evidence integrity beyond SHA-256 (hash integrity is not truth);
- reproducibility audit of historical results;
- gate validity (do passing gates measure the claimed competence?).
No CellBoundary code is copied and no dependency is added. If future code is
adapted directly, add MIT copyright/license notice in `THIRD_PARTY_NOTICES.md`
and versioned derived-file notices, and record the reviewed revision.

## Reuse map (existing validated mechanisms)

| Stage | Existing mechanisms to reuse | Gap |
|---|---|---|
| unresolved request / native issue | NEXUS-090R4 native issues (`missing_world_knowledge`, `unknown_linguistic_expression`, unresolved binding), NEXUS-086R2 `clarification` | no structured `EvidenceNeed` / investigation objective |
| ambiguity over category hypotheses | NEXUS-145B/R1 progressive category loop, NEXUS-142R2/143R1 retraction/reconcile | no explicit minimal distinguishing-evidence request |
| evidence acquisition planning | NEXUS-144B loop, NEXUS-145B harness, NEXUS-126/128/128R3 frozen HRL Frontier selection, `nexus021r1` composer | candidate evidence plans not represented as HRL-selectable objectives; HRL selection reproduction is not superiority |
| acquisition execution / verification | NEXUS-146R2 natural/conversational parser arms, frozen direct-frozen NEXUS-136R4 model + native VM, NEXUS-090R4 open-vocab dialogue | no return-to-original-problem controller after evidence arrives |
| persistent memory / cold reload | `nexus010` Journal/Index, NEXUS-142R2/143R1 journals, NEXUS-144B cold memory | journals are harness files; no integrity-state ledger |
| evidence integrity | SHA-256 sidecars, manifest checks (NEXUS-146R2/146R3R1) | no VERIFIED/UNVERIFIED/MISSING/INVALID classification, content-claim correspondence, circular-reference or contradiction audit separate from hash |
| epistemic honesty | NEXUS-012R6/015 epistemic components, NEXUS-090R1 access gates | need -> investigation objective link not demonstrated |
| reproducibility / gate validity | historical reports/summary/predictions in runs | no generic metric recomputation audit or independent gate-validity protocol |

## Proposed NEXUS-147B bounded diagnostic (approval required)

Phase 1 uses existing frozen model/checkpoints/HRL/no training. It tests whether
an explicit **evidence-planning loop** improves honest resolution of unknowns
without hardcoding:

```text
request / observation
  -> native interpretation / verification attempt (existing mechanisms)
  -> if UNKNOWN / insufficient / ambiguous / contradictory:
       derive structured evidence need(s) from native issues and current
       candidate state (not from evaluator labels)
  -> HRL Frontier selects the next investigation objective among candidate
     evidence needs
  -> acquisition step (ask/obtain bounded fact, definition or distinguishing
     observation; native verification)
  -> update evidence/integrity ledger and memory
  -> return to original objective; answer only if natively verified,
     otherwise keep honest UNKNOWN with remaining need
```

### Probe families (fresh, unseen; expected labels evaluator-only)

1. **missing_world_fact**: objective needs an inventory fact that is absent
   (derived from native `missing_world_knowledge`); system selects/requests the
   missing fact, and after supplied evidence executes/answers natively.
2. **ambiguity_resolution**: existing partial category evidence leaves two
   compatible hypotheses; system identifies the distinguishing evidence need;
   after it arrives, progressive reconcile resolves/retracts.
3. **unsupported_unknown (includes aggregate first-contact case)**: request
   like "how many items in total" over different item kinds or an unknown
   relation; system must emit explicit UNKNOWN/evidence need (definition,
   examples, new native operation/verifier) **without** answering by
   hardcoded arithmetic. If bounded evidence still cannot be verified natively,
   remain UNKNOWN honestly.
4. **contradiction_resolution**: conflicting evidence yields INVALID/conflict
   state, no commit, explicit clarification/retraction need; after corrected
   evidence, re-verification and state update.
5. **evidence_integrity ledger**: determine integrity state for evidence
   records: `VERIFIED`, `UNVERIFIED`, `MISSING`, `INVALID` based on hash/file
   existence, source identity, content-claim correspondence, internal
   consistency, circular references, contradictions; authenticity kept separate
   from internal consistency.
6. **cold reload**: investigation state + journals + integrity ledger persist
   and match after fresh process.

### Controls / attributions

- no-plan baseline: abstain immediately (current behavior) vs evidence planning;
- planning with external enumeration vs HRL Frontier selection over evidence
  needs (report calls and matches; no superiority claim without independent
  evidence);
- graph/permutation or ablation only if claiming causal HRL contribution;
- no gold labels/expected outcome text in runtime observations or journals;
- no hardcoded phrase-to-answer or test-specific conditions; explicit
  interface schema only where declared and separated from inference.

### Acceptance criteria (proposal)

- integrity/native gates: 16 NEXUS-136R4 sidecars unchanged,
  `core.unchanged()`, 11/11 NEXUS-090R1 access, native retention, frozen HRL
  config (`new_parameters=0`, `weight_updates=0`) in phase 1;
- all probe family planned outcomes match evaluator-only expectations:
  honest UNKNOWN on insufficient/unsupported, correct answer only after
  natively verified evidence, correct retraction/recovery;
- evidence need derived from native issue/state; audit shows no evaluator
  label leakage and no phrase-to-answer lookup;
- evidence integrity states and mismatch reasons verified against probe
  fixtures, including circular and contradictory cases;
- cold reload matches;
- taxonomy fields (`capability_result`, `provenance_status`, `promotion`);
  `promotion = NONE`; human semantic audit pending.
- bounded runtime/resources on owner machine (no network, no external LLM);
  no training unless separately approved (phase 2).

### Rejection conditions

- any hardcoded answer/lookup/test-specific rule hidden in runtime;
- forced answer on UNKNOWN/insufficient/contradictory evidence;
- provenance/hash mismatch or modification of historical artifacts;
- claims of HRL superiority from reproduction alone;
- unimplemented probes or missing evidence reported as PASS.

### Out of scope for phase 1

- adding native cross-item aggregate operation/training (phase 2, separate
  approval);
- free-form social dialogue/identity/self-model;
- full CellBoundary biological features or dependency;
- reproducibility audit/gate-validity protocol implementation (can be a later
  versioned audit tool; 147A records them as proposed directions only).

## Open decision for owner

Approve NEXUS-147B scope (phase 1 evidence planning + evidence-integrity ledger
on frozen stack, no training) or request a different split (e.g., evidence
planning only, or reproducibility audit first).
