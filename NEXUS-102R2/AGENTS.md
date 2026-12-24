# NEXUS-102R2

Revision of NEXUS-102R1 fixing the device mismatch during calibration:
`score_rows` now moves the reranker, mean and std to the base model device
before scoring features on CUDA. NEXUS-102/102R1 sources remain read-only and
imported from their sibling directories. The root TRIL-Nexus instructions apply.

- Base parser and historical sources remain pinned; only the reranker learns.
- New outputs use fresh folders under `NEXUS-102R2/runs`; promotion remains `NONE`.
