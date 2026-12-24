# Validation — NEXUS-012R

- 8/8 new unit tests passed.
- 16/16 combined 012 and 012R unit tests passed (4.814 s).
- Exact snapshot from NEXUS-012_report_20261215_180330_574935100.zip, SHA256 b6df774db9ad5b94c47036379e207dd4622e46ef22c01ca2b7603453a4901014.
- Original strict parser fails (`inconsistent county name`). Recovery succeeds: 22,200 rows, 3,234 raw nodes, 18,966 directed edges, 8 quarantined nodes, 3,226 retained nodes, 18,872 retained directed edges. 94 directed edges excluded; no added edges.
- Snapshot audit passed all three scope checks.
- CPU --small end-to-end: generated all 1,728 predictions and 46 scope records. 16 damaged-endpoint and 16 damaged-intermediate scopes abstained; 2 unknown endpoints abstained; 12 clean scopes preserved exactly. Cognitive verdict correctly false with untrained random weights.
- Full-width trained CUDA run, new live download, and full historical regression not performed here. No trained checkpoint files bundled. No resume.
