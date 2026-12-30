# NEXUS-140

Harder Steps A/B/C diagnostics on direct-frozen NEXUS-136R4 (read-only).
Root TRIL-Nexus instructions apply; NEXUS-120..139R1 and all earlier
artifacts/runs remain read-only.

- **Step A**: read-only inventory via NEXUS-139 wrapper; all 16 NEXUS-136R4
  checkpoint sidecars checked; no inference/training/network.
- **Step B**: context-anchored lexical binding (`<surface> means <target>`):
  - 8 noisy definitions with distractor words;
  - 4 multi-definition contexts (8 acquisitions);
  - 7 fail-closed negatives: `or`/`and` alternatives, unknown target,
    self-reference, missing surface, conflict with existing binding;
  - held-out reuse across all 16 base surfaces before/after cold reload.
- **Step C**: 16 chain definitions extending the library (depth up to 3) and
  12 held-out compositional queries; baseline no-library/no-bindings vs
  library before/after cold reload.
- No training, no checkpoint modification, no external LLM, no internet.
- Correct expected objectives/answers/worlds are evaluator-only and never
  stored in lexical journals.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention are checked read-only.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-140/runs`.
