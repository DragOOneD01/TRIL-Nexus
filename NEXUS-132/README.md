# NEXUS-132 owner run guide

**Semantic Contract v3 — fine-grained relation line.**

## Why this exists

NEXUS-131R2 showed that Semantic Contract v2 collapses fine relations such as
ownership, keeping, physical contact, holding, containment, storage, housing
and enclosure into two coarse labels. Roundtrip consistency cannot recover
information the representation cannot express. NEXUS-132 opens the next step:
a new contract, fresh data, a new transducer trained from scratch, and a
pending human semantic audit.

## What is new

- Semantic Contract v3 with eight explicit relations:
  `@ownership`, `@keeping`, `@contact`, `@holding`,
  `@containment`, `@storage`, `@housing`, `@enclosure`.
- Every template expresses the relation through the predicate verb; old v2
  verbless templates are absent.
- Fresh study/development/exam splits with disjoint role/constraint/quantity
  vocabularies and disjoint surfaces.
- Held-out combination:
  `(@ask_owner, @enclosure, @which_entity, @negative)`.
- New 128x2 factorized transducer trained from scratch; no v2 weights loaded.
- Transparent structural input mask hides open-class arguments/constraints and
  preserves function words and the predicate token; relation learning remains
  in the model.
- Staged parse -> reverse training; sealed cold exam with frozen Stage-A parse
  anchor as independent parser verifier.
- Relation contrast probes (all within-group fine relation pairs) and a
  `semantic-preservation-human-audit.csv` sheet with pending human labels.

## Evidence rules

- No loss/gradient as competence evidence; loss is optimization telemetry only.
- No external LLM, no phrase-to-answer lookup, no hidden solver replacing the
  learned transducer.
- Older artifacts/checkpoints remain frozen read-only.
- `promotion` remains `NONE`; human semantic audit labels are pending.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-132\run.py --device cuda --updates 512 --beam 16 --seed 132031 --out .\NEXUS-132\runs\contract-v3-v1
```

If the output folder exists, use a fresh name such as `contract-v3-v2`.
Outputs include `summary.json`, `training.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `cold-exam/`,
`cold-exam/semantic-preservation-human-audit.csv` and `results.zip`.
