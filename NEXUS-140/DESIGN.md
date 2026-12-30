# NEXUS-140 design

NEXUS-139R1 showed bounded contextual alias binding and alias-library reuse
work on `direct-frozen` (Step B 12/12 after binding/reload; Step C chain 5/5
with library and composition 8/8 after reload). NEXUS-140 probes the limits of
that result without retraining.

## Step A

Reuses `NEXUS-139/inventory139.py` read-only through `inventory140.py`; writes
a NEXUS-140-labelled inventory report. Verifies all 16 NEXUS-136R4 checkpoint
sidecars.

## Step B — harder contextual binding

`binding140.py` extracts local definition entries anchored to `means`/`mean`:
`<surface> means <target>` and detects immediate `or`/`and` alternatives.
This makes binding robust to distractor words after a sentence boundary.

- **Noisy definitions (8)**: base surfaces (`navy`, `emerald`, `crimson`,
  `saffron`, `pouches`, `bundles`, `tubs`, `tomes`) with extra known color/object
  words as distractors.
- **Multi-definition contexts (4 contexts, 8 surfaces)**: two definitions in
  one context; acquisition selects the entry whose surface appears in the
  calibration query.
- **Fail-closed negatives (7)**: ambiguous alternatives, unknown target,
  self-reference, missing surface and conflicting redefinition of an already
  bound surface. Expected statuses are recorded; no negative may create a
  binding or modify the library.
- **Held-out reuse**: one held-out query per base surface (16), baseline vs
  bound, then cold reload.
- **Conflict rule**: if a new definition proposes a different target for an
  existing badge, return `conflict` and keep the existing alias unchanged.

## Step C — deeper chains and larger library

- The Step B library (16 aliases) feeds 16 chain definitions (`azure` ->
  `cobalt`-like chains through `navy`, `azure`, `cerulean`, etc.), producing a
  32-entry alias library with depth up to 3.
- Baseline without library: both surface and target are OOV to the model for
  chain definitions, expected unresolved.
- 12 held-out compositional queries combine deep-chain aliases and base
  aliases; scored with no bindings (baseline), with the final library before
  reload, and after cold reload.

This remains a bounded lexical alias/library test; it is not DreamCoder-scale
program synthesis or autonomous concept induction. No training, no external
LLM, no internet; expected answers are evaluator-only; `promotion = NONE`.
