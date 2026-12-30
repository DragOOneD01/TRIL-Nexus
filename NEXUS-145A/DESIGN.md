# NEXUS-145A design — autonomous semantic-category discovery inventory

Version line NEXUS-144+ belongs to the natural-language problem. 145A is
read-only inventory/design only; no classifier, no new mechanism, no
inference/training/network.

## Clarification of NEXUS-144B

NEXUS-144B used harness-supplied semantic roles:
- `vora` was provided as `role='attribute'`;
- `shen` was provided as `role='item'`;
- retrieval then collected candidate values only inside that supplied role.

Therefore 144B demonstrated retrieval-driven candidates **within a given
category**, not autonomous discovery of the semantic category. This limitation
is now recorded in the historical archive.

## Proposed NEXUS-145 flow to investigate

```text
unknown word
  -> candidate semantic categories {object/item, attribute, action, relation, unknown concept}
  -> retrieve category-relevant knowledge (binding/memory/cartography/model heads)
  -> formulate bounded hypotheses per category
  -> plan verification (HRL contract planner)
  -> native execution (frozen direct-frozen model + native VM)
  -> HRL Frontier selection / reconciliation
  -> acquire / revise / abstain
  -> persistent memory / cold reload
```

No specialized neural category classifier is proposed. Category hypotheses
must be generated and checked by reusing existing mechanisms:
- NEXUS-136R4 model role heads / lexical association / copy pointers;
- NEXUS-139/140 binding and alias journals;
- NEXUS-118R1 dynamic entity binding / OOV predicate structural mask;
- NEXUS-079/010 associative memory and cue addressing;
- NEXUS-083R2-B/019r1 Neural Cartography geometry diagnostics;
- NEXUS-078/090R1/R3/VM native execution and epistemic/recovery;
- NEXUS-125-128 HRL Frontier candidate-local relational selection;
- NEXUS-132 separate fine-relation contract model (only if a future bridge is
  justified; not integrated with direct-frozen);
- NEXUS-141-144B progressive evidence and memory loop assets.

## Inventory contents (`inventory145a.py`)

- component scan with hashes/interface markers (all relevant mechanisms);
- category audit for attribute, item/object, action, relation, unknown concept:
  - direct-frozen representation yes/no;
  - current proposer/verifier;
  - gap;
- flow map with current capability and gaps across category hypotheses,
  retrieval, formulation/verification, HRL selection/reconcile and memory;
- all 16 NEXUS-136R4 checkpoint sidecars verified.

## Key findings expected from inventory (static design audit)

- Attribute/item/action categories are represented in direct-frozen, but the
  roles were supplied by the harness in 144B; model role heads and context can
  propose role candidates but OOV semantic-category robustness is not yet
  demonstrated.
- Relation category is not represented in the direct-frozen path; NEXUS-132
  contract v3 is a separate lineage/model. A relation hypothesis cannot be
  natively verified by the current path and must remain UNKNOWN/abstain unless
  a future bridge is built.
- Unknown-concept category has no verifier and must yield abstention.
- Neural Cartography is a diagnostic geometry mechanism, not a category
  generator; associative memory/address/binding retrieve cues/records but do
  not classify semantic category by themselves.
- HRL Frontier/contract planner can schedule/select over supplied candidate
  graphs; graph construction and capability code remain harness/external in
  current line (causal audit still deferred).

## Proposed NEXUS-145B design (not implemented, needs approval)

1. Fresh structured probes for attribute, item, action categories **without a
   role field in the probe interface** (only surface + utterance/query +
   world/observed answer/final).
2. Category hypothesis generator tries available categories using existing
   evidence/retrieval/model-head/binding/memory mechanisms; records
   provenance for every candidate category/surface.
3. Native verification per category using frozen model/VM; HRL planner
   schedules; HRL Frontier candidate-local selection/reconcile.
4. Controls: relation-category probe and unknown/insufficient probe must yield
   UNKNOWN/abstain, not forced category; contradictory evidence retracts;
   ambiguous category ties do not force.
5. Gate criteria:
   - no role field provided to runtime; category discovered from evidence;
   - category/answer exact on fresh unseen probes; relation/unknown abstention;
   - no hardcoded category switchboard/answer lookup; no specialized neural
     classifier; no LLM/internet/training;
   - all integrity/native gates; journals no answer keys; cold reload;
   - capability_result/provenance_status/promotion taxonomy fields included.
6. After 145B, return to main natural-language goal: evidence extraction from
   real conversations (not just structured worlds).

## 145A scope

Read-only inventory/design only; `capability_result=INVENTORY_ONLY`,
`provenance_status=VERIFIED` when all checks pass, `promotion=NONE`.
