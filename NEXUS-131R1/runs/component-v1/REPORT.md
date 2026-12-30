# NEXUS-131R1 — DIAGNOSTIC

Production promotion — none.
Language component diagnostic: parser vs reverse/realizer; frozen checkpoints; fresh in-contract probes; no training; no loss/gradient evidence; no HRL substitution for language components.
Teacher calls — 0; training updates — 0.

## Probe suite

- Probes: `38`; contrastive pairs: `4`; beam width: `8`.
- Gold frames are scoring-only; no gold enters parser, reverse or realizer inference.

## Checkpoint: NEXUS-115-parse

- Version: `NEXUS-115`; step: `512`; integrity before/after: `True`.

### Component metrics

| Metric | Value | Total |
|---|---:|---:|
| Parser original exact | 8 | 38 |
| Parser hybrid structural exact | 35 | 38 |
| Reverse greedy surface faithful | 0 | 38 |
| Roundtrip hybrid exact after greedy | 0 | 38 |
| Roundtrip original exact after greedy | 0 | 38 |
| Beam surface faithful any | 2 | 38 |
| Beam roundtrip hybrid exact any | 0 | 38 |
| Beam roundtrip original exact any | 0 | 38 |

### Component error attribution

- `{'reverse_realizer_error': 35, 'parser_semantic_error': 3}`.

### By category

| Category | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |
|---|---:|---:|---:|---:|
| contrast_color_constraint_color | 2/2 | 0/2 | 0/2 | 0/2 |
| contrast_owner_owner_identity | 2/2 | 0/2 | 0/2 | 0/2 |
| contrast_polarity_polarity | 2/2 | 0/2 | 0/2 | 0/2 |
| contrast_relation_relation | 2/2 | 0/2 | 0/2 | 0/2 |
| fresh_oov_predicates | 6/8 | 0/8 | 0/8 | 0/8 |
| fresh_seen_lexicon | 8/8 | 0/8 | 0/8 | 0/8 |
| fresh_unseen_entities | 8/8 | 0/8 | 0/8 | 0/8 |
| fresh_unseen_inflection | 5/6 | 0/6 | 0/6 | 0/6 |

### By polarity

| Polarity | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |
|---|---:|---:|---:|---:|
| @negative | 10/11 | 0/11 | 0/11 | 0/11 |
| @positive | 25/27 | 0/27 | 0/27 | 0/27 |

### Contrastive pairs

| Pair | Contrast | Parser both exact | Parser distinct | Reverse surface both | Roundtrip both exact |
|---|---|---:|---:|---:|---:|
| owner_identity | owner | True | True | False | False |
| polarity | polarity | True | True | False | False |
| relation | relation | True | True | False | False |
| constraint_color | color | True | True | False | False |

### Error examples (first 8 per class)

- `reverse_realizer_error` `seen_01`: input=`alice has 7 books.`; greedy=`contains contains contains house contains not contains house house contains house contains house contains house contains contains house contains house contains house contains house contains house contains house contains house contains house`; mismatch=33; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_02`: input=`bob does not own 6 cups.`; greedy=`in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in`; mismatch=35; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_03`: input=`the jar contains 8 pens.`; greedy=`house house contains house contains contains house contains house contains house contains house with house contains contains house contains house house contains house house house house contains house contains house house contains`; mismatch=32; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_04`: input=`the shelf does not hold 5 stones.`; greedy=`in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in in`; mismatch=36; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_05`: input=`there are 6 coins with carol.`; greedy=`6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6 6`; mismatch=3; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_06`: input=`there are 8 apples in the crate.`; greedy=`8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8 8`; mismatch=4; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_07`: input=`how many apples does david have?`; greedy=`david david apples contains david apples contains apples contains david david david apples apples 2 house contains 2 house emma house contains contains house 2 house contains house david emma blue house`; mismatch=24; parser_hybrid=True; roundtrip_hybrid=False.
- `reverse_realizer_error` `seen_08`: input=`who has 5 stones?`; greedy=`house house house 5 house emma house emma house 5 house 5 house house 5 house 5 house 5 house 5 house 6 house 5 house 5 house house 5 house with`; mismatch=24; parser_hybrid=True; roundtrip_hybrid=False.
- `parser_semantic_error` `oov_07`: input=`which cupboard encases 31 ribbons?`; greedy=`31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31`; mismatch=2; parser_hybrid=False; roundtrip_hybrid=False.
- `parser_semantic_error` `oov_08`: input=`which trolley does not encase 37 pebbles?`; greedy=`house house house house house house house house house house house house house house house house house house house house house house house house house house house house house house house house`; mismatch=36; parser_hybrid=False; roundtrip_hybrid=False.
- `parser_semantic_error` `infl_06`: input=`which cupboard houses 31 ribbons?`; greedy=`31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31 31`; mismatch=2; parser_hybrid=False; roundtrip_hybrid=False.

