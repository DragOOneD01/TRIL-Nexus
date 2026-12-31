# NEXUS-166A-2

Bounded Native Cognitive Language Grounding stages 4-6 on the existing
NEXUS-145B HRL category/hypothesis loop, frozen NEXUS-136R4 `direct-frozen`
model + `ConceptMemory`, HRL contract planner/Frontier, native VM and lexical
memory. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints are read-only; no earlier files are edited.

- No new transformer/parser, no training/weight updates, no external LLM, no
  third-party dataset/GSM8K/SVAMP use; owner executes locally; assistant only
  prepares versioned code/docs.
- Extends NEXUS-166A-1 acquisition streams by importing its authored probes
  read-only (`NEXUS-166A-1/probes166a.py`) and adding `luma` (attribute blue)
  for composition probes.
- Stage 4 composition: acquired attribute+item query; acquired action +
  attribute+item state transform; two acquired actions sequentially.
- Stage 5 unseen combinations: new owner `nora`/quantities/structures via
  copy pointer; unknown surface `flarg` in composition fails closed to
  `no_commitment`.
- Stage 6 verbal explanation acquisition: explicit `<surface> means <target>`
  definitions through existing NEXUS-140 binding (`kora=red`, `bela=cups`,
  `nira=gets`) + held-out/composed explanation probes.
- Causal lexical ablations: remove category entries (`dela`, `vrin`, `dral`)
  and explanation entries (`kora`, `bela`, `nira`) from in-memory journal
  copies; affected behaviors must fail/no-commit and unrelated retained
  behaviors stay correct. Explanation evaluation fails closed when a required
  alias is absent (does not let the parser ignore an ungrounded surface).
- Internal prototype geometry measured from `ConceptMemory.prototypes`
  (correct singular `obj:*` concept IDs; pairwise cosine, within-category
  means, effective rank) and in-memory deep-copied prototype lesion probes
  (`act:add`, `act:sub`, `obj:cup`); historical checkpoint untouched.
- Cold reload child process; journal answer-key check; 16 checkpoint sidecars;
  `core.unchanged()`; 11/11 native access regressions; native retention;
  frozen HRL config; HRL/planner call counts positive.
- `capability_result=PARTIAL` (bounded formal-inventory domain), protocol gates
  separate from capability, `promotion=NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-166A-2/runs`.
