# NEXUS-152C

Raw-language → evidence-graph extraction pilot (learned, isolated) + 152B
semantic justification. Root TRIL-Nexus instructions apply; all earlier
versions/runs read-only.

- New isolated char-encoder/evidence-token-decoder extractor trained from
  scratch on fresh independent evidence-annotated math curriculum (train
  1400/dev 140/dev seeds new); predicts quantity roles, relation chain, goal,
  distractor role from raw question text. No hand-coded language parser, no
  benchmark-specific rules, no external LLM, no gold labels at inference.
- Fresh unobserved eval cases (64, seed 152201) disjoint from NEXUS-151
  nlsynth and NEXUS-152B eval/gap questions; evidence graphs are evaluator-
  only gold; runtime sees only raw question text.
- Integration: predicted evidence graph → NEXUS-152B J1–J8 justification;
  compares oracle evidence upper bound vs predicted evidence; contrast
  candidates structurally executable/semantically wrong; optional frozen
  NEXUS-151 slot proposal arm filtered by predicted-evidence justification.
- Exposed 50-row GSM8K diagnostic NOT used; official GSM8K test NOT accessed;
  no external LLM; no hidden solver; frozen 149FR1/150/151 checkpoints
  verified unchanged; historical core/sidecar/access/native retention gates.
- Known scope limit: raw-language extraction of missing/conflicting evidence
  (gap probes) and genuinely unseen sentence patterns not yet implemented;
  152B public gap probes remain separate; no open-domain semantic claim.
- New outputs under `NEXUS-152C/runs`; `promotion = NONE`; human semantic
  audit pending.
