# NEXUS-105R1

Stage B of the grounded language faculty: dialogue-history conditioning on top
of the stage-A plan-context realizer. The root TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Forward parser remains frozen NEXUS-100R1 (`step-4096.pt`, SHA
  `9d183fee...`); no transformer growth.
- Reverse model is 128x2, initialized from the selected NEXUS-105 stage-A
  plan-memory checkpoint (`5e4cbf08...`), with an added learned history-context
  memory (`history_proj`/`history_norm`) that aggregates prior dialogue turns
  into the encoder context alongside the plan context.
- `Contact105` carries grounded dialogue history from the actual session and
  passes it to response realization; history does not leak across dialogues.
- Study-only dialogue examples are built from authored study rows; development,
  reverse-development and sealed examination remain NEXUS-094R1 splits.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-105R1/runs`.
