# NEXUS-147CR1

Fix for NEXUS-147C syntax error in `gate_validity147c.py` line 195 (closing
`}` instead of `)` in `return dict(...)`). Root TRIL-Nexus instructions apply;
NEXUS-147C and all earlier artifacts/runs remain read-only.

- R1 supplies fixed local `gate_validity147c.py` and shim `run.py` preloading it
  before loading NEXUS-147C/run.py read-only.
- No logic/metric/audit change; no inference/training/network/history edits.
- CellBoundary credit addendum remains in NEXUS-147C and is referenced by report.
- New outputs use fresh folders under `NEXUS-147CR1/runs`.
