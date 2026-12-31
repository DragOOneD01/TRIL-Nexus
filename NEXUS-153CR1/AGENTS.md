# NEXUS-153CR1

Fix for NEXUS-153C startup TypeError. Root TRIL-Nexus instructions apply;
NEXUS-153C and all earlier artifacts/runs read-only.

- 153C crashed before training/curriculum writes: code passed bytes to `_sha`
  (expects a file path) for `sealed_eval_hashes_sha256`.
- R1 adds `_sha_bytes`, uses it for sealed hash manifest, version
  `NEXUS-153CR1` and fresh output dir; training/eval/license guardrails
  unchanged; failed 153C run preserved.
- Real-corpus training uses approved ASDiv/MAWPS source in SVAMP checkout
  (`--license-ack`), never SVAMP challenge items or GSM8K; official GSM8K test
  sealed; no external LLM; raw third-party question text not copied;
  `promotion = NONE`.
- New outputs under `NEXUS-153CR1/runs`.
