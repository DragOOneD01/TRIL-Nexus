# NEXUS-126R1 design — Causal HRL Utility Audit

## Purpose

NEXUS-126 removed explicit Python ranking and encoded candidate→evidence edges
for HRL Frontier reachability. This audit asks whether HRL Frontier contributes
a distinct cognitive operation beyond trivially counting direct edges, and
whether its outputs are causally sensitive and representation-stable.

No estimator, checkpoint, or selection result from NEXUS-126 is modified.

## Audit controls

- **Direct-edge witness:** deterministic count of direct evidence edges per
  candidate; compared to HRL reachable counts. Audit-only; not production
  fallback.
- **Permutation invariance:** actual evidence graphs rerun under alternative
  node-symbol permutations; counts/selection must remain invariant.
- **Duplicate evidence:** duplicate all evidence goals for one candidate at a
  time, introducing artificial redundancy; test whether selection flips.
- **Contradictory evidence:** synthetic reachability graph with opposing
  evidence goals; reachability cannot encode contradiction; recorded as a
  representational limitation.
- **Decisive evidence removal:** remove one evidence goal from the selected
  candidate; test reconsideration/tie/no-selection.
- **Multi-hop indirect evidence:** synthetic paths of lengths 1, 2, 3 to goal;
  test HRL relational reachability vs direct-edge counting.
- **Historical NEXUS-125 baseline:** evaluate frozen NEXUS-125 chosen `h` on
  the same fresh NEXUS-126 transfer suite read-only; compare with frozen
  NEXUS-126 reference.

## Interpretation

If HRL reachable counts equal direct-edge counts and selection matches witness
on all actual graphs, then NEXUS-126 selection is observationally equivalent
to direct edge counting; HRL does not yet add cognitive utility reasoning in
that graph form. Multi-hop probe shows whether relational reachability exists
as a separate capability that could be used by a future evidence graph.
Duplicate and removal probes characterize sensitivity and causal dependence.
