# NEXUS-149D

Active/passive abstention + bounded epistemic Academy loop on independent
paraphrase curriculum. Root TRIL-Nexus instructions apply; all earlier
versions/runs read-only.

- New versioned modules: `active_abstention149d.py` (runtime-cue-only
  taxonomy; no gold; multiple candidates; advisory Academy objective),
  `paraphrase149d.py` (independent division-sharing paraphrase curriculum with
  disjoint Academy train/dev and fresh transfer probe), `math_model149d.py`
  (frozen 149CR3 parent read-only, vocab extension, base-replay Academy
  continuation, fail-closed abstention evaluator).
- Before Academy: parent actively abstains on fresh paraphrase probe due
  unseen vocabulary; objective proposed from runtime cues only.
- Academy: trains new isolated math module on independent paraphrase examples
  + base replay; no GSM8K training/fitting; no benchmark-specific rules; no
  external LLM.
- After Academy: fresh transfer probe measured for active abstentions resolved
  to correct answers, remaining passive/active abstentions and wrong answers;
  base 149B exam retention checked; frozen 148B GSM8K diagnostic rechecked;
  official GSM8K test remains untouched.
- Epistemic discipline probes (must abstain) run on the after model; gates
  include zero false accepts, retention >=0.80, transfer >=0.80, history/core/
  sidecars unchanged, 11 access regressions, native retention.
- Training curve CSV+SVG written from dev logs only. Taxonomy fields;
  `promotion = NONE`; human semantic audit pending. New outputs under
  `NEXUS-149D/runs`.
