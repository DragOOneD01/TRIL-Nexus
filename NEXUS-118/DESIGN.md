# NEXUS-118 design — dynamic entity binding with OOV predicate preservation

## Problem

The external Phase-3 evaluation confirmed that `encode_parse115` masks only the
fixed study `model.entity_words` lexicon. An unseen entity keeps its raw shape
and character n-grams, which the frozen role/constraint pointer heads were not
trained to select. At the same time, NEXUS-115 intentionally preserves OOV
predicate shape/character n-grams so unseen verbs such as `retain`/`enclose`
remain parseable. A blanket closed-class mask that masks every non-function
word would regress that capability.

## Frozen baseline

- NEXUS-115 `runs/predicate-v1/parse-step-0512.pt`
- NEXUS-116R1 `runs/composed-v1/composed-step-0256.pt`

Both checkpoints are verified against their sidecar SHA-256 before loading and
again after evaluation. No native core weights or historical files are changed.

## Variants

### A. `original`
Stock `Factor115.parse_factors` / `encode_parse115` using the checkpoint's
fixed `model.entity_words`.

### B. `closed_class_known_verbs`
Function words derived from `corpus113.TEMPLATES113` plus known verbs from
`corpus109r1.VERBS`; every other open-class token is normalized to `@ent`.
This reproduces the Phase-3 style diagnostic and exposes the OOV predicate
tradeoff on unseen inflection/OOV verb probes.

### C. `hybrid_structural`
Dynamic masking based on the frozen Semantic Contract v2 surface grammar:

- derive function words from template literals (no lexical equivalences);
- if there is exactly one numeric quantity token, protect the token immediately
  before it when it is not a function word (this is the predicate position in
  `owner verb qty item`, `the owner verb qty item`, `which type verb qty item`,
  and negation forms);
- if there is no numeric token (the `how many ... does ... verb?` templates),
  protect the final non-function lexical token;
- normalize all other open-class tokens (arguments/constraints/entities) to
  `@ent`, preserving the raw token list for the existing position pointers.

This is an explicit structural mask proposer, not a semantic solver: the frozen
model still predicts all factors, roles and constraints. The raw utterance is
always preserved.

## Probes (`probes118.py`)

All probes have frozen gold semantic frames; gold is never passed to mask
proposal or parsing.

- `seen_retention`: 13 study-lexicon cases across the templates;
- `unseen_entities`: 15 cases using disjoint development/exam names, items,
  types, colors and the held-out `there_in` negative combination;
- `unseen_entities_oov_predicates`: 8 cases combining unseen entities with
  `retain`/`enclose`;
- `unseen_inflection_seen_entities`: 7 cases with `keeps`/`stores`/`houses`
  and related forms;
- `oov_predicates_seen_entities`: 8 existing NEXUS-115 open-lexeme probes.

## Diagnostic gates

The report reports per-checkpoint diagnostic booleans for:
historical core unchanged, checkpoint unchanged, hybrid seen retention,
hybrid unseen entities, hybrid unseen-entity + OOV predicate cases, hybrid
unseen inflection, and hybrid OOV-predicate retention not worse than original.
These are diagnostic only; promotion remains `NONE`.
