# NEXUS-123

Deferred competency acquisition on top of the NEXUS-122 whole-root procedure
library. Root TRIL-Nexus instructions apply; NEXUS-120, NEXUS-122 and all
earlier versions remain read-only.

- Phase 1 is the fixed-order NEXUS-122 acquisition pass: solve tasks using the
  whole-root library; unsolved tasks are retained as pending with their visible
  examples only.
- Phase 2 retries pending tasks in original order, using only procedures
  verified and stored in the isolated whole-root library. Holdout examples are
  scoring-only and never decide a retry.
- Recovery repeats sweeps only while the library grows; it stops when all
  pending tasks resolve or a sweep adds no new procedure. The cap is
  `len(TASKS)` sweeps.
- No grammar expansion, no size-limit increase, no neural weights, no frozen
  neural model, no external LLM, no sealed exam.
- Reuses frozen `NEXUS-120/synth120.py` and `NEXUS-122/tasks122.py` read-only;
  all seven acquisition orders and seeds match NEXUS-122.
- Reports initial/final solved counts, recovered tasks, per-task attempts,
  initial/recovery/total nodes and time, final library and persistence checks.
- New outputs go under fresh `NEXUS-123/runs` folders. Promotion remains
  `NONE`.
