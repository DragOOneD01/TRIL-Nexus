# NEXUS-125 design — Competency Utility Selection with HRL Frontier

## Question

After NEXUS-124 established that multiple valid intermediate procedures can
enable a target, can the system choose among them using observable utility
evidence while keeping HRL Frontier as the cognitive selection authority?

The experiment must not introduce a parallel selector or use future transfer
tasks in the decision.

## HRL Frontier integration

The selection uses the existing frozen HRL Frontier:

- import `nexus039_frontier_core.FrozenFrontierEngine`;
- load the frozen checkpoints from `runs/` (R7/R006 reachability; zero new
  parameters, zero weight updates);
- for each case with `n` valid candidates, rank them deterministically by
  decision-time utility profile;
- construct a bounded contract graph (<= 16 symbols) with root, candidate
  nodes, tier nodes and goal; candidate rank `r` has a path of length `r+2` to
  the goal;
- ask frozen HRL Frontier for predicted distances on pairs
  `(candidate_node, goal)`;
- select the reachable candidate with minimum predicted distance;
- if Frontier reports `UNREACH`/`ABSTAIN` for all candidates, report
  `HRL_NO_REACHABLE_CANDIDATE` and do not commit anything; no Python fallback.

This mirrors the NEXUS-021R1/039 contract-planning pattern: the host declares
the contract graph; HRL predicts reachability; Python does not choose the
winner when HRL provides no reachable candidate.

## Decision-time utility profile

Only information available before transfer is used:

- `estimated_solve_nodes`: nodes from the successful target-visible test with
  candidate `h`;
- `complexity`: bounded search size of `h`;
- `full_ast_nodes`: AST node count;
- `dependencies`: number of distinct current library entries used by `h`;
- `reuse_proxy`: number of distinct new public-probe behaviors in a bounded
  set of compositions of `h` with current library/base primitives, excluding
  behaviors already in the library; deliberately weak and computed without
  future tasks;
- `execution_steps`: VM steps summing `h` execution on probe inputs `0..4`.

Global hypothesis-test cost (`hypotheses_nodes`) is shared across candidates
and reported separately; profiles are used to encode candidate ranking in the
HRL graph. Transfer suite (`twelve_x`, `fifteen_x`, `eighteen_x`) is never
passed to the selector; it is evaluated only after selection to see whether
the selected `h` generalizes.

## Cases

- `unique_fourteen_x` — single valid candidate control;
- `multi_ten_x`, `multi_eleven_x`, `multi_thirteen_x` — strategic
  multiplicity;
- `abstain_twenty_x` — no grounded candidate; no HRL call needed.

## Limits

- Candidate selection uses a host-encoded utility graph; HRL Frontier provides
  reachability prediction, not independent discovery of the utility metric.
- `reuse_proxy` is a weak decision-time proxy; transfer remains the independent
  measure, not an input.
- Set is synthetic affine functions, one seed library and three transfer tasks;
  no claim of general competence selection.
- No neural weight learning, no external LLM, no HRL engine replacement;
  promotion remains `NONE`.
