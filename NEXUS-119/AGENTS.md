# NEXUS-119

Continual language acquisition experiment: new lesson with/without REPLAY,
using the hybrid structural mask from NEXUS-118 and frozen NEXUS-115 baseline.
Root TRIL-Nexus instructions apply; all earlier artifacts remain read-only.

- Frozen baseline checkpoint: NEXUS-115 `runs/predicate-v1/parse-step-0512.pt`,
  loaded into `Factor119` (Factor115 + hybrid structural parse masking); no
  historical weights are overwritten.
- New synthetic lesson (`corpus119.py`) uses new entity/item/type/color/quantity
  pools disjoint from the frozen NEXUS-118 probes and from old NEXUS-115 study
  replay data. No sealed exam or external LLM is used.
- Matched arms: `new_only` (new lesson only) versus `replay` (new lesson plus
  old NEXUS-115 study replay, weight 0.5), same updates/seed/batch/masking.
- Selection uses old-dev retention (at most 1% previously correct lost) and
  new-dev exact accuracy; frozen probes are held out from selection.
- New weights/checkpoints/runs go under fresh `NEXUS-119/runs` folders.
  Promotion remains `NONE`.
