# NEXUS-150

Multi-step five-quantity chain planning + working memory + verification +
rollback/recovery. Root TRIL-Nexus instructions apply; all earlier
versions/runs read-only.

- New versioned modules: `chain150.py` (independent curriculum with new
  three-operation structure sub(mul(add(a,b),c),add(d,e)), five distinct
  quantities per row, new owners/items and two wording variants for
  train/dev/fresh transfer probe; third unseen wording variant is exploratory
  stress only; no GSM8K data), `planner150.py` (stepwise working-memory
  planner with trace, per-step checks, rollback on failed step, native
  arithmetic cross-check, ranked candidate recovery, planner failure cues,
  selfcheck), `charmodel150.py` (read-only load of frozen NEXUS-149FR1 char
  checkpoint; continuation training on chain train + base/paraphrase/
  composition/lexical replay into new isolated checkpoint; beam candidates;
  fail-closed route guards -> beam -> verification -> stepwise planner with
  recovery -> calibrated confidence threshold).
- Parent: frozen NEXUS-149FR1 checkpoint sha256 verified/read-only; on fresh
  five-quantity chain probe parent covered signatures cannot consume five
  distinct quantities and chain structure is unseen -> active abstentions;
  objective formulated from runtime cues only.
- Runtime keeps HRL/Frontier/native verification authority; no hardcoded
  benchmark rules/lookup/hidden solver; no external LLM; no internet oracle;
  no GSM8K train/test data used; official test untouched.
- After: fresh chain probe (resolved active abstentions/correct/wrong),
  retention base 149B, paraphrase 149D, composition 149E, lexical 149FR1;
  exploratory unseen-wording stress probe reported (not gated); frozen 148B
  GSM8K diagnostic rechecked; 8 must-abstain discipline probes; training curve
  CSV+SVG. Gates include planner/verification/active/tokenizer selfchecks,
  parent integrity, curricula uniqueness/disjointness, known vocab, five
  distinct quantities, unseen structure by parent, clean verification/
  conflict guard, active calibration threshold, chain transfer >=0.80, zero
  wrong answers/false accepts, planner multi-step trace/native agreement,
  all retentions >=0.80, history/core/sidecars unchanged, 11/11 access,
  native retention; `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-150/runs`.
