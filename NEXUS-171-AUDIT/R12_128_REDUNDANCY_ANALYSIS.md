# NEXUS-171-AUDIT — R12/128 Structural Redundancy Analysis

**Baseline:** `5334647cba1ce42146328754347ecf628b49901b`. Static source analysis
only; no execution or graph modification. This document separates
**source-supported conclusions** from **hypotheses**.

## 1. Exact code path inspected

- `NEXUS-167R12/hypothesis_runtime.py`:
  - `extract_delta` (32-62), `apply_hypothesis` (65-89),
    `HypothesisGenerator.generate` (92-152),
    `ObservableVerifier.verify` (155-180), `compatibility_select` (183-200),
    `DiscoveryRuntime._candidate_infos` (219-238),
    `_select_and_commit` (240-312), `discover` (314-353),
    `observe_acquire` (461-560), `retract` (562-577).
  - Owner wiring: `NEXUS-167R12/run.py:642-672` instantiates
    `FrontierEvidenceSelector` (NEXUS-126/frontier126.py:22-148) and
    `LocalRelationalSelector` (NEXUS-128/relational128.py:48-158); `hrl_select`
    calls `relational.select(candidate_infos, case_id=..., permutation_seed=0)`.
- `NEXUS-126/frontier126.py`:
  - `FrontierEvidenceSelector.evaluate` (47-148): for each candidate evidence
    set, graph adds edge `candidate_symbol -> goal_symbol` iff `goal` is in
    that candidate's evidence set (lines 84-92); pairs are all
    candidate×goal; reachable count increments for each distance not
    `unreach/abstain` and `>0` (108-111); max count unique → selected.
- `NEXUS-128/relational128.py`:
  - `LocalRelationalSelector.evaluate_candidate` (67-126): nodes = anchors ∪
    goals; edges `candidate -> anchor` for all anchors (90-91);
    `left -> right` for all supplied relations (92-93); pairs
    candidate→goal (94); reachable count same condition (100-104);
    `bfs_witness_count` (53-65) computes exact reachability from anchors over
    relations.
  - `select` (128-158): counts per candidate; status `HRL_NO_REACHABLE_GOAL`,
    `HRL_SELECTED`, `HRL_TIE`; no candidate filtering inside selector.
- `NEXUS-128R1/selector128r1.py:32-173`: candidate attempts `evaluate_candidate`
  produce `matches`; `matched_ids` → `anchors`; `goals = observation_ids`;
  `relations` = every ordered pair of distinct anchors (71-77); `relational.
  select` (96); `full_indices = [count == goal_count]` (99-100);
  `compatible_surfaces` from full indices; `all_match` also computed (87-88).
- `NEXUS-145B/harness145b.py:127-177,180-304`: same anchors/goals/complete
  clique and full-goal readout; category grouping after selector.
- `NEXUS-128/relational128.py:build_local_graph` (19-45) is a **different**
  richer graph builder using public leaf behaviors and one-step relations; it
  can add relation edges from anchors to non-anchor goal nodes. Callers that
  actually supply those relations are a separate case.

## 2. Structural equivalence in R12/128R1/145B

### Assumptions (source-supported for the inspected call paths)

1. `goals` is a set/list of experience/observation IDs for the same token
   length (R12 `_candidate_infos` lines 224-225; 128R1 `goals =
   list(observation_ids)`; 145B `goals = [observation['id'] ...]`).
2. `anchors` is computed by upstream native behavior/verification matches and
   every anchor ID is one of those same-length experiences/observations
   (R12 `ObservableVerifier.verify` loops only experiences of target length
   and appends exp id on match, lines 163-175; 128R1 matched_ids from
   observations; 145B same).
   Therefore **A ⊆ G**.
3. `relations` is the complete directed clique among anchors (R12 227-231;
   128R1 72-77; 145B 153-159): `{(a,b): a,b∈A, a≠b}`.
4. Graph construction adds candidate→a for every a∈A, and relation edges only
   among anchor nodes; pairs are (candidate, g) for g∈G. Goal nodes are only
   targets; there are no edges into a non-anchor goal except if that goal is
   also an anchor (since all non-root nodes with incoming edges are anchors or
   goal nodes; relation edges target only anchor nodes).
5. HRL reachability readout accepts distance if not UNREACH/ABSTAIN and >0.

### Derivation

