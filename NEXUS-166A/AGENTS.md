# NEXUS-166A

Phase-0 read-only audit + experiment design for Native Cognitive Language
Grounding: language as reusable revisable associations inside TRIL's cognitive
space (ConceptMemory/typed relations/state transformations/HRL/VM/memory),
not an external transformer/parser translator. Root TRIL-Nexus instructions
apply; all earlier versions/runs/checkpoints read-only.

- Does NOT train, infer, evaluate benchmark data, modify weights/thresholds/
  core, or access GSM8K; no external LLM/internet.
- Audits existing interfaces/representations: 136R3/136R4 `Factor136`/
  `ConceptMemory`/`HRLAdapter`; 136 concept/trainer/corpus; 144B/145B/146
  lexical/binding/category/memory/cold-reload loop; `nexus021r1` 8-contract HRL
  catalog/composer/graph; Frontier/relational selectors; quant086; 151
  quantities/slot runtime; 157A evidence/synthesis; 162A baseline.
- Verifies anchor checkpoints (136R4 direct-frozen 100% cold exam, 162A, 164B)
  and prior reports (163AR1 structured vs raw, 164A HRL arms identical, 164B
  silver evidence baseline).
- `DESIGN_166A.md`: staged experiment 1-6 (words->concept, expressions->
  relations, sentences->state transformations, composition, unseen combinations,
  verbal explanation acquisition), causal lesion/retract interventions,
  contrast/unknown/evidence_need probes, native verification/abstention,
  retention/integrity gates, acceptance/rejection; next 166A-1 requires
  separate owner approval.
- Writes fresh `summary.json`, `interface-inventory.json`, `REPORT.md`,
  `results.zip` under `NEXUS-166A/runs`; `promotion = NONE`.
