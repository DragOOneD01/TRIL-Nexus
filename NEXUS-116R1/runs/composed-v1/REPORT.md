# NEXUS-116R1 — DIAGNOSTIC

Production promotion — none.
Architecture — decomposed faithful realization: positive-normalized base realizer + learned positive->negative surface edit; NEXUS-115 parser replay and frozen NEXUS-115 anchor reference; 128x2.
Source fit dir — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-115\runs\predicate-v1`; selection — step 256.

## Active parse

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 152 | 160 |
| Novel-combo parse exact | 8 | 8 |
| Seen-combo parse exact | 144 | 152 |
| Intent | 160 | 160 |
| Relation | 152 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 160 | 160 |
| Arguments bound | 160 | 160 |

## Frozen NEXUS-115 anchor parse

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 152 | 160 |
| Novel-combo parse exact | 8 | 8 |
| Seen-combo parse exact | 144 | 152 |
| Intent | 160 | 160 |
| Relation | 152 | 160 |
| Structure | 160 | 160 |
| Polarity | 160 | 160 |
| Constraints exact | 160 | 160 |
| Arguments bound | 160 | 160 |

## Parse by predicate class (active)

| Class | Parse exact | Total | Novel exact | Novel total |
|---|---:|---:|---:|---:|
| no_verb | 32 | 32 | 8 | 8 |
| seen_form | 80 | 80 | 0 | 0 |
| unseen_inflection | 40 | 48 | 0 | 0 |

## Composed realization

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 152 | 152 | 0 | 8 | 0.9500 |
| beam_top | 152 | 152 | 0 | 8 | 0.9500 |
| beam_verified | 152 | 152 | 7 | 8 | 0.9938 |
| beam_faithful | 103 | 152 | 7 | 8 | 0.6875 |
| beam_oracle | 152 | 152 | 7 | 8 | 0.9938 |

`beam_faithful` requires semantic reparse exact plus frame mismatch <= 1; `beam_oracle` is diagnostic only.

## Contract v2 probes

| Pair | Schema distinct | Left exact | Right exact | Left fidelity | Right fidelity |
|---|---:|---:|---:|---:|---:|
| type_contrast_negative | True | False | True | True | True |
| type_contrast_positive | True | False | False | True | True |
| color_contrast | True | True | True | True | True |
| type_color_contrast | True | True | True | True | True |
| person_type_contrast | True | True | True | True | True |

Schema distinct: 5/5; fidelity: 10/10.

## Completely unseen lexeme probes (diagnostic ceiling)

Active exact: 6/8; frozen anchor exact: 6/8.

Gates — {'parse_exact': True, 'novel_parse_exact': True, 'unseen_inflection_parse': True, 'constraints_exact': True, 'arguments': True, 'parse_preserved_ge_anchor': True, 'realize_greedy': True, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': True, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}.
