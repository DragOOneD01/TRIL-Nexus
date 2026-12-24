# Validation NEXUS-012R3

- 12 new tests passed, including input polarity/permutation, no truth feature, no claim in reserve order, deduplication, conflict rejection, budget, split exclusion, and eight-world construction.
- 38/38 012–012R3 unit and regression tests passed on CPU.
- CPU audit 7649 trainable parameters passed.
- Reduced end-to-end (`--small --steps 128`) finished both exams and produced a complete report, correctly failing the cognitive gate with random cognitive weights. Evidence calibration on a small sample did not generalize; the failures are preserved as a limitation, not tuned away.
- Reconstructed graph history: 26318 labeled hashes, including 012/012R/012R2; 012 dataset digest matched.
- No CUDA or full educated-core test possible locally. No resume, full historical regression not run.

## Full evidence-only CPU pilot, seed 191351

- Complete, 66.57 s, selected step 1280. Both evidence gates passed. No educated core loaded; overall PASS remains false by design.
- At budget 3, 4096 independent claims across both exams:

| Arm | Correct | Wrong accepted | Abstain | Requests |
|---|---:|---:|---:|---:|
| majority | 0 | 0 | 4096 | 12288 |
| fixed_rule | 0 | 0 | 4096 | 12288 |
| bayes | 3307 | 46 | 743 | 3322 |
| neural | 3353 | 40 | 703 | 3235 |
| hybrid | 3384 | 54 | 658 | 3035 |
| oracle | 3842 | 44 | 210 | 1270 |

The neural advantage is small and not universal (second exam has slightly higher selective risk than Bayes). This is one independent training run with synthetic sources; no evidence of real-web truth adjudication or safe autonomous education. Fixed-rule and majority abstain everywhere at their Dev-calibrated risk thresholds. No thresholds changed following the pilot.
