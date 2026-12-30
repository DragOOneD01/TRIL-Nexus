# NEXUS-118

Inference-time dynamic entity binding with OOV predicate preservation. Root
TRIL-Nexus instructions apply; all earlier versions and artifacts remain
read-only.

- Reuses the frozen NEXUS-115 parse checkpoint and NEXUS-116R1 composed
  checkpoint; no training, optimizer updates, weight changes, new parameters or
  checkpoint modifications.
- Processes the frozen NEXUS-118 probe suite without feeding gold frames into
  mask proposal or prediction; gold is scoring-only.
- Keeps HRL/Frontier authority untouched. The parser/mask mechanism is an
  advisory language-interface experiment, not a semantic solver or runtime
  lookup.
- No external LLM, no pretrained model loading, no lexical equivalence table.
- New outputs go under fresh `NEXUS-118/runs` folders. Promotion remains `NONE`.
