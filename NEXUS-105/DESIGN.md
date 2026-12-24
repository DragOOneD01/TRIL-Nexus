# NEXUS-105 design notes

## Scope

Stage A of the grounded language faculty: implement a shared conceptual plan
interface inside reverse realization without enlarging the transformer.

## Architecture

- **Frozen forward parser**: NEXUS-100R1 factorized top-k parser, read-only.
- **Reverse105**: same 128x2 TransducerR9 as 100R1, copied from the frozen
  parser's `net` and token rows; adds `plan_proj`/`plan_norm`, a learned
  plan-context encoder that maps the mean token embedding of the formal frame
  sequence into the academy-width context used by the encoder. This replaces
  the previous zero reverse context with a grounded semantic-plan state.
- **Hybrid105**: exposes the frozen parser for understanding and the
  plan-context realizer for expression; calibration and top-k stay frozen.
- **Expanded response corpus**: corpus105 adds study-only multi-claim and
  contact+claim phrasings built from authored vocabulary/status forms.

## Not yet included

Dialogue-history conditioning, a persistent lexical/concept memory written by
interaction, and a larger independent human-authored exam are later stages; they
need dedicated data and are not faked here. Promotion remains `NONE`.
