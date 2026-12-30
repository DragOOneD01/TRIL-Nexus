# NEXUS-129

Fresh in-contract language generalization and causal mask audit.
Root TRIL-Nexus instructions apply; NEXUS-120..128 and all earlier language
versions remain read-only.

- Evaluates frozen NEXUS-115 parse and NEXUS-116R1 composed checkpoints
  independently; no training, optimizer updates, weight changes, checkpoint
  modifications or external LLM.
- Uses fresh Semantic Contract v2 probes with new lexical forms plus
  in-contract contrastive pairs; gold is scoring-only and never enters mask
  proposal or prediction.
- Compares original, closed-class known verbs, hybrid structural, causal
  ablation `hybrid_mask_predicate_too`, and `raw_no_mask`.
- Does not repair the historical NEXUS-116R1 pair_invariance bug; that remains
  a separate experiment.
- No out-of-contract semantic phenomena (category membership, tense,
  multi-relation, ambiguity) in this version.
- New outputs use fresh `NEXUS-129/runs` folders. Promotion remains `NONE`.
