# NEXUS-144B design — bounded autonomous-hypothesis loop

Based on NEXUS-144A inventory. Read-only over frozen model/checkpoints/core; no
training, no external LLM, no internet; `promotion = NONE`.

## Bounded loop (step flow)

```text
unknown structured observation (world + query/utterance + observed result)
  -> retrieve candidate concepts from public observation worlds
  -> propose bounded role hypotheses
  -> frozen direct-frozen model + native VM verify candidate hypotheses
  -> frozen HRL contract planner schedules operations
  -> frozen HRL Frontier candidate-local reachability selects/reconciles
  -> acquire / revise / retract / abstain
  -> isolated persistent journal -> cold reload
```

## Evidence streams (`probes144b.py`)

- `vora` attribute (no explicit definition):
  - obs0 world blue=5, green=5, red=2 observed 5 -> retrieved candidates
    `blue,green,red`; HRL full-goal set `{blue,green}` (partial);
  - obs1 blue=6, green=2, red=1 observed 6 -> cumulative full-goal `{blue}`
    (`resolved_unique`);
  - obs2 blue=2, green=7, red=1 observed 7 -> no candidate full-goal ->
    `inconsistent`, `retracted=True`;
- `shen` item:
  - obs0 boxes=5, cups=5, apples=2 observed 5 -> `{boxes,cups}` partial;
  - obs1 boxes=2, cups=6, apples=1 observed 6 -> cumulative `{cups}` unique;
  - obs2 boxes=1, cups=4, apples=1 observed 4 -> confirmed `{cups}` retained.
- Candidate retrieval: attribute/item values present in public observation
  `init` facts (observed worlds), not enumerated predefined role lexicon.
- Verification: NEXUS-143 `evaluate_candidate` uses frozen model + native VM.
- Selection: NEXUS-128 `LocalRelationalSelector` over frozen
  `FrozenFrontierEngine`; candidate anchors = matched observation IDs; goals =
  all observation IDs; relations = behavior-consistency links among matched
  observations; full-goal candidates retained non-exclusively; ties retained;
  no Python ranking/fallback.
- Planner: `nexus021r1.graph` + composer paths schedule the loop catalog
  `retrieve_candidates -> propose_hypotheses -> verify_native ->
  select_reconcile`; controller calls recorded.
- Evidence queries: retracted `vora` -> `no_commitment`; retained `shen` ->
  correct 7.

## Persistent lexical memory (`probes144b.py` / harness)

- Seed explicit definitions acquired via NEXUS-140 `acquire_binding`:
  `zeph means blue.`, `lorp means cups.`, `frin means gets.`
- Isolated `memory-bindings.json` journal stores aliases/provenance/calibration;
  no held-out answers.
- Fresh probes:
  - `mem-zeph`: `how many zeph pears does aster have?` -> 4;
  - `mem-lorp`: `how many blue lorp does aster have?` -> 6;
  - `mem-frin`: `aster frin 3 red apples.` -> 8.
- Evaluation before and after fresh-process cold reload via NEXUS-139
  `expand_text` + frozen model/native VM.

## Attribution honesty

- Retrieval/proposal/verify/reconcile capability code remains external Python
  harness (transparent); frozen HRL contract planner schedules operations and
  frozen HRL Frontier mediates selection; native VM verifies.
- No claim of native core hypothesis generation or of superiority over
  external selection yet; graph construction still harness-provided.
- Evidence is structured observations; natural-conversation extraction remains
  a separate gap.
- All overview/acceptance gates: stage expectations, planner/Frontier calls >0,
  evidence queries, memory acquisition 3/3, memory probes before/after 3/3,
  cold reload fresh PID, 16 checkpoint sidecars, core unchanged, 11 access
  regressions, retention, journal no answer keys; `promotion = NONE`.
