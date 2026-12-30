# NEXUS-134 design — real HRL Frontier handoff

## Question

NEXUS-133 showed parser transfer failures: unseen lexemes (15/60 relation
exact), brittle argument binding on paraphrases, forced commitments on
ambiguity/multi-relation, and dependence on the structural mask.  NEXUS-134
tests the authority boundary: with the frozen NEXUS-132 language model as an
advisory hypothesis source, can real HRL Frontier still access independently
grounded evidence, preserve the raw utterance, avoid wrong unconditional
commitments and preserve world state?

## Separation of authority

- HRL Frontier / native runtime is the authority.
- NEXUS-132 parser is advisory; its frame is stored in a separate trace and is
  never passed as `independent` evidence.
- The explicit narrow bridge maps only:
  - `intent=@ask_count`, `relation=@ownership`, `polarity=@positive`,
  - bound `owner` and `item`
  to a read-only native objective `{'op': 'current', 'owner': owner,
  'item': item}`.  All other frames remain unmapped.  The bridge is an
  interface schema, not a phrase-to-answer lookup.
- Each probe has an authored world and an independent native objective derived
  from that world, supplied directly to the real runtime.  The probe's
  `expected_answer` is an evaluation oracle, not inference input.

## Real native execution

Reuses `study091r4.setup` / NEXUS-090R3 real runtime and NEXUS-090R1
access/recovery core.  No mocked Frontier calls.

- Handoff probes call `core.interpret(..., collector=..., independent=...)` and
  inspect actual `request_access`, `snapshot`, native `try_native`/`run_plan`
  status and answer, raw utterance supplied to access, and world state.
- 11 NEXUS-090R1 permanent access regressions run via
  `release.run_architecture(...)`; this is the permanent cognitive access gate.
- Existing native retention runs via the frozen NEXUS-090 retention procedure
  and is compared with the validated counts:
  inventory 48/48, relation 32/32, conversation 28/28, math 5/5,
  transformations 43/43.

## Accounting

Separately reported:

- access path availability and controller calls;
- raw utterance preserved;
- independent objective preserved;
- native snapshot execution and answer;
- world unchanged;
- wrong unconditional commitments (must be zero);
- safe abstentions / unconditional readings;
- advisory bridge versus independent evidence agreement;
- native access regression pass/fail;
- retention counts;
- historical core and language checkpoint integrity.

A successful native snapshot answer is evidence access, not semantic
certification of the original utterance.  Human semantic audit remains
pending; `promotion` remains `NONE`.

## Limits

- Diagnostic integration only; no language retraining.
- The narrow ownership bridge is intentionally limited; other contract-v3
  fine relations are not silently collapsed into native operations.
- The native access gate uses the existing frozen NEXUS-090R3 runtime and
  NEXUS-090R1 core; no new cognitive authority or hidden solver is added.
