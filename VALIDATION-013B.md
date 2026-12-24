# NEXUS-013B validation

- 14 new unit tests passed; 30/30 013A–013B regression, 8/8 011 regression passed locally on CPU.
- Offline audit passed (random 011 factorized parser).
- End-to-end technical pilot on actual 013A report snapshots, explicitly random parser and exact BFS. 120 geographic diagnostic rows, 260 legacy clause diagnostics, 24 graph predictions. Dataset sizes 2412/522/396. Source ledger 66/36/28 pairs, zero unresolved within the three scopes. All technical checks passed. `pass_all=false` intentionally: educated weights unavailable; legacy random parser 20/260. This is not a cognitive result.
- Unit tests caught ambiguity with bare ISO codes such as AT; fixed by using country names/safe aliases and checking mention order in the generator. Re-ran tests and pilot.
- Checkpoint SHA for 011 factorized parser taken from the actual 011 report training metadata. Existing 009 checkpoint enforcement unchanged.
- No CUDA run with educated checkpoints, no full historical regression, no interrupted resume. 013B is deterministic bounded curriculum planning, not learned general autonomous education.
