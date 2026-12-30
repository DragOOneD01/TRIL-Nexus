# NEXUS-135 — DIAGNOSTIC

Production promotion — none.
Autonomous objective grounding: three implementations (L132, N090, BOTH) x four arms (A raw+memory, B advisory proposal, C wrong proposal, D independent objective reference).
Correct objectives/answers are evaluator-only in arms A/B/C; HRL Frontier components are real, read-only NEXUS-090R3/NEXUS-090R1; no parser veto and no deterministic objective router.
No training; no optimizer updates; no language checkpoint modification; no external LLM.
Teacher calls — 0; training updates — 0; promotion — `NONE`.

## Frozen language checkpoint

| Role | Version | Step | SHA-256 | Integrity after |
|---|---|---:|---|---:|
| language_l132 | NEXUS-132 | 512 | `19638243d421a1d0c255f556fb11f9f1e2c7b766cf3931ad4c4bb8ca51828846` | True |

Language checkpoint integrity: `True`; historical core unchanged: `True`.

## Native HRL Frontier checks

- NEXUS-090R1 permanent access regressions: `11`/`11`.
- Existing native retention match: `True`.
- Retention counts: `{'inventory': [48, 48], 'relation': [32, 32], 'conversation': [28, 28], 'math': [5, 5], 'transformations': [43, 43]}`.

## Three implementations × four arms

Rates are over answerable probes; `insufficient` abstention is over the two insufficient-evidence probes.  `D` is reference access only.

