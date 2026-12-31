# NEXUS-161A

Phase-1 math concept/role interface + curriculum audit for the recovered
136R4 Factor136-style architecture (concept memory + pointer queries + HRL/VM,
no seq2seq decoder). Root TRIL-Nexus instructions apply; all earlier versions/
runs/checkpoints read-only.

- Read-only: does NOT train, infer, evaluate SVAMP/GSM8K, modify weights/
  thresholds/core, or access GSM8K; no external LLM.
- Audits approved real ASDiv/MAWPS train corpus on the same salt=NEXUS-158A
  split: total rows, single binary-operation rows (`add/sub/mul/div` root with
  two distinct quantity slots), operation distribution, transparent quantity
  span-to-token pointer feasibility using `quantities151.extract_quantity_details`,
  token length stats, pointer failure reasons, multi-step/other counts.
- Defines math concept schema for future 162A Factor136-style pilot:
  operation concepts, left/right quantity pointer queries, native composition/
  verification/execution/abstention contract, Phase-2 role concepts.
- Writes counts/schema only (`curriculum-manifest.json`, `summary.json`,
  `REPORT.md`, `results.zip`); no raw third-party question text; `--license-ack`
  required; `promotion = NONE`; no model claim.
