# NEXUS-164B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

164B per owner/ChatGPT parallel plan: acquire reusable semantic evidence from
real teacher language, not direct answer/program prediction. Uses approved real
ASDiv/MAWPS corpus (license ack, salt=NEXUS-158A split, exposed-50 excluded)
with silver relational evidence graphs derived from curriculum equations for
supervision; no evaluator gold at runtime. Predicted graphs feed 157A native
synthesis/J1-J8/native VM; 165A will integrate these acquired competencies
with HRL/native loop and ablations on fresh unseen eval.

## Files

- `run.py`: corpus/split/license/exposed-50 gates; prepare/validate curriculum
  evidence tokens for all train/dev/sealed rows via read-only 157A
  `evidence157a.curriculum_evidence_for_row`; train-only 155A tokenizer;
  train fresh token-level extractor via read-only 157A `extractor157a.
  train_extractor`; save checkpoint/SHA/curves/full training logs; extraction
  metrics (schema valid, exact evidence, roles/relations/goal exact) and
  end-to-end metrics (predicted graph -> `synthesis157a.synthesize_native` ->
  J1-J8 -> native execution) for dev/sealed/exposed-50/SVAMP observed;
  dev-only precision calibration via read-only 158AR1 `calibration158a`;
  historical lineage/core/checkpoint/access/retention gates; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Silver labels are equation-derived on real questions (only used/distractor
roles; relation/operand/result/goal graph), not human semantic annotations for
general entities/properties/events/states; cannot claim general semantic
competence. If predicted evidence graph is wrong, J1-J8 checks consistency with
it and may accept coherent-but-false interpretation. No training on SVAMP/
GSM8K; official GSM8K test sealed; no external LLM/Colab; no promotion.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164B\run.py --device cuda --license-ack --out .\NEXUS-164B\runs\semantic-acq-v1
```
