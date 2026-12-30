# NEXUS-128 design — Candidate-local relational utility

## Motivation

NEXUS-127 made HRL multi-hop reachability real, but its common C-anchor goal
universe allowed a smaller candidate (e.g. `4x`) to reach larger candidates'
anchors (`5x`, `6x`) via upward operations, so it selected small candidates and
had poor transfer. NEXUS-128 keeps multi-hop evidence but removes this
cross-candidate domination.

## Candidate-local graph

For each valid candidate h:

- anchors = C evidence (behaviors whose minimal public expression size shrinks
  with h), from the unchanged NEXUS-126 estimator;
- goals = B evidence (behaviors newly accessible within the bounded public
  space with h);
- graph nodes = root, candidate, anchors ∪ goals (capacity <= 16);
- candidate → own anchors;
- behavior → behavior edges for actual one-step operations on public probes
  `0..4`: S, doubling, add with public leaves (`a`, constants `0..2`, seed
  library entries);
- HRL Frontier predicts distances from candidate to all own B goals;
  `reachable_goals` counts HRL-reachable B goals;
- across candidates, max `reachable_goals` selects; tie/no reach → no commit.
- Direct-edge witness (candidate→B goals = 0) and BFS witness are audit-only;
  BFS equality with HRL is recorded.

## Fresh transfer suite

`nine_x_plus_two`, `five_x_plus_four`, `six_x_plus_four`; unused previously,
never passed to graph construction or selection.

## Limits

- local B goals are candidate-owned; counts across candidates compare
  different goal sets, so utility is normalized only by “fraction of own B
  goals reachable”. This is a first anti-domination test, not a general
  utility theorem.
- relation graph over public probe vectors is bounded affine-domain semantics;
  no new parameters, no training, no external LLM; promotion `NONE`.
