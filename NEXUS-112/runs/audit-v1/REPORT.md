# NEXUS-112 — EVALUATION_ONLY

Production promotion — none.
Evaluation-only audit of the frozen NEXUS-111R1-recovered checkpoint; no training or parameter updates.
Source — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-111R1\runs\recovered-beam-v1`
Parse checkpoint — step 512, sha256 `348ec56200e7a0189c53e9d220afe7907696429c9ae1969118781c4971282242`.
Reverse checkpoint — step 512, sha256 `69642df0c46cfc1fd9fbb68aaae85ae7aa5868c2f761d926810242a4fd896646`.

## Lexical unseen audit — active model parse

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 64 | 64 |
| Novel-combo parse exact | 4 | 4 |
| Seen-combo parse exact | 60 | 60 |
| Intent | 64 | 64 |
| Relation | 64 | 64 |
| Structure | 64 | 64 |
| Polarity | 64 | 64 |
| Arguments bound | 64 | 64 |

## Lexical unseen audit — frozen Stage-A parser

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 64 | 64 |
| Novel-combo parse exact | 4 | 4 |
| Seen-combo parse exact | 60 | 60 |
| Intent | 64 | 64 |
| Relation | 64 | 64 |
| Structure | 64 | 64 |
| Polarity | 64 | 64 |
| Arguments bound | 64 | 64 |

## Lexical unseen realization

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 60 | 60 | 2 | 4 | 0.9688 |
| beam_top_reverse | 60 | 60 | 0 | 4 | 0.9375 |
| beam_verified | 60 | 60 | 4 | 4 | 1.0000 |
| beam_oracle | 60 | 60 | 4 | 4 | 1.0000 |

This suite uses fresh unseen owner/container/item/quantity words and includes the held-out combination (4 novel rows).

## Semantic contract audit

| Pair | Expected schema distinct | Observed schema distinct | Left parse | Right parse | Fidelity token | Fidelity preserved |
|---|---:|---:|---:|---:|---|---:|
| container_type_which_negative | False | False | True | True | locker | False |
| quantity_contrast | True | True | True | True | 25 | True |
| item_contrast | True | True | True | True | shells | True |
| polarity_contrast_which | True | True | True | True | not | True |
| owner_contrast_statement | True | True | True | True | vera | True |
| container_owner_contrast_statement | True | True | True | True | cask | True |
| relation_contrast_statement | True | True | True | True | vera | True |
| polarity_contrast_statement | True | True | True | True | not | True |

Contract distinction correct: 8/8; realization fidelity tokens preserved: 7/8; teacher/active agreement: 16/16.

**Container-type contract gap:** `which locker does not contain 24 shells?` vs `which bag does not contain 24 shells?`. Observed schema distinct: False; chosen realization: `which bag does not contain 24 shells`; fidelity `locker` preserved: False. The current schema drops the queried container type for @ask_owner.

## In-domain retention audit

Parse active: 16/16; frozen parser: 16/16; beam_verified: 1.0000.

## Unseen predicate / paraphrase probes

Parse exact — frozen parser: 0/8; active: 1/8. These probes replace study verbs with unseen predicate words; lexical OOV masking hides them.

## Out-of-contract probes (abstention audit)

Probes: 6; abstentions/refusals: 0/6; forced predictions: 6/6; mean minimum factor confidence: 0.8745; max minimum confidence: 1.0000. The current parser has no abstention/unsupported output path.

## Multi-frame composition audit

Probes: 4; expected frames: 8; max frames returned: 1; joint multi-frame capable: False; oracle-split clause parse exact — frozen parser: 8/8, active: 8/8. The current model returns exactly one semantic frame per call.

## Context / follow-up probes

Probes: 4; context interface available: False; follow-up parse exact — frozen parser: 0/4, active: 0/4; context+follow-up parse exact — frozen parser: 1/4, active: 1/4. The current model has no multi-turn/anaphora interface; concatenation still yields one frame.

## Verification limits

Human audit: UNAVAILABLE. External teacher calls: 0. Internal frozen parser verifier: learned network, not an independent human oracle. Roundtrip verification uses the frozen learned parser; it is not independent human semantic/grammar certification.

Promotion remains none; this is a capability-direction audit, not a full legacy-gate evaluation.
