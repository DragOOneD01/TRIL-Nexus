# NEXUS-136 owner run guide

**Concept-grounded language acquisition — 2 curriculum arms × 2 HRL modes.**

## Architecture

- learned `ConceptMemory` (prototypes + relation/fact heads);
- lexical association from contextual token states to concept prototypes;
- action/item/attribute concept heads and owner/quantity copy pointers;
- `HRLAdapter` trainable only in the `trainable` HRL mode; it reranks
  candidate objectives;
- historical NEXUS-090R1/090R3 native HRL/Frontier core remains frozen,
  authoritative and verified unchanged in both modes.

## Arms

| Arm | Curriculum | HRL mode |
|---|---|---|
| `concept_first-frozen` | concept facts → simple forms → full composition | native core frozen |
| `concept_first-trainable` | same | native core frozen + trainable NEXUS-136 HRL adapter |
| `direct-frozen` | all data uniformly | native core frozen |
| `direct-trainable` | all data uniformly | native core frozen + trainable NEXUS-136 HRL adapter |

Budget: **2048 updates per arm**, checkpoints at 256/512/1024/2048.
Selection is behavioral on development (objective exact, native execution,
native answer); loss is telemetry only.

Study sees all concept words but only a subset of attribute-item combinations;
development and examination use held-out compositions of seen concepts.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name such as `concept-acquisition-v2`.

Outputs include prepared splits, per-arm checkpoints, `training.json`,
`cold-exam/`, `REPORT.md`, `summary.json`, `diagnostics.jsonl`, `manifest.json`
and `results.zip`.  Promotion remains `NONE`; owner decides any promotion.
