# NEXUS-153A — Candidate independent real-language datasets

All entries require owner review/approval and license/provenance verification
before download/use. No third-party dataset is included by 153A. Do not use
GSM8K or GSM8K-derived/mirrored data for training; official GSM8K test stays
sealed.

## SVAMP (preferred first real evaluation candidate)

- Repo: `https://github.com/arkilpatel/SVAMP` (NAACL 2021).
- License: **MIT** (LICENSE Copyright (c) 2021 Arkil Patel) — verified via
  repository LICENSE/README.
- Size: 1,000 challenge items (`SVAMP.json`; fields include ID, Body,
  Question, Equation, Answer, Type).
- Why: real human-written/edited natural-language arithmetic word problems,
  explicitly a robustness challenge set; not a GSM8K split; small enough for
  offline CPU/GPU audit.
- Caveats: constructed as controlled variations over ASDiv-A and MAWPS source
  problems; **do not train on full ASDiv/MAWPS while using SVAMP as sealed
  eval** without excluding source overlap. Public since 2021 — but our models
  are trained from scratch on synthetic curricula and do not use external
  LLMs; still treat SVAMP as sealed eval, not training data.
- Suggested role: sealed external evaluation/stress set (1000 items), and
  diagnostic per-type breakdown. Use only after owner approval.

## ASDiv / ASDiv-A

- Repo: `https://github.com/chaochun/nlu-asdiv-dataset`.
- License: declared **CC BY-NC 4.0** in dataset metadata/README (no top-level
  LICENSE file in upstream repo; verify README and terms before use;
  noncommercial only).
- Size: 2,305 English MWPs; ASDiv-A arithmetic subset ~1,218; XML format
  (Body, Question, Solution-Type, Answer, Formula).
- Caveats: CC BY-NC 4.0 restricts commercial use; overlap with MAWPS/SVAMP
  lineage; not for use as training set if SVAMP is the sealed eval without
  source-overlap exclusion.

## MAWPS

- Repo referenced: `https://github.com/sroy9/mawps` (citation Koncel-Kedziorski
  et al. 2016); size ~1,921 in SVAMP splits (paper corpus larger).
- License: **not verified here**; check repository/LICENSE and source terms
  before any use. Treat as unapproved until audited.

## AQuA-RAT / MathQA

- AQuA-RAT license reported Apache 2.0; MathQA derived from AQuA-RAT with
  operation-based formalisms; multiple-choice algebra problems, not the same
  grade-school free-response distribution as GSM8K.
- Check exact repository license/terms; not automatically approved; useful as
  later independent stress/training source only if license and task format fit.

## Explicit exclusions

- GSM8K official train/test/diagnostic and derivatives/mirrors — no training
  on them; official test sealed until freeze.
- Any dataset whose provenance/license cannot be established, or that leaks
  answers/equations into runtime input.
- Any external LLM-generated answer oracle or remote inference service.

## Next action

Place approved dataset clone/files under `external/real-datasets/<name>/`
(gitignored), keep the upstream LICENSE/README alongside, then run
`NEXUS-153A/audit153a.py` to record hashes, schema, duplicates, and overlap
with local prior/exposed-50 diagnostic. No training starts until 153B explicit
approval.
