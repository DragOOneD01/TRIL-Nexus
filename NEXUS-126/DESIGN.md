# NEXUS-126 design — Structural Competency Utility with HRL Frontier

## Constraint

NEXUS-125 selected among valid intermediate procedures by computing a Python
utility key and encoding its total order as graph path lengths. That made the
selection effectively precomputed by Python. NEXUS-126 removes that host
ranking/encoding from the decision path.

## Decision architecture

1. **Evidence computation (Python harness + VM):** for each valid candidate
   `h`, enumerate bounded expressions over seed library + `h` up to
   `SPACE_MAX_SIZE = 4`, evaluate on public probes `0..4`, and record:
   - B evidence: behavior signatures newly accessible vs seed library;
   - C evidence: behavior signatures whose minimal expression size shrinks;
   - D evidence: tagged union `{('B', b)} ∪ {('C', b)}`.
   Enumeration cost (`expressions`, `probe_evaluations`, `vm_steps`, `seconds`)
   is reported and shared by arms.
2. **HRL Frontier reachability:** frozen `FrozenFrontierEngine` (R7/R006)
   receives graphs of root → candidates/evidence-goals plus candidate → evidence
   edges. Python does not sort candidates or encode rank as path lengths. HRL
   predicts reachability for every candidate/evidence pair across batches ≤ 16
   graph nodes.
3. **Readout:** candidate with maximum number of HRL-predicted reachable
   evidence items is selected. Ties yield `HRL_TIE`; zero reachable evidence
   yields `HRL_NO_REACHABLE_CANDIDATE`; no Python fallback commits anything.
4. **Verification:** for selected `h`, commit in isolated library, retry target,
   ablate without `h`, evaluate fresh transfer suite, reload persistence.

## Arms

- B: maximize HRL reachability over newly accessible behavior evidence;
- C: maximize HRL reachability over size-reducing behavior evidence;
- D: maximize HRL reachability over tagged union of B and C evidence.

NEXUS-125 arm A remains a frozen historical baseline (not rerun because its
old graph encoded Python ranking).

## Transfer independence

Fresh transfer tasks in `tasks126.py`:
`ten_x_plus_one`, `twelve_x_plus_one`, `twelve_x_plus_two`. They are never
visible to structural evidence enumeration or HRL selection.

## Limits

- Python still implements the harness, VM, evidence enumeration and fixed
  readout aggregation; what is removed is Python candidate ranking and
  path-length answer encoding.
- Evidence graphs carry direct candidate→evidence edges; HRL validates
  predicted reachability, not learned utility semantics.
- Structural space max size 4 is a bounded proxy; transfer remains the
  independent outcome measure.
- Synthetic affine domain, frozen HRL, no new parameters, no external LLM;
  promotion remains `NONE`.
