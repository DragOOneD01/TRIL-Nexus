# NEXUS-131R1

Report fix for NEXUS-131 parser vs reverse/realizer diagnostic. Root
TRIL-Nexus instructions apply; NEXUS-120..131 and all earlier artifacts remain
read-only.

- NEXUS-131 completed evaluation and produced metrics but crashed in report
  rendering because per-case records were not copied into the checkpoint
  result dict.
- NEXUS-131R1 retains the per-case records in the report result and reuses
  NEXUS-131 evaluation code, probes, checkpoints and protocol unchanged.
- No training, no checkpoint changes, no loss/gradient evidence, no external
  LLM, no HRL substitution; promotion remains `NONE`.
