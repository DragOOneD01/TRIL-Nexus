# NEXUS-166A design — Native Cognitive Language Grounding (Phase-0 audit)

## Hypothesis

Language need not be an external translator feeding TRIL. Linguistic forms can be
learned as revisable associations/anchors inside TRIL's own cognitive space:
word/expression/sentence hypotheses tied to existing representations (concept
prototypes, typed roles, state transformations, HRL contracts, native VM
states) and verified/retracted by HRL + VM + episodic/lexical memory.

No new transformer, no semantic parser, no external LLM. Historical modules and
checkpoints stay read-only; the experiment will use a versioned copy/wrapper.

## What must be audited before changing HRL (166A-0)

- Existing concept/representation anchors:
  - `NEXUS-136R3/model136.py`: `ConceptMemory` prototypes, `HRLAdapter`,
    `Factor136` encoder/pointer queries; `NEXUS-136R4` frozen direct-frozen
    checkpoint (100% cold exam on formal inventory);
  - lexical/binding/memory loop: `NEXUS-139/binding139.py` alias expansion,
    `NEXUS-140/binding140.py` acquisition, `NEXUS-144B/harness144b.py` memory
    journal/cold reload, `NEXUS-143/induce143.py` progressive category/evidence
    probes, `NEXUS-145B-R1`/`NEXUS-146R2` natural-surface/phrasing loops;
  - HRL/native core: `nexus021r1.py` 8-contract `CATALOG` + `Composer`/
    `graph`, `nexus039_frontier_core.py` `FrozenFrontierEngine`,
    `NEXUS-126/frontier126.py`/`NEXUS-128/relational128.py` selectors;
  - math/native verification: `NEXUS-151` quantity/slot runtime, `NEXUS-157A`
    native evidence synthesis (`synthesize_native`), native arithmetic VM;
  - prior baselines: 163AR1 structured-spec 100% vs raw 162A; 164A HRL arms
    A-D identical (no semantic recovery without role evidence); 164B silver
    evidence extractor (schema ~90%, exact ~60-66%, end-to-end ~51-61%).
- What is genuinely a shared cognitive representation vs a separate neural
  space must be measured, not assumed.

## Staged experiment (166A-1, separate owner approval after audit)

| Stage | Competency | Grounding/verification |
|---:|---|---|
| 1 | Words -> existing concepts | lexical association memory; concept prototypes/IDs; contrast probes |
| 2 | Expressions -> cognitive relations | event/relation direction + arguments; HRL typed binding + native check |
| 3 | Sentences -> state transformations | `S_final = S_initial + q` etc.; native VM execution confirms/contradicts |
| 4 | Compositional semantics | multiple events/propositions -> compound transformation/objective |
| 5 | Unseen linguistic combinations | held-out words/phrases/compositions; no surface-only memorization |
| 6 | Acquire new meanings from verbal explanations | explicit definition/teaching -> memory journal -> cold reload |

Every stage must include:
- **positive probes** (known/seen forms/combinations);
- **held-out recombination probes** (known elements in unseen combinations);
- **contrast/negative probes** (same words with incompatible relation/state,
  swapped roles/arguments, unknown surface, insufficient evidence);
- **causal interventions**: retract/mask/lesion one lexical association or
  concept representation and measure the specific behavioral drop (vs
  unrelated competencies); retract wrong hypothesis and observe rollback;
- **native verification/abstention**: accept only if HRL/native execution
  agrees; otherwise active `evidence_need`/abstain;
- **retention gates**: historical core/checkpoint integrity, native access
  11/11, native retention, prior competencies unchanged;
- **separate reporting**: association recall/precision, relation/state
  transformation exactness, compositional generalization, cold-reload,
  recovery/regression, causal ablation effect.

## Acceptance / rejection (for future 166A-1)

- Reject if gains come from surface lookup/answer keys, if contrast probes
  false-accept, if retained competencies regress, or if causal lesioning does
  not selectively affect the corresponding language-grounded behavior.
- No training on SVAMP/GSM8K; official GSM8K test remains sealed; SVAMP only
  observed regression/diagnostic after freeze; no external LLM; promotion NONE
  pending human semantic audit.
