# NEXUS-147C

Read-only reproducibility audit + gate-validity/gate-family analysis. Root
TRIL-Nexus instructions apply; all historical runs/artifacts remain read-only.

- No model inference, no training, no network, no historical modification.
- Audits selected runs (145B-R1, 146R2, 147B-1, 147B-2R1) by recomputing
  verifiable metrics/hashes from saved artifacts and comparing with declared
  reports/summaries; missing raw prediction data is `UNVERIFIABLE` (not PASS).
- Includes negative-control selfchecks (tampered metric/hash/missing/unverifiable)
  proving the audit detects discrepancies.
- Gate-validity review includes template/token overlap audit and explicit
  verdicts: T1 internet competence NOT_SUPPORTED_BY_GATES (rule comparator 1.0,
  deterministic synthetic trust labels), T2 aggregate/template SCOPED_PARTIAL,
  early stop and network provenance SUPPORTED_SCOPED; gaps and pre-registration
  requirements documented.
- CellBoundary/Glen attribution recorded in `THIRD_PARTY_NOTICES_ADDENDUM.md`
  (MIT per owner analysis, mentioned revision c5b0a640); no code copied or
  dependency added; exact upstream copyright line must be copied from upstream
  LICENSE before any code adaptation.
- Taxonomy fields `capability_result=NOT_RUN`, `provenance_status` (UNKNOWN if
  any artifact/metric unverifiable), `promotion=NONE`; human semantic audit
  pending.
- New outputs use fresh folders under `NEXUS-147C/runs`.
