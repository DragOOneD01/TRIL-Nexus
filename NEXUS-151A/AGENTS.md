# NEXUS-151A

Read-only audit of NEXUS-151 slot-program run. Root TRIL-Nexus instructions
apply; all historical versions/runs read-only.

- Does NOT train, infer, modify weights/thresholds/core, or access GSM8K test.
- Reads only NEXUS-151/runs/slot-v1 artifacts and source files; writes fresh
  audit report/JSON under NEXUS-151A/runs.
- Audits: full trace of all 30 accepted GSM8K diagnostic cases (29 wrong + 1
  correct); structural vs semantic certification predicates; confidence
  calibration failure; competence inventory actually invoked by 151 runtime
  vs run.py integrity gates; exact neural-hypothesis-to-certified-answer
  point; exposed-diagnostic warning (the 50 diagnostic rows are no longer an
  unseen evaluation set).
- Conclusion recorded: 151 certification is structural+executable only; no
  HRL Binding/Frontier/141-145/associative/epistemic runtime semantic
  verification; 1 correct likely coincidence; do not patch weights/thresholds
  before semantic-grounding design/approval.
- New outputs under `NEXUS-151A/runs`.
