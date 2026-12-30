# NEXUS-145B-R1

Fix for NEXUS-145B stage expected-status mismatch. Root TRIL-Nexus
instructions apply; NEXUS-120..145B and all earlier artifacts/runs remain
read-only.

- R0 results: category/effects/surfaces/commit/retraction gates all passed;
  queries and cold reload passed; integrity/access/retention passed; only
  `Stage status expectations matched` failed because probes compared
  `expected_status='category_resolved'` against actual surface-resolution
  `status` (`partial`/`resolved_unique`/`effect_resolved`), while category
  identity is checked separately via `category_status`/`category`.
- R1 provides fresh `probes145b.py` with expected_status corrected to the
  actual surface-resolution status (`category_unknown` remains for unknown
  category cases). Runtime logic/harness unchanged.
- Reuses NEXUS-145B `run.py`/`harness145b.py` and NEXUS-145A inventory
  read-only; failed/partial R0 run preserved.
- Uses taxonomy fields `capability_result`, `provenance_status`, `promotion`;
  no training/LLM/internet; `promotion` remains `NONE`; human audit pending.
- New outputs use fresh folders under `NEXUS-145B-R1/runs`.
