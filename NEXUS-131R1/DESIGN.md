# NEXUS-131R1 design — report fix

NEXUS-131 evaluation produced overall/component metrics and crashed only at
`report()` because the summary checkpoint dict omitted per-case `records`,
which the report writer used for error examples. NEXUS-131R1 includes those
records in the summary result while preserving all evaluation code, probes,
frozen checkpoints and metrics from NEXUS-131.

No scientific protocol change; no training; no loss/gradient evidence;
promotion `NONE`.
