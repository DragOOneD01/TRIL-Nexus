# NEXUS-113R1 — DIAGNOSTIC

Production promotion — none.
Arm — split=`original`, verifier=`active`; Semantic Contract v2 staged 128x2.
Verifier checks are isolated: original split vs shifted split, and active parser vs frozen Stage-A parser.

## Active model parse

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 144 | 160 |
| Novel-combo parse exact | 0 | 16 |
| Seen-combo parse exact | 144 | 144 |
| Intent | 160 | 160 |
| Relation | 144 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 152 | 160 |
| Arguments bound | 160 | 160 |

## Frozen Stage-A parser parse

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 144 | 160 |
| Novel-combo parse exact | 0 | 16 |
| Seen-combo parse exact | 144 | 144 |
| Intent | 160 | 160 |
| Relation | 144 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 152 | 160 |
| Arguments bound | 160 | 160 |

Realization/contract verification below uses the **active model parser** as verifier.

## Realization (reparsed by selected verifier)

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 144 | 144 | 0 | 16 | 0.9000 |
| beam_top_reverse | 144 | 144 | 0 | 16 | 0.9000 |
| beam_verified | 144 | 144 | 16 | 16 | 1.0000 |
| beam_oracle | 144 | 144 | 16 | 16 | 1.0000 |

`beam_oracle` only diagnoses whether a correct candidate exists in the beam; it is not a deployable decoder.

## Contract v2 probes (selected verifier)

| Pair | Contrast | Schema distinct | Left verifier | Right verifier | Left active | Right active | Left verified | Right verified | Left fidelity | Right fidelity |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| type_contrast_negative | type | True | False | False | False | False | True | True | True | True |
| type_contrast_positive | type | True | True | True | True | True | True | True | True | True |
| color_contrast | color | True | True | True | True | True | True | True | True | True |
| type_color_contrast | type | True | True | True | True | True | True | True | True | True |
| person_type_contrast | type | True | True | True | True | True | True | True | True | True |

Schema distinct correct: 5/5; fidelity tokens preserved: 10/10; verifier left/right exact: 4/5 / 4/5; active left/right exact: 4/5 / 4/5.

Gates — {'parse_exact': True, 'novel_parse_exact': False, 'constraints_exact': True, 'realize_greedy': True, 'realize_beam_verified': True, 'novel_realize_beam_verified': True, 'arguments': True, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}.
