# NEXUS-166A-1

Bounded Native Cognitive Language Grounding pilot (stages 1-3 + causal
interventions) wrapping existing NEXUS-145B HRL category/hypothesis loop,
frozen 136R4 direct-frozen model/ConceptMemory, HRL contract planner/Frontier
and native VM. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints read-only.

- No new transformer/parser, no training/weight updates, no external LLM, no
  third-party dataset/GSM8K/SVAMP use.
- New authored probes (`probes166a.py`):
  - Stage 1 words -> concepts: attribute `zora` (partial -> resolved blue ->
    contradiction retraction) and item `dela` (resolved cups) learned from
    public observation worlds; query probes test retracted no-commitment and
    retained item in held-out combination.
  - Stage 2 expressions -> relations: action surfaces `vrin` (effect add) and
    `dral` (effect sub) learned from initial state + utterance -> observed
    final quantity; action surfaces/effects discovered natively; unknown
    `flarg` stays category_unknown.
  - Stage 3 sentences -> state transformations: held-out owner/item/quantity
    action+query combinations verified by native VM (add/sub final states).
- Causal lexical ablations: remove one association (`dela`, `vrin`, `dral`) in
  a journal copy; affected queries must fail/no-commit while unrelated retained
  behaviors stay correct. Cold reload child process; journal contains no answer
  keys; introspect HRL calls/planner calls/frozen config.
- Historical integrity/native access 11/11/native retention/16 checkpoint
  sidecars; honest protocol gates vs capability (`PARTIAL`); `promotion=NONE`.
  Outputs under `NEXUS-166A-1/runs`.
