# NEXUS-147CR1 — AUDIT_ONLY

Production promotion — none.
Read-only reproducibility audit + gate-validity/gate-family analysis; no model inference, training or network.

capability_result — `NOT_RUN`
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Reproducibility counts

- `147B2R1`: MATCH=27, MISMATCH=0, MISSING=0, UNVERIFIABLE=3
- `147B1`: MATCH=13, MISMATCH=0, MISSING=0, UNVERIFIABLE=0
- `146R2`: MATCH=19, MISMATCH=0, MISSING=0, UNVERIFIABLE=0
- `145BR1`: MATCH=17, MISMATCH=0, MISSING=0, UNVERIFIABLE=0

## Gate-validity verdicts

- `C-B2-T1-INTERNET-COMPETENCE`: `NOT_SUPPORTED_BY_GATES`
- `C-B2-T2-AGGREGATE`: `SCOPED_PARTIAL`
- `C-B2-EARLY-STOP`: `SUPPORTED_SCOPED`
- `C-B2-NETWORK-PROVENANCE`: `SUPPORTED_SCOPED`

## Negative controls

- All passed: `True`

## Scope and limits

- Read-only audit of saved artifacts; no retraining, no model call, no network call.
- T1 raw per-case predictions are not persisted; those items are marked UNVERIFIABLE, not PASS.
- Gate validity analysis is a retrospective review/checklist, not proof of any cognitive competence; it documents why B2 T1 PASS does not establish internet-derived competence.
- CellBoundary principles credited in THIRD_PARTY_NOTICES_ADDENDUM.md (MIT; mentioned revision c5b0a640); no CellBoundary code copied or depended on.
- `promotion = NONE`; human semantic audit pending.
