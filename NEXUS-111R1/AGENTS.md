# NEXUS-111R1

Revision of NEXUS-111 fixing `model111.beam_realize` tuple ordering
(`active`/`finished` mixed `(prefix, score)` and `(score, prefix)`, causing
`TypeError: 'float' object is not iterable` after Stage-B training). NEXUS-111
remains read-only. Root TRIL-Nexus instructions apply.

- Normal `all` mode trains fresh NEXUS-111R1 checkpoints with fixed beam.
- `recover` mode evaluates existing failed NEXUS-111 checkpoints read-only on
  the untouched sealed prepared exam with the fixed beam decoder and writes
  only into a fresh `NEXUS-111R1/runs` folder.
- Legacy NEXUS-111 checkpoint records are accepted read-only for recovery;
  new checkpoints are stored as NEXUS-111R1.
- Promotion remains `NONE`.
