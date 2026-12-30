# NEXUS-132 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the new contract-v3 corpus,
model, training, sealed exam, probes, documentation and owner command only.
No training, exam, workload or checkpoint was executed by the coding agent.

## Reuse inventory

Validated earlier competencies and artifacts remain read-only and are not
discarded:

- 128x2 factorized transducer architecture and role/constraint pointer
  binding: `NEXUS-110/model110.py` (`Base110`, `ROLES`, `encode_source`);
- counterfactual pairing, factor contrastive/invariance helpers and staged
  parse -> reverse protocol ideas: NEXUS-113/115 lineage (protocol re-expressed
  for v3, no old source edited);
- open-predicate preservation and mask reasoning: NEXUS-115/NEXUS-118
  (re-expressed in `NEXUS-132/model132.py`);
- beam verification pattern: NEXUS-111R1/NEXUS-115 (re-expressed as
  `beam_realize132`);
- sealed prepared splits, cold exam subprocess/custody and integrity hashing:
  NEXUS-113/115/116R1 pattern;
- relation-preservation audit concept and human audit sheet: NEXUS-131R2;
- frozen core inventory/unchanged checks via `cognition094` and
  `study091r4.setup`.

No NEXUS-115/116R1 checkpoint is loaded: contract-v2 factors and
representations are incompatible with contract v3. The old v2 line remains
preserved and immutable.

## Files

| File | Responsibility |
|---|---|
| `corpus132.py` | Contract v3 templates, eight relations, fresh split generation |
| `lessons132.py` | Pair checks, surface/relation/held-out checks, seal |
| `model132.py` | New `Factor132`, structural grammar mask, parse metrics, beam/greedy evaluation |
| `train132.py` | Behavioral-selection staged parse -> reverse training |
| `probes132.py` | Fresh relation contrast pairs and held-out controls |
| `exam132.py` | Cold exam, anchor verification, human audit CSV |
| `run.py` | Owner entry, cold exam subprocess, report, archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | Scope, command and design |

## Guardrails

- No old implementation, checkpoint, report or run modified.
- No external LLM; no phrase-to-answer lookup; no hidden semantic solver.
- Loss/gradient are optimization telemetry only; selection and gates use
  behavior, relation/lexeme preservation, composition and held-out controls.
- Gold frames are scoring-only and never enter parser/mask/realizer inference.
- Exam sealed from selection; cold exam runs in a separate process with
  custody check.
- Human semantic audit labels remain pending; `promotion` remains `NONE`.

## Owner run command

One line, from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-132\run.py --device cuda --updates 512 --beam 16 --seed 132031 --out .\NEXUS-132\runs\contract-v3-v1
```

If `contract-v3-v1` already exists, use a fresh output folder name.
