# NEXUS-147B-2R1

Fix for NEXUS-147B-2 PARTIAL result. Root TRIL-Nexus instructions apply;
NEXUS-147B-2 and all earlier artifacts/runs remain read-only.

- Diagnosis: not a metric error. All T1/T2 accuracy/native checks passed
  (T1 exam accuracy 1.0, zero false accepts, early stop at step 125; T2 exam 85/85
  labels, 18/18 aggregate, 64/64 standard, 3/3 unknown, early stop at step 70).
  The only failing gate was `t1_provider_coverage`: HTTP 429 rate limits from
  Wikimedia hosts after burst requests left bridge/owl/desk with only Datamuse
  valid (some terms < 2 valid providers). Raw hashes still verified for 23
  collected responses; no fabricated evidence.
- R1 supplies a fixed local `gateway147b2.py`: same allowlisted HTTPS boundary,
  plus bounded per-host pacing (1.2s Wikimedia, 0.25s Datamuse) and retry on
  HTTP 429/503 (max 5 attempts, Retry-After honored, wait capped 10s).
- Minor report-only display bug fixed: T2 `dev_eval` showed null because report
  read `dev_eval` instead of stored `dev`; R1 shim maps it for display.
- Metric thresholds and gates unchanged. All other B2 modules reused read-only
  from NEXUS-147B-2; reuses NEXUS-012 series patterns; no external LLM; no
  hardcoded answers; promotion NONE.
- New outputs use fresh folders under `NEXUS-147B-2R1/runs`.
