# NEXUS-151

Slot-program model + broad independent natural-language math curriculum.
Root TRIL-Nexus instructions apply; all earlier versions/runs read-only.

- New versioned modules: `quantities151.py` (transparent quantity extraction:
  integer/decimal digits, number words zero..twenty; slot program q0..q11
  prefix representation; literal-to-slot conversion for prior independent
  curricula; selfcheck), `slot_runtime151.py` (slot verification: covered
  structure, slot range, >=2 distinct slots, fraction invariants; exact
  stepwise execution with rollback/native agreement; ranked candidate
  recovery; active failure diagnosis; selfcheck), `nlsynth151.py` (broad
  independent synthetic natural-language curriculum across totals,
  differences, equal groups, sharing, fractions, rates, comparisons,
  multi-step chains, two-group totals; varied owners/items, numbers to large
  values, optional irrelevant-number distractors; train 1200/dev 140/fresh
  probe 120; no GSM8K data), `slotmodel151.py` (new isolated char-encoder /
  slot-program-decoder model trained from scratch on converted prior
  independent curricula + nlsynth train; beam runtime with slot verification,
  planner/recovery, calibrated confidence threshold).
- Judgment on char encoder: kept as input encoder (useful for arbitrary
  lexical/number forms) but literal digit-copy output replaced by slot
  programs; 150 stress probe showed unseen-wording 0/12 with template char
  output, so 151 changes target representation and curriculum breadth instead
  of adding benchmark rules.
- Frozen lineage checkpoints (149FR1, 150) verified unchanged/read-only; new
  checkpoint isolated. No GSM8K training/fitting; no benchmark-specific
  rules/parser/lookup/hidden solver; no external LLM; official GSM8K test
  untouched.
- Preregistered external target on unchanged FIFTY-row 148B GSM8K diagnostic:
  correct >= 1/50 and wrong_answers == 0; report honestly correct, wrong,
  active/passive abstentions; internal gates include retention on converted
  prior independent probes (base 149B, paraphrase 149D, composition 149E,
  lexical 149FR1, chain 150) >=0.80 and no wrong, nlsynth transfer >=0.80 and
  no wrong, discipline probes zero false accepts, active calibration, clean
  curriculum verification/conflict guard, historical core/sidecar/access/
  native retention. `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-151/runs`.