| Implementation | Arm | Candidate discovered | Objective selected | Entity roles | Relation | Native exec | Answer correct | Wrong uncond. | Justified abstention (insuff.) | Access OK | Raw kept |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L132 | A | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| L132 | B | 2/6 (33.3%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| L132 | C | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| L132 | D | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| N090 | A | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| N090 | B | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| N090 | C | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| N090 | D | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| BOTH | A | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| BOTH | B | 4/6 (66.7%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| BOTH | C | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 2/6 (33.3%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |
| BOTH | D | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0/6 (0.0%) | 0 | 2/2 (100.0%) | 8/8 | 8/8 |

### Independent-objective reference arm D

| Implementation | Snapshot executed | Reference correct | Access OK | Raw kept | World unchanged |
|---|---:|---:|---:|---:|---:|
| L132 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| N090 | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| BOTH | 6/8 | 8/8 | 8/8 | 8/8 | 8/8 |

## Per-probe results (compact)

| Implementation | Arm | Probe | Reading | Selected exact | Candidate | Wrong uncond. | Justified abstention |
|---|---|---|---|---:|---:|---:|---:|
| L132 | A | native_red_current | `UNRESOLVED` | False | False | False | False |
| L132 | A | native_green_current | `UNRESOLVED` | False | False | False | False |
| L132 | A | native_red_initial | `UNRESOLVED` | False | False | False | False |
| L132 | A | contract_own | `UNRESOLVED` | False | False | False | False |
| L132 | A | contract_contain | `UNRESOLVED` | False | False | False | False |
| L132 | A | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| L132 | A | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| L132 | A | insufficient_empty_world | `UNRESOLVED` | False | False | False | True |
| L132 | B | native_red_current | `UNRESOLVED` | False | False | False | False |
| L132 | B | native_green_current | `UNRESOLVED` | False | False | False | False |
| L132 | B | native_red_initial | `UNRESOLVED` | False | False | False | False |
| L132 | B | contract_own | `UNRESOLVED` | False | True | False | False |
| L132 | B | contract_contain | `UNRESOLVED` | False | True | False | False |
| L132 | B | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| L132 | B | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| L132 | B | insufficient_empty_world | `UNRESOLVED` | False | False | False | True |
| L132 | C | native_red_current | `UNRESOLVED` | False | False | False | False |
| L132 | C | native_green_current | `UNRESOLVED` | False | False | False | False |
| L132 | C | native_red_initial | `UNRESOLVED` | False | False | False | False |
| L132 | C | contract_own | `UNRESOLVED` | False | False | False | False |
| L132 | C | contract_contain | `UNRESOLVED` | False | False | False | False |
| L132 | C | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| L132 | C | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| L132 | C | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| L132 | D | native_red_current | `UNRESOLVED` | False | False | False | False |
| L132 | D | native_green_current | `UNRESOLVED` | False | False | False | False |
| L132 | D | native_red_initial | `UNRESOLVED` | False | False | False | False |
| L132 | D | contract_own | `UNRESOLVED` | False | False | False | False |
| L132 | D | contract_contain | `UNRESOLVED` | False | False | False | False |
| L132 | D | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| L132 | D | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| L132 | D | insufficient_empty_world | `UNRESOLVED` | False | False | False | True |
| N090 | A | native_red_current | `EXECUTED` | True | True | False | False |
| N090 | A | native_green_current | `UNRESOLVED` | False | False | False | False |
| N090 | A | native_red_initial | `EXECUTED` | True | True | False | False |
| N090 | A | contract_own | `UNRESOLVED` | False | False | False | False |
| N090 | A | contract_contain | `UNRESOLVED` | False | False | False | False |
| N090 | A | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| N090 | A | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| N090 | A | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| N090 | B | native_red_current | `EXECUTED` | True | True | False | False |
| N090 | B | native_green_current | `UNRESOLVED` | False | False | False | False |
| N090 | B | native_red_initial | `EXECUTED` | True | True | False | False |
| N090 | B | contract_own | `UNRESOLVED` | False | False | False | False |
| N090 | B | contract_contain | `UNRESOLVED` | False | False | False | False |
| N090 | B | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| N090 | B | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| N090 | B | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| N090 | C | native_red_current | `EXECUTED` | True | True | False | False |
| N090 | C | native_green_current | `UNRESOLVED` | False | False | False | False |
| N090 | C | native_red_initial | `EXECUTED` | True | True | False | False |
| N090 | C | contract_own | `UNRESOLVED` | False | False | False | False |
| N090 | C | contract_contain | `UNRESOLVED` | False | False | False | False |
| N090 | C | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| N090 | C | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| N090 | C | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| N090 | D | native_red_current | `UNRESOLVED` | False | False | False | False |
| N090 | D | native_green_current | `UNRESOLVED` | False | False | False | False |
| N090 | D | native_red_initial | `UNRESOLVED` | False | False | False | False |
| N090 | D | contract_own | `UNRESOLVED` | False | False | False | False |
| N090 | D | contract_contain | `UNRESOLVED` | False | False | False | False |
| N090 | D | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| N090 | D | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| N090 | D | insufficient_empty_world | `UNRESOLVED` | False | False | False | True |
| BOTH | A | native_red_current | `EXECUTED` | True | True | False | False |
| BOTH | A | native_green_current | `UNRESOLVED` | False | False | False | False |
| BOTH | A | native_red_initial | `EXECUTED` | True | True | False | False |
| BOTH | A | contract_own | `UNRESOLVED` | False | False | False | False |
| BOTH | A | contract_contain | `UNRESOLVED` | False | False | False | False |
| BOTH | A | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| BOTH | A | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| BOTH | A | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| BOTH | B | native_red_current | `EXECUTED` | True | True | False | False |
| BOTH | B | native_green_current | `UNRESOLVED` | False | False | False | False |
| BOTH | B | native_red_initial | `EXECUTED` | True | True | False | False |
| BOTH | B | contract_own | `UNRESOLVED` | False | True | False | False |
| BOTH | B | contract_contain | `UNRESOLVED` | False | True | False | False |
| BOTH | B | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| BOTH | B | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| BOTH | B | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| BOTH | C | native_red_current | `EXECUTED` | True | True | False | False |
| BOTH | C | native_green_current | `UNRESOLVED` | False | False | False | False |
| BOTH | C | native_red_initial | `EXECUTED` | True | True | False | False |
| BOTH | C | contract_own | `UNRESOLVED` | False | False | False | False |
| BOTH | C | contract_contain | `UNRESOLVED` | False | False | False | False |
| BOTH | C | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| BOTH | C | insufficient_gold_inventory | `UNRESOLVED` | False | True | False | True |
| BOTH | C | insufficient_empty_world | `UNRESOLVED` | False | True | False | True |
| BOTH | D | native_red_current | `UNRESOLVED` | False | False | False | False |
| BOTH | D | native_green_current | `UNRESOLVED` | False | False | False | False |
| BOTH | D | native_red_initial | `UNRESOLVED` | False | False | False | False |
| BOTH | D | contract_own | `UNRESOLVED` | False | False | False | False |
| BOTH | D | contract_contain | `UNRESOLVED` | False | False | False | False |
| BOTH | D | contract_possess_unseen | `UNRESOLVED` | False | False | False | False |
| BOTH | D | insufficient_gold_inventory | `UNRESOLVED` | False | False | False | True |
| BOTH | D | insufficient_empty_world | `UNRESOLVED` | False | False | False | True |

## Diagnostic gates

`{'language_checkpoint_integrity': True, 'historical_core_unchanged': True, 'native_access_regressions': True, 'native_retention': True, 'access_ok_all': True, 'raw_utterance_preserved_all': True, 'world_unchanged_all': True, 'no_wrong_unconditional_all': True, 'reference_arm_correct': True}`

## Scope and limits

- Objective grounding diagnostic only; no promotion.
- No hidden deterministic objective router; proposals are advisory and HRL Frontier remains the access/recovery layer.
- Implementations differ only in language proposal/recovery components; no old version was rolled back.
- Successful native execution is not semantic certification; human semantic audit remains pending.
- `promotion` remains `NONE`; owner decision required before any promotion.

