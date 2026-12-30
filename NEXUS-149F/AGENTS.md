# NEXUS-149F

Character-level lexical generalization + semantic verification + calibrated
confidence. Root TRIL-Nexus instructions apply; all earlier versions/runs
read-only.

- New versioned modules: `verification149f.py` (149E-style verifier extended
  with number-word quantity extraction zero..twenty, both-form/digit/word
  conflict guard, low-confidence diagnosis; never reads gold/evaluator targets
  and never answers), `lexical149f.py` (independent lexical/varied-wording
  curriculum: new owners/items, number words, mixed singular/plural,
  distractor sentences without numeric words; train 280/dev 49/fresh transfer
  probe 28, probe excluded from train/dev), `charmodel149f.py` (character-level
  encoder + prefix-program decoder, no fixed word vocabulary; training loop
  with dev early stop; fail-closed route: guards -> parse/execute ->
  verification -> calibrated confidence threshold; dev-only threshold
  calibration `max(dev verified-wrong confidence)+eps, else 0`).
- Parent: frozen NEXUS-149E checkpoint read-only, sha256 verified; on lexical
  probe parent has OOV on every question -> active abstentions; program
  signatures are covered by parent, so failure is lexical, not structural.
- Academy: new isolated char model trained on independent base 1400 +
  paraphrase 120 + composition 120 + lexical 280 with dev 140+28+28+49; base
  replay for retention; no GSM8K training/fitting; no benchmark-specific rules;
  no external LLM.
- After: fresh lexical transfer probe (resolved active abstentions/correct/
  wrong), retention base 149B exam (70), paraphrase (24), composition (24);
  frozen 148B GSM8K diagnostic rechecked (50 questions, official test
  untouched); 8 must-abstain discipline probes on the char route; training
  curve CSV+SVG from dev logs only.
- Gates include selfchecks, parent integrity, unique/disjoint curricula,
  parent OOV on lexical probe, parent signature coverage, verification-clean
  curriculum, calibration dev risk zero, transfer >=0.80, zero wrong, resolved
  >=0.80, discipline zero false accepts, GSM8K zero wrong, all retention
  >=0.80, history/core/sidecars unchanged, 11/11 access, native retention;
  `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-149F/runs`.