Reachable set from the candidate symbol:
- one hop: all `a ∈ A` (candidate→anchor edges);
- further hops: only nodes in `A` (relations among anchors); no edge leaves A
  toward any non-anchor goal;
- thus reachable goal nodes = `{g ∈ G : g ∈ A} = A ∩ G`.
By assumption 2, `A ⊆ G`, hence:

```
reachable_goals = A ∩ G = A
```

and therefore:

```
count == |G|  ⇔  A == G
```

For R12, `ObservableVerifier.verify` returns `status='verified'` iff there are
no failures and anchors nonempty. For same-length experiences, every
successful apply appends the experience ID to `anchors`, and any failure
appends to `failures`; hence `status='verified'` ⇔ `A == G` (assuming all
same-length experiences have valid delta/tokens; invalid delta yields failure
and is not in anchors). `_select_and_commit` also has `goal_count = len(G)` and
full_indices where `reachable count == goal_count`, so with exact HRL
predictions, selection matches the verifier's full-coverage condition. In
128R1/145B, `all_match` is independently computed as `all(attempt['matches'])`;
with exact reachability, `count == |G|` ⇔ `A == G` ⇔ `all_match` (for attempts
covering all observations). Thus the selector adds no candidate compatibility
information beyond the precomputed anchors/matches.

**Historical empirical corroboration (not a proof substitute):** R12R1
historical report records `proposals_count=1`, `goal_count=3`,
`reachable_counts=[3]`, `compatible_count=1`, selected unique for both primary
and paraphrase discovery; compatibility-only selfcheck function in R12
computes exactly `len(set(anchors) & set(goal_ids))` (lines 183-200), which is
the same formula. The task's preliminary external finding of identical outcomes
on 16 matched probes between compatibility-only and actual HRL selector is
consistent with this source equivalence; it remains preliminary external
evidence (not independently reproduced here).

## 3. HRL access to additional decision-relevant information

Within the inspected path, `FrozenFrontierEngine.distances` receives:
- `edges` (the encoded graph described above; node symbols are randomly
  permuted by the caller seed),
- `pairs` (candidate symbol, goal symbol),
- `size`, `case_id`, batch size.
No anchor labels, no observation content, no verifier failures, no feature
values, no evaluator labels, and no cross-candidate information are passed
besides graph topology and pair identities. `LocalRelationalSelector` also
computes BFS witness count from the same anchors/goals/relations for audit
only (not used in selection). Therefore HRL has **no additional
decision-relevant information** in this path beyond the graph; the graph
topology already is `A` plus anchor clique.

The selector's `selected_index`/`tie` aggregate fields are computed by Python
from `reachable_counts`; `_select_and_commit` does not use `selected_index` at
all—it uses only `reachable_counts` (lines 259-274), which for clique graphs
equals exact `|A|` under exact predictions. R12 `hrl_select` wraps selector
output and exposes `reachable_counts`/runs; no hidden HRL value affects commit.

## 4. What existing native inputs can break the equivalence

Source-supported conditions under which `reachable_goals != A ∩ G` or selection
is no longer simply `A`:

1. **Anchors not subset of goals** (e.g., goals restricted to new B behaviors
   while anchors include C behaviors): then reachable goals = A∩G, not |A|;
   full-goal condition still checks coverage of G. This is set algebra, not
   extra semantic info; still exact intersection.
2. **Relations include edges from anchors to non-anchor goal nodes** (public
   behavior-consistency relations beyond clique; e.g., NEXUS-128
   `build_local_graph` using public leaf behaviors/S/doubling/add edges, or
   R12 if `_candidate_infos` were changed to include such relations): then a
   multi-hop path can reach a goal not in A, so reachable > |A∩G|; this could
   make the selector sensitive to public relational structure not captured by
   anchors alone.
3. **Relations include nodes outside anchors∪goals or self-loops**: current
   R12 only complete clique; graph capacity 16; if relation endpoints not in
   node_symbols, `evaluate_candidate` would KeyError; not present.
4. **Different goal universe/readout** (e.g., NEXUS-126 direct evidence-set
   graph or future thresholded counts): equivalence becomes intersection of
   evidence set with universe (still direct edges; no additional information),
   or a different aggregation criterion.
