# NEXUS-143 design — role-aware progressive differentiation

## Motivation

NEXUS-142R2 showed cumulative evidence can confirm and retract action-effect
hypotheses on direct-frozen, but action surfaces `gets`/`receives` and
`loses`/`eats` share identical native quantity semantics, so quantity evidence
alone can never resolve a unique action surface. NEXUS-143 extends the same
progressive cumulative-evidence protocol to attribute and item roles where the
frozen model's native semantics are distinguishable, and keeps an action stream
as the representational-ceiling control.

## Role hypothesis spaces (frozen lexicons)

- attributes (4): `blue`, `green`, `red`, `yellow` (from frozen NEXUS-136R1 corpus)
- items (6): `apples`, `bags`, `boxes`, `cups`, `pears`, `pens`
- actions (4): `eats`, `gets`, `loses`, `receives`
All spaces are explicit and bounded; enumeration is external Python capability
code; native model parses substituted utterances and native VM verifies.

## Streams and expected stages

`zorb` attribute:
- stage0: no evidence -> `underdetermined`, all 4 colors;
- stage1: world blue=5, green=5, red=3, yellow=1 observed 5 -> `partial`
  `{blue,green}`;
- stage2: world blue=6, green=2 observed 6 -> `resolved_unique` `{blue}`;
- stage3: world blue=2, green=7 observed 7 -> no candidate explains all
  cumulative evidence -> `inconsistent`, `retracted=True`, no commit.

`quill` item:
- stage0: all 6 items underdetermined;
- stage1: blue boxes=5, cups=5, others lower observed 5 -> `partial`
  `{boxes,cups}`;
- stage2: blue cups=6, boxes=2 observed 6 -> `resolved_unique` `{cups}`;
- stage3: blue cups=4 observed 4 -> confirmed `{cups}` retained.

`blims` action:
- stage0: all 4 actions underdetermined;
- stage1: 5 + 3 -> 8 -> `effect_resolved` `add` `{gets,receives}`;
- stage2: 7 + 2 -> 9 -> confirmed;
- stage3: 9 + 3 -> observed 6 -> `inconsistent`, retracted; no forced switch.

Recency-only controls use only the last contradictory observation: `zorb`
resolves `green`, `blims` resolves `sub` `{eats,loses}` — contrasting with
cumulative refusal.

## Query evaluation

`zorb` query "how many zorb pears..." on world blue=4, green=2, red=1, yellow=1:
- stage1 partial `{blue,green}` -> answers [4,2] diverge -> no commitment;
- stage2 unique `{blue}` -> consensus 4 correct;
- final journal (zorb retracted) -> no commitment.

`quill` query "how many blue quill..." on world boxes=3, cups=7, others=1:
- stage1 partial `{boxes,cups}` -> [3,7] diverge -> no commitment;
- stage2/ final unique `{cups}` -> 7 correct; cold reload same.

## Attribution honesty

NEXUS-143 does not add a native hypothesis generator. External Python code
enumerates and updates hypotheses; frozen direct-frozen parses substituted
utterances; native VM/Frontier executes/verifies; no HRL contract planner arm
is run in this version. Role/attribution audit is recorded in Step A and the
report; `promotion = NONE`.