## Checkpoint: NEXUS-116R1-composed

- Version: `NEXUS-116R1`; step: `256`; integrity before/after: `True`.

### Component metrics

| Metric | Value | Total |
|---|---:|---:|
| Parser original exact | 8 | 38 |
| Parser hybrid structural exact | 35 | 38 |
| Reverse greedy surface faithful | 11 | 38 |
| Roundtrip hybrid exact after greedy | 38 | 38 |
| Roundtrip original exact after greedy | 8 | 38 |
| Beam surface faithful any | 25 | 38 |
| Beam roundtrip hybrid exact any | 38 | 38 |
| Beam roundtrip original exact any | 8 | 38 |

### Component error attribution

- `{'reverse_realizer_error': 24, 'match': 11, 'parser_semantic_error': 3}`.

### By category

| Category | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |
|---|---:|---:|---:|---:|
| contrast_color_constraint_color | 2/2 | 2/2 | 2/2 | 2/2 |
| contrast_owner_owner_identity | 2/2 | 0/2 | 2/2 | 2/2 |
| contrast_polarity_polarity | 2/2 | 0/2 | 2/2 | 2/2 |
| contrast_relation_relation | 2/2 | 0/2 | 2/2 | 2/2 |
| fresh_oov_predicates | 6/8 | 0/8 | 8/8 | 8/8 |
| fresh_seen_lexicon | 8/8 | 4/8 | 8/8 | 8/8 |
| fresh_unseen_entities | 8/8 | 5/8 | 8/8 | 8/8 |
| fresh_unseen_inflection | 5/6 | 0/6 | 6/6 | 6/6 |

### By polarity

| Polarity | Parser hybrid | Reverse surface | Roundtrip hybrid | Beam roundtrip hybrid |
|---|---:|---:|---:|---:|
| @negative | 10/11 | 3/11 | 11/11 | 11/11 |
| @positive | 25/27 | 8/27 | 27/27 | 27/27 |

### Contrastive pairs

| Pair | Contrast | Parser both exact | Parser distinct | Reverse surface both | Roundtrip both exact |
|---|---|---:|---:|---:|---:|
| owner_identity | owner | True | True | False | True |
| polarity | polarity | True | True | False | True |
| relation | relation | True | True | False | True |
| constraint_color | color | True | True | True | True |

### Error examples (first 8 per class)

- `reverse_realizer_error` `seen_01`: input=`alice has 7 books.`; greedy=`alice possesses 7 books`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `seen_02`: input=`bob does not own 6 cups.`; greedy=`bob does not have 6 cups`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `seen_03`: input=`the jar contains 8 pens.`; greedy=`the jar holds 8 pens`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `seen_08`: input=`who has 5 stones?`; greedy=`who owns 5 stones`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `unseen_01`: input=`soren has 31 stickers.`; greedy=`soren possesses 31 stickers`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `unseen_03`: input=`the cupboard contains 31 ribbons.`; greedy=`the cupboard holds 31 ribbons`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `unseen_07`: input=`which cupboard contains 37 stickers?`; greedy=`which cupboard holds 37 stickers`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `reverse_realizer_error` `oov_01`: input=`soren grasps 31 stickers.`; greedy=`soren possesses 31 stickers`; mismatch=2; parser_hybrid=True; roundtrip_hybrid=True.
- `parser_semantic_error` `oov_07`: input=`which cupboard encases 31 ribbons?`; greedy=`which cupboard holds 31 ribbons`; mismatch=2; parser_hybrid=False; roundtrip_hybrid=True.
- `parser_semantic_error` `oov_08`: input=`which trolley does not encase 37 pebbles?`; greedy=`which trolley does not hold 37 pebbles`; mismatch=2; parser_hybrid=False; roundtrip_hybrid=True.
- `parser_semantic_error` `infl_06`: input=`which cupboard houses 31 ribbons?`; greedy=`which cupboard holds 31 ribbons`; mismatch=2; parser_hybrid=False; roundtrip_hybrid=True.

## Scope note

This is an inference-only component diagnostic on frozen historical checkpoints. It distinguishes parser-frame semantics, reverse/realizer surface fidelity and composed roundtrip behavior; it does not use loss/gradient curves as evidence, does not train, does not modify checkpoints and does not establish general language competence. Promotion remains NONE.

