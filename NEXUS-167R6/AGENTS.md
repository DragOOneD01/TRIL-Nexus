# NEXUS-167R6

Stage-W word-concept learner built on the frozen Stage-L parent
`NEXUS-167R5R4/runs/orthographic-exams-r4-v1` (status
`STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED`). Root TRIL-Nexus instructions apply;
all earlier versions/runs/checkpoints/journals are read-only; no earlier
file was edited.

- **Mandatory comparison (owner requirement)**: TRIL WITH the Stage-L memory
  and competences (`with_stage_l`) vs TRIL WITHOUT them (`without_stage_l`)
  under equivalent exposures, words, concepts, stream order and evaluation.
- **with_stage_l** reuses the frozen Stage-L learned letter-form associations
  (`letter-associations.json` loaded read-only), `PositionBinder` positional
  sequence binding and concept-sequence verify/repair/abstention. Word forms
  become ordered letter-concept sequences; case variants resolve through the
  learned Stage-L associations (not built-in casefolding); unique
  single-substitution repairs are accepted and ambiguous/insufficient forms
  abstain.
- **without_stage_l** uses the same `WordConceptMemory` algorithm with
  raw-string salted-SHA-256 identity only: no letter concepts, no position
  binding, no orthographic repair.
- **Stage-W blocks** (`exams167r6.py`, public inputs separated from sealed
  gold; runtime receives only public queries/teaching/journals):
  - W1 recall exact + unseen/insufficient abstention; conflict probe both
    arms fail-closed;
  - W2 surface-variant transfer (case variants never taught);
  - W3 unique single-substitution repair + ambiguous/insufficient/non-letter
    abstention;
  - W4 exposure-efficiency learning curve: 4 variants per word, identical
    stream order for both arms, exposures-to-criterion and accuracy at a
    fixed 1-exposure-per-word budget.
- **Proposed Stage-W floors** (`STAGE_W_FLOORS`): W1 recall `0.99`,
  unseen abstention `0.95`, W2 variant transfer `0.95`, W2 gain vs without
  `>=0.50`, W3 repair `0.90`, W3 abstention `0.90`, W4 query `0.95`,
  W4 fixed-budget accuracy `0.95`, W4 fixed-budget gain `>=0.50`,
  W4 exposure-reduction ratio `>=2.0`; false-accept `<=0.05`. Causal ablation
  gates: removing uppercase Stage-L associations must drop W2 transfer by
  `>=0.50`; disabling repair must drop W3 repair by `>=0.50`.
- **Causal ablations**: `no_uppercase_associations` and `no_repair` both run on
  the same public inputs/gold; without_stage_l is the raw-string control.
- **Cold reload**: child processes for both arms load only public exam inputs
  + word journals (+ frozen Stage-L associations for with arm); no gold is
  passed; predictions/metrics must equal hot.
- Real word forms come from the licensed ASDiv/MAWPS train word-type split
  (`--license-ack`); concepts are opaque unique integers taught only by
  exposure; no raw question text is stored; journals store concept-ID
  sequences / salted hashes only.
- Strictly **Stage W only: no Stage P/C**; no external adapter; no neural
  encoder/training; no LLM/network; historical lineage/core/checkpoints/
  native-access/retention checked read-only; Stage-L artifacts verified
  unchanged; `promotion=NONE`; `capability_result=PARTIAL` only when Stage-W
  mastery/comparison gates pass else `FAIL`; protocol gates separate.
