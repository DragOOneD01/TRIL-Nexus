# NEXUS-153A — Real-language evaluation protocol

Status: design/protocol; no benchmark data downloaded or opened by 153A; no
training; official GSM8K test remains sealed.

## Why

152C reached 100% on fresh-seed instances of its own 8 synthetic templates;
that measures template/schema consistency, not real natural-language math
competence. The "cake" requires evaluation on real human-written problems from
a distribution not used for development/selection.

## Independent real evaluation set requirements

1. **Source independence and license**
   - independent of GSM8K (no GSM8K train/test/diagnostic/derived rows);
   - license verified from repository/LICENSE/README; owner approves terms
     (noncommercial/share-alike/attribution obligations respected);
   - no redistribution in our repo; store under gitignored
     `external/real-datasets/<name>/` and record hashes.
2. **Seal before evaluation**
   - freeze dataset files/row IDs/hashes before running any model;
   - no tuning/selection on the evaluation rows; no training on them;
   - if a dataset has no official split, define a sealed evaluation split
     (e.g., deterministic hash split) and keep training/dev only from a
     separate source or disjoint split with overlap analysis.
3. **Contamination and provenance**
   - check against local prior synthetic/public questions (151 nlsynth,
     152B/152C eval/gap) and exposed 50 GSM8K diagnostic; report overlaps;
   - official GSM8K test is sealed and must NOT be opened for overlap checking
     before freeze; source independence is required instead;
   - for training corpora: exclude any overlap with sealed eval and GSM8K;
     document source/version/commit/license/hash.
4. **Formats/schema**
   - public question text + evaluator-private numeric answer (and optional
     equation/rationale only evaluator-side);
   - no gold/answer/equation leaked to runtime; 152C extractor/justifier see
     only question text (and whatever public evidence later approved).
5. **Metrics**
   - report honestly: total, answered, correct, wrong_answers, false_accepts,
     active_abstentions (with evidence_need), passive_abstentions, exact
     answer accuracy, per-schema/subset breakdown, confidence/calibration;
   - official GSM8K test remains sealed until a later freeze decision;
     exposed 50 diagnostic only regression/error analysis.
6. **No external LLM / no internet oracle at runtime**
   - public independent datasets may be used offline only after owner
     approval/license audit; no remote inference service as solver/teacher.

## Candidate workspace layout

```text
external/real-datasets/          # gitignored; no third-party data committed
  SVAMP/                         # e.g., MIT-licensed SVAMP repository
  ASDiv/                         # only after license review
  ...
NEXUS-153A/datasets-notes/       # optional our own license/provenance notes
```

## Preregistered behavior for 153B

- First evaluate frozen current system zero-shot on the sealed real eval set
  (expected low/zero; report honestly, no fitting to it).
- Build independent training curriculum from approved non-GSM8K real source(s)
  and/or diverse human/official independent data; never train on sealed eval.
- Acceptance gates: zero false accepts on contrast/must-abstain probes,
  integrity/retention gates, and honest real-eval score reporting; no claim
  of PASS if wrong answers or leakage; `promotion = NONE` pending human audit.
