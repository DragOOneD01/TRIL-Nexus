# NEXUS-117R2 design — curriculum fix + decomposed faithful realization

## Parent and reuse

- **Parent experiment:** NEXUS-117R1 (`hierarchy-v1`, status `DIAGNOSTIC`,
  `promotion: NONE`).
- **Data and splits:** same deterministic NEXUS-117R1 category-balanced corpus
  (377 study / 120 development / 120 exam, 108 polarity pairs, same held-out
  combination). `lessons117r2.prepare` writes a fresh seal and verifies
  category coverage, held-out placement, pair structure, disjoint surfaces and
  study-vocabulary coverage.
- **Model:** NEXUS-117R1 `Factor117` category heads and category-aware
  `semantic_key`, wrapped as `Factor117R2`; no parameter count or architecture
  change.
- **Realizer:** NEXUS-116R1 decomposed faithful realizer, adapted only to the
  category-aware `Factor117R2` semantic key/context: positive-normalized base
  realizer + learned polarity edit.
- **Frozen core:** `study091r4.setup`; `core.unchanged()` remains a gate.

## Rationale from NEXUS-117R1

NEXUS-117R1 produced a mixed diagnostic result:

- curriculum improved type/item category accuracy, seen parse, greedy
  realization and unseen inflection;
- direct achieved novel held-out parse (6/6) while curriculum scored 0/6
  because it misclassified held-out negative `there_in` as `there_with`;
- both arms failed faithful realization (65.0% / 60.8%) and novel faithful
  realization (0/6).

The R1 curriculum stage 1 omitted positive `there_in` rows and spent only one
third of the budget on full study. The R1 model also did not reuse the
NEXUS-116R1 decomposed realizer that was designed for faithful negative
realization. R2 addresses both points while keeping both arms matched.

## Changes

### Curriculum (`train117r2.py`)

For 256 updates:

- **curriculum:**
  - steps 1–64: all positive study rows (identity/category grounding,
    including positive `there_in`);
  - steps 65–128: all `@which_entity` rows (subtype contrast);
  - steps 129–256: full study.
- **direct:** full study from step 1.
- Both arms use the same parse stage, composed realization stage, optimizer
  settings, seed, beam width and sealed splits.

### Training stages

1. **Parse stage:** same `Factor117R2` parse training with factor contrastive,
   pair invariance and category contrastive losses; selection uses parse
   metrics with category accuracy.
2. **Composed realization stage:** starts from the selected parse checkpoint
   and reuses NEXUS-116R1's loss composition (parse replay + positive base
   sequence loss + polarity edit sequence loss + standard reverse
   regularization + contrastive/invariance/category terms). Selection uses
   `greedy_evaluate` with category-aware semantic key and faithful metric.

### Cold examination (`exam117r2.py`)

- Separate child process, same custody check and sealed exam.
- Reports parse/category metrics plus composed realization variants:
  `greedy`, `beam_top_reverse`, `beam_verified`, `beam_faithful`,
  `beam_oracle`; contract probes use composed candidates; open-lexeme probes
  remain unchanged.
- Promotion is always `NONE`; synthetic diagnostic results are not general
  language competence.

## Acceptance and rejection

The diagnostic gates remain the NEXUS-117R1/NEXUS-115 scale:
parse exact >= 0.80, novel parse >= 0.70, unseen inflection parse >= 0.70,
constraints/arguments >= 0.80, type/item category >= 0.80, greedy and faithful
realization >= 0.80, novel faithful realization >= 0.70, contract distinctness
and fidelity complete, and `historical_unchanged`. Even all true yields only
`DIAGNOSTIC` and `promotion NONE` pending independent human audit.

If the run fails, produces malformed checkpoints, or fails any gate, the result
is reported honestly and no artifact is promoted. The sealed exam is never
tuned against.
