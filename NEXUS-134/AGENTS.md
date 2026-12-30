# NEXUS-134

Real HRL Frontier handoff diagnostic using frozen NEXUS-132 language
checkpoints. Root TRIL-Nexus instructions apply; NEXUS-120..133R1 and all
earlier sources/checkpoints/runs remain read-only.

- Inference/evaluation only: no training, optimizer updates or language
  checkpoint modification.
- Uses the real frozen NEXUS-090R3 runtime / NEXUS-090R1 access-recovery core;
  no mocked Frontier calls.
- Runs the 11 NEXUS-090R1 permanent access regressions, existing native
  retention checks, and NEXUS-134 handoff probes.
- Frozen NEXUS-132 contract-v3 parser is advisory only. Its frame is recorded
  separately and never passed as independent evidence, never vetoes access,
  and never authorizes state.
- The narrow bridge only maps positive ownership `ask_count` with bound
  owner/item to a read-only native `current` objective; every other advisory
  frame remains unmapped. Independent authored world evidence is supplied
  separately to real native Frontier access.
- Raw utterance and provenance are preserved; independent evidence reaches
  native execution even when the language reading is empty, faulty,
  high-confidence wrong, ambiguous, out-of-contract or multi-relation.
- Successful native execution is not semantic certification; human semantic
  audit remains pending. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-134/runs`.
