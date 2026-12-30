# NEXUS-147DR1

Balanced-evaluation fix for NEXUS-147D PARTIAL T1. Root TRIL-Nexus instructions
apply; NEXUS-147D and all earlier artifacts/runs remain read-only.

- R1 fixes T1 dataset/metrics: deterministic class-balanced selection per split
  (equal VERIFIED/UNVERIFIED/INVALID counts; min 8/class required), 20-dim
  features including real provider response-length features, full-feature
  no-internet ablation (all evidence-derived features zeroed), persisted
  per-case records and recomputed metrics.
- Thresholds/prereg criteria remain NEXUS-147D's (no tuning after seeing D run);
  local T1 module shadows D's t1_147d.py read-only; rest of runner reused from
  NEXUS-147D.
- T2 unchanged; gateway/early stop/native aggregate reused read-only; no LLM;
  no hardcoded answers; promotion NONE; CellBoundary credit in NEXUS-147C
  addendum.
- New outputs use fresh folders under `NEXUS-147DR1/runs`.