5. **HRL model prediction error**: if HRL predicts a truly reachable pair as
   UNREACH/ABSTAIN or a truly unreachable pair as reachable, counts differ from
   exact intersection. This breaks outcome equality but is prediction error,
   not additional information/decision content; it can change commits
   (false negative/positive relative to classical set logic). Whether this
   error ever creates an advantage on an independent task is untested.

## 5. Would breaking equivalence be genuine semantic responsibility or encoding difference?

**Source-supported:** all decision content in these selectors is encoded in
the graph edges built by Python from public observations/native behavior. Any
richer relation graph (e.g., NEXUS-128 `build_local_graph`) encodes additional
public constraints (successor/double/add behavior relations) in edges; the HRL
readout then computes reachability over that richer graph. This is still a
reachability computation whose exact answer is determined by the graph; a
classical BFS/dynamic program over the same graph is an exact baseline. So the
change is primarily **representation/encoding**, not evidence that HRL has
semantic understanding beyond the encoding. A genuine semantic responsibility
claim would require showing HRL uses learned generalization/abstraction over
representations in a way not reducible to exact reachability on supplied
edges—not established by current source.

**Hypotheses (not proven):** on larger/incomplete/noisy public evidence graphs
where edge topology is uncertain or learned rather than fully computed, a
neural reachability model might trade exactness for generalization/robustness;
this must be tested against exact BFS and edge ablations, and must not be
manufactured by hiding edges from classical baselines.

## 6. Does the same limitation apply to other HRL call paths?

- **NEXUS-126 `FrontierEvidenceSelector`:** yes, direct edges candidate→goal
  iff goal ∈ evidence_set; exact reachable count = `|evidence_set ∩ universe|`.
  NEXUS-147B-1 evidence-need selection uses this with trivial derived
  addresses; NEXUS-128R1/145B often use its underlying `LocalRelationalSelector`
  graph via clique relations.
- **NEXUS-128 original `build_local_graph`:** potentially different: builds
  relations from public behavior graph (S/doubling/add leaves) over
  anchors∪goals; exact reachability may be multi-hop beyond anchor clique; it
  is still graph-determined, but anchor-intersection equivalence does not
  automatically hold. A separate audit is required before claiming redundancy
  or responsibility for NEXUS-128's original relational arm.
- **NEXUS-145B category selection:** same clique/full-goal pattern as 128R1, so
  same redundancy for category readout; its separate 021R1 loop planner is a
  different operation-selection path.
- **Academy conjunction (`eval_academy_worlds`):** not the same equivalence.
  Candidate→branch only for matching branch output; branch→condition node can
  point to non-goal nodes on mismatch; goals are observed binding nodes; a
  candidate reaches all goals iff output matches and all branch conditions
  equal observed bindings (or wildcard absent). Here reachability is a genuine
  conjunction over graph-encoded branches, not `anchors∩goals` with anchors
  precomputed as matches. It remains deterministic BFS-equivalent, but HRL
  readout is the first decision selector in that code path.
- **NEXUS-021R1 composer (`graph`/`Composer.paths`):** graph encodes host
  contract dependencies; HRL chooses among ready capabilities by predicted
  distance to goal. Not the same anchor-intersection equivalence; host does not
  precompute which ready capability reaches goal, though exact BFS on the
  declared contract graph would. This is another genuine (graph-constrained)
  decision-responsibility path.

## 7. Conclusion (source-supported, no overclaim)

1. For R12 `_candidate_infos` and NEXUS-128R1/145B selector graphs, under the
   inspected graph construction, `reachable_goals = anchors ∩ goals = anchors`
   (anchors ⊆ goals; complete anchor clique); HRL selector contributes no
   additional decision-relevant information beyond upstream anchors/matches.
2. HRL output can still change a commit if the neural model mispredicts a
   reachable pair; this is an approximation-error channel, not evidence that
   HRL resolves information unavailable upstream.
3. The 16 matched-probe compatibility-only equality (preliminary external) and
   R12R1 historical `proposals_count=1` are consistent with this structural
   result; neither is manufactured or re-executed here.
4. Breaking the equivalence requires richer relations/goal universes or
   changed graph construction; in current R12/128R1/145B that would be an
   encoding change, and any advantage over exact BFS remains to be demonstrated.
5. Do not generalize this limitation to all HRL mechanisms: Academy
   conjunction-world verification and 021R1 contract scheduling have different
   graph semantics and are the priority candidates for independent evaluation.
