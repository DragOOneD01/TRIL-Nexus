# NEXUS-166A-3

Bounded Native Cognitive Language Grounding generalization/chain/contrast
suite on the existing NEXUS-145B HRL category/hypothesis loop, frozen
NEXUS-136R4 `direct-frozen` model + `ConceptMemory`, NEXUS-140/144B
explanation binding, frozen HRL contract planner/Frontier and native VM.
Root TRIL-Nexus instructions apply; all earlier versions/runs/checkpoints are
read-only; no earlier files are edited.

- No new transformer/parser, no training/weight updates, no external LLM, no
  third-party dataset/GSM8K/SVAMP use; owner executes locally; assistant only
  prepares versioned code/docs.
- Imports 166A-1/166A-2 probe assets read-only (`NEXUS-166A-1/probes166a.py`,
  `NEXUS-166A-2/probes166a2.py`) and verifies their hashes unchanged.
- Acquisition reuses 166A-2 streams (166A-1 surfaces + `luma`) and base
  explanations (`kora=red`, `bela=cups`, `nira=gets`); adds transitive/chain
  definitions `sola->kora`, `virel->sola`, `fela->bela`, `tavi->nira`,
  `ruvo->tavi`, and conflict definitions (`kora means blue`,
  `nira means loses`, `tavi means receives`) verified fail-closed without
  overwriting the journal.
- New authored probes (`probes166a3.py`):
  - all 4 query templates (`have`, `have left`, `have initially`,
    `start with`) with acquired attribute/item surfaces and chain explanation
    surfaces;
  - temporal current-vs-initial contrasts over the same world/event, and
    action-then-initial contrasts;
  - canonical action templates via synonym-expanded `vrin`/`dral` and chain
    aliases `tavi`/`ruvo`, two/three-action sequences, multi-owner/attribute/
    item counterfactuals, conflict-retention checks;
  - fail-closed negatives: retracted `zora`, unknown `quen`/`flarg`.
- Baselines: no-journal (all positive probes must abstain/not answer) and
  prior-166A-2-journal (old-only probes pass; new chain aliases fail closed).
- Causal ablations over every acquired category/explanation association:
  affected probes must fail/abstain; unrelated retained probes must stay
  correct.
- Internal `ConceptMemory.prototypes` geometry + in-memory deep-copied
  prototype lesion probes (`act:add`, `act:sub`, `obj:cup`, `attr:red`);
  historical checkpoint untouched; lesion selectivity reported.
- Cold reload child process; journal answer-key check; 16 checkpoint sidecars;
  `core.unchanged()`; imported assets unchanged; 11/11 native access
  regressions; native retention; frozen HRL config; HRL/planner call counts
  positive.
- `capability_result=PARTIAL` (bounded formal-inventory domain), protocol gates
  separate from capability, `promotion=NONE`; human semantic audit pending.
  No direct rerun/comparison to 164B real-corpus extractor; 165A remains
  optional/unrun. New outputs under `NEXUS-166A-3/runs`.
