# NEXUS-126R1 — DIAGNOSTIC

Production promotion — none.
Causal HRL Utility Audit of NEXUS-126 structural evidence graphs; deterministic witness is audit-only, never a production fallback; no training, no checkpoint changes, no estimator changes.
Teacher calls — 0; neural training updates — 0.

## HRL Frontier integration

- Engine: `nexus039_frontier_core.FrozenFrontierEngine`; frozen: `True`; new parameters: `0`; weight updates: `0`; Frontier calls: `6981`.
- Witness role: `no training; no checkpoint changes; no estimator changes`.

## Causal controls

- Direct-edge witness equivalence: all counts equal = `True`; all selections match = `True`.
- Identifier permutation stable (multi-candidate graphs): `True`.
- Multi-hop probe distances (paths 1/2/3): `[1, 2, 3]`; direct-edge witness: `[1, 0, 0]`.
- Contradictory-evidence probe: status=`HRL_TIE`, counts=`[1, 1]`, contradiction_represented=`False`.

### Direct-edge equivalence records

| Case | Arm | HRL counts | Direct witness counts | Equal | HRL selected | Witness selected | Match |
|---|---|---|---:|---:|---:|---:|---:|
| unique_fourteen_x | B | [12] | [12] | True | 0 | 0 | True |
| unique_fourteen_x | C | [2] | [2] | True | 0 | 0 | True |
| unique_fourteen_x | D | [14] | [14] | True | 0 | 0 | True |
| multi_ten_x | B | [6, 10, 12] | [6, 10, 12] | True | 2 | 2 | True |
| multi_ten_x | C | [2, 2, 2] | [2, 2, 2] | True | None | None | True |
| multi_ten_x | D | [8, 12, 14] | [8, 12, 14] | True | 2 | 2 | True |
| multi_eleven_x | B | [6, 10, 12] | [6, 10, 12] | True | 2 | 2 | True |
| multi_eleven_x | C | [2, 2, 2] | [2, 2, 2] | True | None | None | True |
| multi_eleven_x | D | [8, 12, 14] | [8, 12, 14] | True | 2 | 2 | True |
| multi_thirteen_x | B | [10, 12] | [10, 12] | True | 1 | 1 | True |
| multi_thirteen_x | C | [2, 2] | [2, 2] | True | None | None | True |
| multi_thirteen_x | D | [12, 14] | [12, 14] | True | 1 | 1 | True |

### Permutation checks

| Case | Arm | Stable |
|---|---|---|
| multi_ten_x | B | True |
| multi_ten_x | C | True |
| multi_ten_x | D | True |
| multi_eleven_x | B | True |
| multi_eleven_x | C | True |
| multi_eleven_x | D | True |
| multi_thirteen_x | B | True |
| multi_thirteen_x | C | True |
| multi_thirteen_x | D | True |

### Duplicate-evidence probes

| Case | Arm | Flips per duplicated candidate |
|---|---|---|
| multi_ten_x | B | [True, True, False] |
| multi_ten_x | C | [True, True, True] |
| multi_ten_x | D | [True, True, False] |
| multi_eleven_x | B | [True, True, False] |
| multi_eleven_x | C | [True, True, True] |
| multi_eleven_x | D | [True, True, False] |
| multi_thirteen_x | B | [True, False] |
| multi_thirteen_x | C | [True, True] |
| multi_thirteen_x | D | [True, False] |

### Decisive-evidence removal probes

| Case | Arm | Choice changed |
|---|---|---|
| multi_ten_x | B | False |
| multi_ten_x | D | False |
| multi_eleven_x | B | False |
| multi_eleven_x | D | False |
| multi_thirteen_x | B | False |
| multi_thirteen_x | D | False |

## Historical NEXUS-125 selections on fresh NEXUS-126 transfer suite

- Available: `True`; source: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-125\runs\utility-v1\summary.json`; policy: `frozen NEXUS-125 selection; no ranking recomputed`.

| Case | Historical status | Historical h | Fresh transfer |
|---|---|---|---:|
| unique_fourteen_x | EVALUATED_READ_ONLY | learned_unique_fourteen_x_aux | 2/3 |
| multi_ten_x | EVALUATED_READ_ONLY | learned_multi_ten_x_aux | 1/3 |
| multi_eleven_x | EVALUATED_READ_ONLY | learned_multi_eleven_x_aux | 1/3 |
| multi_thirteen_x | EVALUATED_READ_ONLY | learned_multi_thirteen_x_aux | 2/3 |
| abstain_twenty_x | NO_HISTORICAL_H | — | — |

## Frozen NEXUS-126 reference

- Available: `True`; source: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-126\runs\structural-v1\summary.json`.

| Case | Arm | Status | Selected h | Transfer |
|---|---|---|---|---:|
| unique_fourteen_x | B | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_B_aux | 2/3 |
| unique_fourteen_x | C | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_C_aux | 2/3 |
| unique_fourteen_x | D | HRL_SELECTED_AND_SOLVED | learned_unique_fourteen_x_D_aux | 2/3 |
| multi_ten_x | B | HRL_SELECTED_AND_SOLVED | learned_multi_ten_x_B_aux | 2/3 |
| multi_ten_x | C | HRL_TIE | — | — |
| multi_ten_x | D | HRL_SELECTED_AND_SOLVED | learned_multi_ten_x_D_aux | 2/3 |
| multi_eleven_x | B | HRL_SELECTED_AND_SOLVED | learned_multi_eleven_x_B_aux | 2/3 |
| multi_eleven_x | C | HRL_TIE | — | — |
| multi_eleven_x | D | HRL_SELECTED_AND_SOLVED | learned_multi_eleven_x_D_aux | 2/3 |
| multi_thirteen_x | B | HRL_SELECTED_AND_SOLVED | learned_multi_thirteen_x_B_aux | 2/3 |
| multi_thirteen_x | C | HRL_TIE | — | — |
| multi_thirteen_x | D | HRL_SELECTED_AND_SOLVED | learned_multi_thirteen_x_D_aux | 2/3 |
| abstain_twenty_x | B | ABSTAIN_NO_HYPOTHESIS | — | — |
| abstain_twenty_x | C | ABSTAIN_NO_HYPOTHESIS | — | — |
| abstain_twenty_x | D | ABSTAIN_NO_HYPOTHESIS | — | — |

## Structural evidence cost

- Baseline behaviors: `30`; cache misses: `3`; cache hits: `6`; expressions: `1088`; probe evaluations: `5440`; VM steps: `477375`; seconds: `0.5972`.

## Scope note

This audit changes no NEXUS-126 estimator, selection, or checkpoint. The deterministic direct-edge witness is used only to estimate causal contribution and is not a production fallback. Historical NEXUS-125 selections are evaluated read-only on the fresh NEXUS-126 transfer suite without recomputing their ranking.

