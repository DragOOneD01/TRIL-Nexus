# Local validation — 013DAR3

- 19 new unit tests; 107/107 tests in `test_nexus013*.py` regression (CPU).
- CPU `--audit-only`: PASS. Four-node graph, exact distance 3, negative probe unreachable.
- Executed actual 013DAR1 `composition.pt` and 013DAR2 `direct_candidate.pt` from the user's reports, SHA256 checked against their summaries. Old exam retention: foundation 160/160, 1620/1620, 2700/2700; direct candidate 158/160, 1620/1620, 2696/2700. No update to either.
- Exercised actual HLR/Frontier solver API on an R3 subgraph with reduced untrained weights. It ran, but predicted unreachable for a reachable goal; this is only an interface check, not an accuracy validation.
- Synthetic CPU pilot, random semantic priors, exact solver, 256 updates per verifier: normal 30/30, counterfactual 30/30, natural recovery 27/27 with zero lost, forced recovery 24/24 with zero lost (normal set). R2 baseline also 30/30, so ADVANTAGE False. Role diagnostic: rule 32/60, no-graph 6/60, neural 59/60; paired role reversals 10/30, 1/30, 29/30 respectively. Safe normal 30/30. Overall PASS False, as required for synthetic/untrained-core run. The two-stage pilot changed both replay and update count (64 to 256), so no isolated causal claim for replay.
- Real WordNet source archive and original HLR/Frontier checkpoints are not included in the accessible reports. Real CUDA execution and full historical regression not performed here. No autonomous promotion. No resume.
