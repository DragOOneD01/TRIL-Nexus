# NEXUS-166A-4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose and approved scope

Bounded ConceptMemory-native internalization step plus read-only 164B
comparison audit, following owner approval of ConceptMemory and 164B/166A-4
comparison. Fresh version folder; NEXUS-166A-1..3R1 artifacts/runs/checkpoints
read-only.

## Files

- `run.py`:
  - imports delivered NEXUS-166A-3 runner helpers and NEXUS-166A-3R1 probes
    read-only; reruns acquisition/explanation/conflict loop on frozen 136R4;
  - builds `surface_plan` for 12 committed surfaces (4 category + 8
    explanation/chain), with canonical first target for action synonym sets;
  - deep-copies frozen Factor136 and extends vocabulary with copy-initialized
    token embeddings (`token-copy` main arm); encoder/ConceptMemory frozen;
  - evaluates a 38-probe suite without journal/string expansion, fail-closed
    on unknown non-owner tokens; compares external-journal reference,
    no-internalization baseline and diagnostic prototype-initialized arm;
  - verifies exact embedding copy, hidden-state equivalence to base model on
    target-substituted text, and measures contextual-state alignment to
    ConceptMemory prototypes;
  - ablates each internalized lexicon entry in model.ids copies; repeats
    prototype geometry/lesions on internalized model;
  - saves fresh `internalized-model.pt` + `.sha256` under run folder; cold
    reload child loads candidate checkpoint and evaluates all probes;
  - reads `NEXUS-164B/runs/semantic-acq-v1` summary/checkpoint read-only and
    writes `comparison-164b.json` with explicit non-comparability scope;
  - integrity/retention/native access/HRL/journal checks; writes
    `summary.json`, `REPORT.md`, JSON phase outputs and `results.zip`;
  - `capability_result=PARTIAL`, `promotion=NONE`, `training_updates=0`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Method note

Internalization here is **copy-initialization of extended vocabulary rows**
from committed target surface embeddings (no gradient training, no prototype
updates). It moves lexical association out of runtime text expansion into the
model's token-embedding table, while predictions still flow through the frozen
encoder and `ConceptMemory` prototypes. ConceptMemory alignment/lesions are
measured; this is not proof of learned arbitrary meaning or open-world
language. Prototype-initialized arm is diagnostic only.

## Limits

Bounded formal-inventory 136R4 world, authored probes. 164B comparison is
protocol/mechanism audit only (164B real ASDiv/MAWPS silver extractor vs this
bounded internalization); accuracy numbers are not directly comparable. No
SVAMP/GSM8K evaluation in this version. No promotion; human semantic audit
pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-4\run.py --device cuda --out .\NEXUS-166A-4\runs\conceptmemory-internalization-v1
```
