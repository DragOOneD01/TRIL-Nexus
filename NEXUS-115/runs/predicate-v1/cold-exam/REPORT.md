# NEXUS-115 — DIAGNOSTIC

Production promotion — none.
Architecture — argument-only masking + preserved OOV predicate shape/char n-grams; Semantic Contract v2; staged parse->reverse 128x2; active parser verifier with fidelity guard.

## Active model parse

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

## Frozen Stage-A parser parse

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

## Parse by predicate class (active model)

| Class | Parse exact | Total | Novel exact | Novel total |
|---|---:|---:|---:|---:|
| no_verb | 32 | 32 | 8 | 8 |
| seen_form | 80 | 80 | 0 | 0 |
| unseen_inflection | 40 | 48 | 0 | 0 |

## Realization

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 152 | 152 | 0 | 8 | 0.9500 |
| beam_top_reverse | 152 | 152 | 0 | 8 | 0.9500 |
| beam_verified | 152 | 152 | 1 | 8 | 0.9563 |
| beam_faithful | 104 | 152 | 1 | 8 | 0.6562 |
| beam_oracle | 152 | 152 | 1 | 8 | 0.9563 |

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

Active exact: 6/8; frozen teacher exact: 6/8.

| Probe | Active exact | Teacher exact | Text |
|---|---:|---:|---|
| retain_statement_pos | True | True | alice retains 3 apples. |
| retain_statement_neg | True | True | alice does not retain 3 apples. |
| enclose_statement_pos | True | True | the box encloses 3 apples. |
| enclose_statement_neg | True | True | the box does not enclose 3 apples. |
| retain_ask_count | True | True | how many apples does alice retain? |
| retain_who_has | True | True | who retains 3 apples? |
| enclose_which | False | False | which box encloses 3 apples? |
| enclose_which_neg | False | False | which box does not enclose 3 apples? |

Gates — {'parse_exact': True, 'novel_parse_exact': True, 'unseen_inflection_parse': True, 'constraints_exact': True, 'arguments': True, 'realize_greedy': True, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': False, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}.
