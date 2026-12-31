# NEXUS-169B

**R169-B — matched real-language comparison** on the frozen licensed
ASDiv/MAWPS salt=`NEXUS-158A` split (dev 233 / sealed 271), observed SVAMP
(1000) and exposed-50 (50). Root TRIL-Nexus instructions apply; all earlier
versions/runs/artifacts read-only; no earlier file edited. No training, no
Transformer inference/runtime, no external LLM/network; `promotion=NONE`.

- **Read-only matched comparison** of frozen per-item result artifacts:
  - Transformer 164B (`NEXUS-164B/runs/semantic-acq-v1`);
  - Transformer 166B (`NEXUS-166B/runs/conceptmemory-real-v1`);
  - historical native real-language 167R2 (`NEXUS-167R2/runs/staged-real-r2-v1`,
    preserved `PARTIAL_OR_FAILED`/`UNKNOWN` provenance, not the current chain);
  - verifies each arm summary status/flags, row replay against stored
    aggregates, identical unique question-hash sets across arms/splits, same
    corpus/license SHA-256 and split metadata (`NEXUS-158A`, disjoint,
    exposed50 overlap 0); computes paired overlaps/deltas.
- **Current validated native chain** (L/W/P/C/S/R11 Tier-1/2/3/4 + R12R1) has
  no validated raw-language question→answer interface; its R169-B arm honestly
  reports `unsupported_no_validated_raw_language_interface` with abstention on
  every real item (0 answers/fabrication). Controlled synthetic results
  (R12R1/Tier4/R169-A) are recorded separately and are NOT raw-language
  comparisons.
- **Structured-evidence reference** NEXUS-163AR1 recorded separately (dev/sealed
  structured spec 100%, raw-language gap, exposed-50/SVAMP metrics): shows
  native arithmetic/VM is not the bottleneck.
- **Integrity/retention**: frozen L/W/P/C/S/R10/R11 Tier-1/2/3/4 + R12R1
  retention bit-identical, frozen artifact SHA-256 unchanged, R12R1/audit169/
  R169A/163AR1/arm artifacts unchanged, historical lineage/core/checkpoints/
  native-access/retention true; no raw question text copied (hashes/statuses/
  aggregates only); `capability_result=FAIL` for the current validated chain on
  raw real-language ASDiv/MAWPS scope; `provenance_status=VERIFIED`,
  `promotion=NONE`; human semantic audit pending.
- **Scope limit**: R169-B is a comparison/diagnostic, not new English
  curriculum/training; external curriculum from René's team is a separate
  future step. Synonyms/paradigms/raw English composition are not trained yet.
