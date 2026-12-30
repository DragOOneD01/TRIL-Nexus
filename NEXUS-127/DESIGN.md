# NEXUS-127 design — Relational Compression Utility

## Motivation

NEXUS-126R1 confirmed that direct candidate→evidence edges make HRL Frontier
equivalent to direct edge counting. NEXUS-127 keeps the structural estimator
unchanged and builds a graph where reaching common structural evidence goals
requires multi-hop relational composition.

## Evidence graph

- Evidence anchors per candidate: C evidence (behaviors whose minimal public
  expression size shrinks when candidate h is added), from NEXUS-126
  `structural126.py` unchanged.
- Common goal universe: union of C anchors across valid candidates.
- Graph nodes: root, candidates, common C behavior goals (capacity <=16).
- Edges:
  - root → all nodes;
  - candidate → its own C anchors;
  - behavior → behavior if b2 equals `S(b1)`, `2*b1`, or `b1 + leaf` on
    public probes `0..4`, where leaf ranges over base `a`, constants `0..2`,
    and seed library procedure behaviors.
- HRL Frontier predicts distances for every candidate→common-goal pair.
  Reachable count uses HRL predictions (not Python graph traversal).
  Maximum HRL-reachable count selects; ties/no reachable → no commitment.
- Direct-edge witness (anchors only) and BFS reachability witness are computed
  for audit comparison only; neither is a production fallback.

## Fresh transfer

`nine_x_plus_one`, `ten_x_plus_two`, `six_x_plus_three`; independent of all
previous transfer suites and hidden from graph construction/selection.

## Limits

- Relation edges use public-probe behavior vectors; this is a bounded affine
  domain relation graph, not general semantic relation learning.
- HRL is used relationally now, but utility remains host-defined structural
  reachability; no claim of general autonomous utility.
- Target retry, ablation, persistence and transfer follow NEXUS-126 audit
  protocol; no training, no checkpoint changes, promotion `NONE`.
