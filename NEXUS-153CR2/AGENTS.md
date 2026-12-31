# NEXUS-153CR2

Fix for NEXUS-153CR1 import provenance assertion. Root instructions apply;
NEXUS-153CR1 and all earlier artifacts/runs read-only.

- R1 imported its local copied `real_curriculum153c.py` from NEXUS-153CR1 but
  asserted the module came from `NEXUS-153C`, raising RuntimeError at startup.
- R2 updates the assertion to `NEXUS-153CR2`, keeps `_sha_bytes` fix and all
  real-corpus training/evaluation/license guardrails unchanged; fresh output.
- Real corpus source license acknowledgement remains required; no SVAMP
  challenge training; no GSM8K test; no external LLM; `promotion = NONE`.
- New outputs under `NEXUS-153CR2/runs`.
