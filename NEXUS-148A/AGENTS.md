# NEXUS-148A

Read-only inventory and protocol input for first external evaluations (GSM8K,
ARC-AGI, LARC). Root TRIL-Nexus instructions apply; all earlier artifacts/runs
remain read-only.

- No model inference, training, network or benchmark data opened.
- Core principle: do not fine-tune TRIL to pass tests; train general
  competencies from independent curriculum and measure unmodified external
  benchmarks; publish development-stage results honestly including 0/low scores.
- Verifies 24 component interface markers, 16 NEXUS-136R4 sidecars, baseline
  reports; confirms no benchmark assets present yet.
- Records honest competency audit vs GSM8K/LARC demands (no integrated general
  word-problem or grid-DSL solver; expected zero-shot near-zero/abstention).
- Fixes planned protocol: diagnostic hash-selected subset of GSM8K train
  (default 50), official test sealed; exact numeric scoring; abstention and
  resource logging; no LLM/internet/tools at eval; independent Academy material;
  prerequisites for ARC-AGI/LARC.
- Benchmark identity note: larscore.com search points to LocalScore (local AI
  hardware speed), not a reasoning benchmark; LARC = Language-complete ARC;
  deleted-comment name unconfirmed.
- Taxonomy fields capability_result=NOT_RUN, provenance_status, promotion=NONE;
  human semantic audit pending.
- New outputs use fresh folders under `NEXUS-148A/runs`.
