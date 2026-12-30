# NEXUS-147D

Observability + gate-validity-corrected revision of NEXUS-147B-2R1. Root
TRIL-Nexus instructions apply; all earlier versions/runs read-only.

- T1: weighted provider-reliability policy labels (rule majority comparator is
  non-exact), explicit no-internet ablation, persisted per-case
  features/labels/predictions; labels remain declared synthetic trust policy
  over live public provider packs, not external web truth.
- T2: manually authored held-out natural phrasings; zero exact train-text
  overlap (train/dev/exam color-item combos split); persisted per-case
  predictions/texts/labels/native outcomes; native `aggregate_total` extension
  and early-stop utility reused read-only from NEXUS-147B-2/R1.
- Fixed gateway reused read-only from NEXUS-147B-2R1 (allowlist HTTPS, pacing,
  retry 429/503, raw hash/provenance); live only with `--live`; snapshot replay
  separate and non-promotable.
- Pre-registration text/hash written before acquisition/training; acceptance
  gates fixed in code; all metrics recomputed from persisted cases (gate
  `observability_recomputed_from_saved_cases`).
- No external LLM; no hardcoded answer lookup; no historical modifications;
  CellBoundary credited via NEXUS-147C addendum, no code copied.
- Taxonomy fields `capability_result`, `provenance_status`, `promotion`;
  `promotion` remains `NONE`; human semantic audit pending.
- New outputs use fresh folders under `NEXUS-147D/runs`.
