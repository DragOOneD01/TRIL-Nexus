# NEXUS-149E

Known-vocabulary semantic verification + bounded epistemic Academy loop.
Root TRIL-Nexus instructions apply; all earlier versions/runs read-only.

- New versioned modules: `verification149e.py` (transparent runtime verifier:
  covered program-structure signatures, quantity-binding multiset with
  fraction alias, fraction/invariant checks, explicit conflict guard; never
  uses gold, never generates answers), `composition149e.py` (independent
  two-owner `add(mul,mul)` composition curriculum using ONLY known 149D
  vocabulary; Academy train 120/dev 28/fresh transfer probe 24, probe excluded
  from training), `math_model149e.py` (fail-closed verified runtime wrapping
  the frozen 149D route and emitting active abstention diagnoses).
- Before Academy: parent NEXUS-149D is frozen/read-only; on fresh
  known-vocabulary composition probes the verifier rejects candidates
  (unseen structure / quantity mismatch / invariants) -> active abstentions,
  no lexical OOV gate involved; objective formulated only from runtime cues.
- Academy: warm-start from frozen 149D checkpoint (hash checked), independent
  two-owner composition examples + base/paraphrase replay, new isolated
  checkpoint under fresh run folder; no GSM8K training/fitting; no
  benchmark-specific rules; no external LLM.
- After Academy: same fresh composition probe measured for resolved active
  abstentions/wrong answers; base 149B exam and 149D paraphrase retention;
  frozen 148B GSM8K diagnostic rechecked (official test untouched); 7
  must-abstain epistemic probes including known-vocabulary missing-quantity
  and conflicting-quantity probes.
- Gates include verification selfchecks, known-vocabulary composition,
  unseen structure by parent, conflict-guard clean curriculum, transfer
  >=0.80, zero wrong answers/false accepts, retention >=0.80, history/core/
  sidecars unchanged, 11/11 access, native retention. Training curve CSV+SVG
  from dev logs only. `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-149E/runs`.
