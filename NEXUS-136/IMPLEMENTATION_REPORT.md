# NEXUS-136 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the new architecture,
curriculum, training/evaluation runner and owner command only.  No training,
evaluation or checkpoint workload was executed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `corpus136.py` | concept facts, sentence/objective corpus, worlds/answers, held-out compositions |
| `lessons136.py` | split checks, concept coverage and seal |
| `model136.py` | `ConceptMemory`, `Factor136`, lexical/pointer/concept heads, `HRLAdapter`, candidate generation |
| `train136.py` | 4 arms (2 curriculum × 2 HRL modes), 2048-update bounded training, behavioral dev selection |
| `exam136.py` | cold exam on sealed held-out compositions, native access gates, retention |
| `run.py` | owner entry, preparation/training, cold exam subprocess, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse inventory

Read-only reuse only:

- NEXUS-090R1/090R3 HRL/Frontier native access, verification, agenda, native
  execution and historical retention;
- frozen Academy/native core setup via `study091r4.setup`;
- NEXUS-086R1 inventory planning/contract expectations; no historical language
  weights are loaded into the new model.

## Guardrails

- No old files/checkpoints modified; no old version rolled back.
- `frozen` HRL mode keeps native core frozen; `trainable` mode trains only the
  new NEXUS-136 HRL grounding adapter; historical core weights remain frozen
  and are checked with `core.unchanged()`.
- No external LLM, no phrase-to-answer lookup, no hardcoded runtime ontology;
  concept labels/surfaces are curriculum data.
- Correct expected objectives/answers are evaluator-only; exam sealed and
  evaluated in a separate process.
- Loss/gradient are optimization telemetry; selection is behavioral dev.
- `promotion` remains `NONE`; human semantic audit remains pending.

## Owner command

One line, from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name.
