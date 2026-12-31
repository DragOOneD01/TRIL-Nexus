# NEXUS-166A-4

ConceptMemory-native lexical internalization + read-only 164B comparison audit,
on the frozen NEXUS-136R4 `direct-frozen` Factor136/ConceptMemory model,
NEXUS-145B HRL category/hypothesis loop, NEXUS-140/144B explanation binding,
frozen HRL planner/Frontier and native VM. Root TRIL-Nexus instructions apply;
all earlier versions/runs/checkpoints are read-only; no earlier files edited.

- No new transformer/parser, no gradient training/weight updates to historical
  checkpoints, no external LLM, no third-party dataset/GSM8K/SVAMP use; owner
  runs locally. `training_updates=0`, `teacher_calls=0`; `promotion=NONE`.
- Reuses 166A-3R1 probes/journals acquisition read-only (including fixed
  4-group counterfactual world); acquires category and explanation/chain
  associations through the existing frozen loop; verifies conflicts fail
  closed.
- **Internalization**: deep-copies frozen 136R4 Factor136, extends vocabulary
  with committed surfaces (`dela`, `vrin`, `dral`, `luma`, `kora`, `bela`,
  `nira`, `sola`, `virel`, `fela`, `tavi`, `ruvo`), and copy-initializes each
  new token embedding row from its committed target surface embedding
  (canonical first target for action synonym sets). The encoder and
  ConceptMemory prototypes remain frozen; original checkpoint untouched.
- Evaluates the 38-probe suite **without lexical journal expansion or string
  substitution**; unknown non-owner surfaces fail closed. Compares against
  external-journal 166A-3R1 reference, no-internalization baseline and a
  diagnostic ConceptMemory-prototype-initialized arm (reported, not gate).
- Verifies exact embedding copy and hidden-state equivalence to the base model
  on target-substituted text; measures contextual-state alignment to
  ConceptMemory prototype IDs; measures prototype geometry/lesions; ablates
  each internalized lexicon entry (affected fail/abstain, retained pass).
- Persists a fresh internalized candidate checkpoint only under the run folder
  (`internalized-model.pt` + sidecar), cold-reloads it in a child process.
- Reads `NEXUS-164B/runs/semantic-acq-v1` summary/checkpoint read-only and
  writes a protocol/mechanism comparison (`comparison-164b.json`), explicitly
  not a direct metric comparison (real ASDiv/MAWPS extractor vs bounded
  formal-inventory internalization).
- Integrity: 16 sidecars, base checkpoint SHA, core unchanged, imported assets
  unchanged, 11/11 native access, native retention, HRL frozen/call counts,
  journal answer-key check. `capability_result=PARTIAL`; `promotion=NONE`;
  human semantic audit pending. Outputs under `NEXUS-166A-4/runs`.
