# NEXUS-105R1 design notes

## Motivation

NEXUS-105 stage A improved reverse-development probes from 13/15 to 14/15 but
did not change exam grounded rate because the realizer had no access to the
actual dialogue history (memory/correction scenes depend on previous turns).
Stage B adds dialogue-history conditioning without enlarging the transformer.

## Architecture

- `Reverse105R1`: same 128x2 transducer as stage A, initialized from the
  selected stage-A checkpoint; adds `history_proj`/`history_norm`.
- `combine_context(flat_source, history)` = plan context + history context,
  both derived from the shared token embeddings; used by the reverse encoder.
- `Contact105`: maintains per-session language history (previous user and
  assistant turns, capped), and passes it to `realize_sequence_history` for
  response realization; history lives on the Contact object, not the model.
- Training mixes normal reverse study, legacy replay and 360 deterministic
  study dialogue examples (assertion -> response -> correction -> ask).

## Limits

This stage conditions expression on dialogue history; richer persistent lexical
concept memory and a larger independent human-authored exam remain later work.
Promotion remains `NONE`.
