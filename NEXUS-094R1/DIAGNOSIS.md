# NEXUS-094R1 diagnosis and training correction

## Why NEXUS-015 mathematics looked immediate

The comparison is not "NEXUS-015 trained a neural translator faster". The local
015 artifacts show a different learning mechanism:

- `runs/NEXUS-015-MATH-BASELINE/summary.json`: `stage=NEXUS-015-MATH-BASELINE`,
  `status=BASELINE_COMPLETE`, `weight_updates=0`, `new_parameters=0`.
- `runs/NEXUS-015C-PROCEDURAL-LEARNING/summary.json`:
  `status=PROCEDURAL_LEARNING_NOT_DEMONSTRATED`.
- `runs/NEXUS-015D-PROCEDURAL-ACQUISITION/summary.json`:
  `status=SYSTEM_PROCEDURAL_ACQUISITION_PASS`, `weight_updates=0`,
  `new_parameters=0`; the limits explicitly say the learning persists in
  external procedural memory, not in new neural weights, and uses HLR/verifier
  plus finite candidate procedures over public demonstrations.

So 015 did not perform gradient descent on a language transducer. It acquired
verified procedures/evidence with zero weight updates. NEXUS-094 is a neural
bidirectional pointer translator trained with AdamW; its failure must be
diagnosed in its own optimization/data/objective/selection pipeline.

## What failed in NEXUS-094 owner-run-v2

Evidence from `NEXUS-094/runs/owner-run-v2`:

- Selected checkpoint: step 1024, calibration threshold
  `0.6054500639438629`.
- Development calibration at step 1024: 3 correct commits out of 72 rows,
  69 abstentions, 0 false positives. Raw greedy was 25/72, selected candidates
  were correct on 34/72, but only 3 were committed. The integrated exam
  therefore had `general_grounded_rate=0.0`.
- Step 2048 had better raw development progress (forward 24/66, reverse 11/15,
  replay 16/16) than step 1024 (forward 25/66, reverse 5/15, replay 14/16), but
  was not selected because the selection rank put a clean calibration policy
  ahead of raw semantic progress. At step 2048 calibration committed 10 correct
  readings with 4 false positives; its `clean` component was 0, while step 1024
  had `clean=1` from only 3 commits.
- Training used one example per update. `study.json` has 589 rows in 20
  families, and `family_names[step % len(family_names)]` gives each family only
  about 102 updates in 2048 steps. Families with 96 assertion/correction rows and
  192 response rows therefore saw many examples rarely or never; each update
  also consumed 30% of its gradient on one legacy replay example.
- Diagnostics show high-variance single-example gradients: for example reverse
  loss 7.09 with gradient norm 9.63 at step 128, reverse loss 5.54 with norm
  9.69 at step 480, while other sampled steps were near 0.001-0.03. The model
  was reset to fresh AdamW moments at lr 7e-4 after vocabulary expansion.
- `language094.expanded()` gave every new study word a randomly initialized
  word/output row. The reverse objective had to learn many new grammar/status
  rows from a few dozen updates per family.
- `train094.calibrate` preferred clean committing thresholds, but its fallback
  when no clean threshold existed chose the least harmful committing threshold
  (which still committed false positives). This is inconsistent with the
  zero-semantic-false-positive protocol.

## What NEXUS-094R1 changes

1. **Balanced multi-example updates**: 8 study examples per optimizer step,
   cycling through all 20 families deterministically and using shuffled full
   cycles per family. In 2048 steps every family receives about 819 exposures
   instead of about 102, and every example in a family is visited in each cycle.
2. **Batched forward/reverse supervision**: one padded encoder-decoder pass for
   8 forward + 8 reverse pairs, with per-example pointer-marginal NLL so long
   claim sequences do not dominate short social examples. Loss weights remain
   forward/reverse heavy: `0.35 forward + 0.35 reverse + 0.30 replay`.
3. **More stable optimization**: fresh AdamW at lr `3e-4` with 64-step linear
   warmup and gradient clipping at 1.0, instead of lr `7e-4` single-example
   spikes.
4. **Two replay examples per update** with a persistent replay context cache, so
   historical inventory retention receives the same 30% loss share with less
   variance and less repeated Academy encoding.
5. **Vocabulary expansion includes every study token**: `expanded` no longer
   excludes legacy literal words from the study vocabulary, avoiding a latent
   uncopyable-token conflict for new study rows.
6. **Raw development selection**: checkpoints are ranked first by
   `forward + reverse + replay_exact`, then forward, reverse, replay, and only
   then calibration utility. Calibration no longer selects an underfit checkpoint
   with 3 commits over a better raw model.
7. **Strict zero-false-positive calibration**: if no threshold on development
   commits at least one correct reading with zero false positives, the policy
   abstains everywhere (`threshold=-1.0`) rather than knowingly committing a
   false positive. This is honest and matches the exam's zero-false-positive
   gate.
8. **Broader authored study**: additional paraphrases for social acts,
   contrastive forms, composed acts, assertions, corrections, factual questions,
   competency claims and claim sequences. Development, reverse-development and
   sealed examination rows are unchanged from NEXUS-094.

## Scope and limits

- Parent remains NEXUS-093 owner-run step 2048, not the failed NEXUS-094
  checkpoint. Historical 093/094 files are pinned read-only.
- No external LLM, runtime teacher, phrase-to-answer table or new dependency.
- The study expansion is authored offline and the split overlap check still
  fails closed. The sealed examination is not read during optimization.
- A better raw model does not guarantee the exam gates; if realization,
  calibration or unseen paraphrase generalization still fails, the run reports
  FAIL honestly. Promotion remains NONE.
