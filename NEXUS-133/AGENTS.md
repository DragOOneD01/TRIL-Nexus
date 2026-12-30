# NEXUS-133

Transfer diagnostic for frozen NEXUS-132 Semantic Contract v3 checkpoints.
Root TRIL-Nexus instructions apply; NEXUS-120..132 and all earlier artifacts
remain read-only.

- Inference-only: no training, optimizer updates, weight changes or
  checkpoint modifications.
- Reuses frozen NEXUS-132 `parse-step-0512.pt` (anchor) and
  `reverse-step-0512.pt` (active) read-only with sidecar integrity checks.
- Tests fresh in-domain controls, held-out combination retention, unseen
  predicate lexemes, unseen-lexeme contrast pairs, surface paraphrases,
  ambiguity/out-of-contract probes and multi-relation unsupported probes.
- Separates parser variants: structural grammar mask (primary), study-entity
  mask and raw-no-mask diagnostic.
- Gold frames are scoring-only; the unseen-verb mapping is an evaluation-only
  human-audit rubric, never an inference synonym dictionary.
- HRL Frontier is not invoked in NEXUS-133; Frontier integration is deferred
  to NEXUS-134 to avoid confounding the language-transfer variable. See
  `HRL_NEXT.md`.
- Human semantic labels remain pending; `promotion` remains `NONE`.
- New outputs use fresh folders under `NEXUS-133/runs`.
