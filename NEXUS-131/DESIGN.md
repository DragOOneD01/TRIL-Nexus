# NEXUS-131 design — parser vs reverse/realizer diagnostic

## Question

Where does the language semantic weakness sit: parser semantics, reverse
realizer, or composed roundtrip? These are separate components and must be
measured separately.

## Method

Frozen NEXUS-115 and NEXUS-116R1 evaluated independently on fresh in-contract
probes (seen lexicon controls, new entities/constraints, OOV predicates, unseen
inflection, contrastive pairs).

Metrics:
- parser exact under original and hybrid structural masking;
- greedy reverse surface faithfulness (`frame_mismatch <= 1` against gold);
- greedy and beam roundtrip parse exact under hybrid/original parsers;
- per-case error attribution into parser, reverse, roundtrip, or match;
- positive/negative and category breakdowns, contrastive pairs.

No loss/gradient curves as evidence; behavior/fidelity/composition only.

## Limits

- Synthetic Semantic Contract v2 domain; not general language.
- Surface fidelity uses gold-conditioned `frame_mismatch`, scoring-only.
- Roundtrip uses the same checkpoint parser; separate original/hybrid parser
  columns are reported to expose parser dependence.
- No HRL Frontier in this diagnostic; no training, promotion `NONE`.
