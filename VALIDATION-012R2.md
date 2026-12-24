# Validation 012R2

CPU PyTorch 2.10.0. 26/26 unit and regression tests (012, 012R, 012R2), full evidence-only run with 1024 steps and two test seeds; selected step 256. Dev 1280/1280. Evidence checks all passed.

| Arm | Correct | False accept | Unnecessary quarantine |
|---|---:|---:|---:|
| strict | 734/2048 | 92 | 1222 |
| majority | 629/2048 | 1363 | 56 |
| rule | 2048/2048 | 0 | 0 |
| neural | 2045/2048 | 0 | 3 |
| hybrid | 2045/2048 | 0 | 3 |
| oracle | 2048/2048 | 0 | 0 |

Neural and hybrid resolved 255/256 initially unresolved but resolvable cases. 25,858 historical synthetic graph hashes reconstructed; both full exam query sets generated (96 each; 192 new distinct graph variants per set). Reduced end-to-end run (`--small --steps 256`) completed with random cognitive weights and correctly did not pass the full integrated examination. No CUDA execution, no real checkpoint inference, no full historical regression, no live evidence acquisition, no resume validation. The CPU evidence benchmark is the same fixed default exam specification that the user will repeat; not a new independent validation after seeing the results. No tuning based on these exam scores. The rule comparator is optimal by construction on this simplified generator.
