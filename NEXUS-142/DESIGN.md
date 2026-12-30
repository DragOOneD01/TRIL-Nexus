# NEXUS-142 design — progressive differentiation and attribution

## Starting point and audits

NEXUS-141 induced action effect classes (`add`/`sub`) from consequences but
used single-shot structured evidence and an external Python candidate loop.
Before coding, Step A records:
- represented native action concepts: `current`, `initial`, `add`, `sub`;
  transitive surfaces `gets`, `receives`, `loses`, `eats`;
- no represented commercial payment/buying/finding concept; NEXUS-132 relation
  contract is separate/read-only and not integrated into direct-frozen;
- NEXUS-141 attribution: candidate enumeration is external Python
  (`induce141.py`), while native model parses substituted utterances and
  native VM executes/verifies via `core.try_native`; no HRL composer used for
  hypothesis selection;
- HRL contract planner available (`nexus021r1.graph` +
  `core.engine.core.composer.paths`), used in NEXUS-142 only to schedule
  capability operations;
- observations remain structured independent evidence; no conversation
  extraction.

## Progressive evidence streams (`probes142.py`)

`maves`:
- stage 0: no observations -> `underdetermined`, all 4 surfaces retained;
- stage 1: 5 + maves 3 -> 8 -> `effect_resolved`, `{gets,receives}` `add`;
- stage 2: second increase observation (7 -> 10 with qty 2) -> confirmed; note
  no lexical narrowing from 2 to 1 is possible because `gets`/`receives` have
  identical native quantity semantics;
- stage 3: contradicting decrease observation (9 -> 6 with qty 3) -> cumulative
  evidence `inconsistent`, committed False, `retracted=True`; no forced switch.

`vorns`:
- three consistent decrease observations -> `{eats,loses}` `sub` at all stages.

`zaps`:
- single inconsistent observation -> `inconsistent`, no commitment.

Recency-only control: stage-3 maves latest observation alone produces
`effect_resolved` `sub` `{eats,loses}`; contrasted with cumulative refusal.

## Attribution arms (`progressive142.py`)

Both arms use the same three external capability implementations:
1. `probe_candidates`: enumerate bounded action surfaces and evaluate each
   substituted action utterance via frozen model + native trial against every
   observation;
2. `reconcile_hypotheses`: aggregate candidates, compute compatible surfaces/
   effects/status/retraction vs previous stage;
3. `finalize_stage`: `committed = effect_resolved` and retain retraction flag.

- `external` arm executes them directly in Python; `controller_calls = 0`.
- `hrl_planned` arm builds a contract graph (`CATALOG`) and calls frozen
  `nexus021r1.graph` + native composer paths to select the next ready operation;
  events and controller calls are recorded; results must equal external arm.
- In both arms hypothesis enumeration/update is external Python; native core
  role is contract planning (HRL arm) + native model/VM execution/verification.
  The report states `native_hrl_did_hypothesis_enumeration = False`; no core
  competence acquisition claim is made.

## Query evaluation

- Baseline: no induced hypotheses.
- Provisional: stage-2 `maves` + final `vorns` journals; `q-maves-provisional`
  expected correct (answer 10).
- Final journal: only `vorns` (maves retracted absent); maves query must be
  `no_commitment`, vorns three queries correct.
- Cold reload: fresh child process loads only final journal; same expected
  behavior.

## Guardrails

Read-only direct-frozen NEXUS-136R4 step-2048; no training, no external LLM,
no internet; all 16 checkpoint sidecars, `core.unchanged()`, 11 NEXUS-090R1
access regressions and native retention checked; expected answers evaluator-
only and absent from journal; `promotion = NONE`; human audit pending.
