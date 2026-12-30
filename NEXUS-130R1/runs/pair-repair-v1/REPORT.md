# NEXUS-130R1 — DIAGNOSTIC

Production promotion — none.
Pair-invariance causal repair with fresh prepared split; frozen NEXUS-115 source; fresh NEXUS-130R1 checkpoints; no historical modification.
Teacher calls — 0; local training updates — 1280.

## Fresh split

- Study cases: `368`; development cases: `152`; exam cases: `152`.
- Skipped templates: `{'development': ['6'], 'exam': ['6']}`.
- Cause: template 6 finite surface pool was exhausted by NEXUS-115, NEXUS-116 and NEXUS-116R1; NEXUS-130R1 records and skips it.

## Arms

| Arm | Description | Selected step | Dev parse | Dev novel parse | Dev faithful | Exam parse | Exam beam faithful | Failed gates |
|---|---|---:|---:|---:|---:|---:|---|---|
| A | bug_original: random parse batch + buggy adjacent paired_indices invariance | 256 | 144/152 | 8 | 38 | 144/152 | 102/144 seen, 7/8 novel | `['realize_beam_faithful']` |
| B | no_invariance: random parse batch, invariance weight 0 | 256 | 144/152 | 8 | 38 | 144/152 | 102/144 seen, 6/8 novel | `['realize_beam_faithful']` |
| C | correct_pairs: paired batch, correct positive/negative pair invariance | 256 | 144/152 | 8 | 40 | 144/152 | 103/144 seen, 6/8 novel | `['realize_beam_faithful']` |
| D | deranged_pairs: paired batch, mismatched positive/negative partners | 256 | 144/152 | 8 | 40 | 144/152 | 103/144 seen, 6/8 novel | `['realize_beam_faithful']` |
| E | paired_no_invariance: paired batch, invariance weight 0 | 256 | 144/152 | 8 | 40 | 144/152 | 103/144 seen, 6/8 novel | `['realize_beam_faithful']` |

## Pair-invariance interpretation

- A vs B (random batch) isolates buggy invariance vs no invariance under matched sampling.
- C vs D (paired batch) isolates correct vs deranged partners under matched batch.
- C vs E (paired batch) isolates correct invariance vs no invariance under matched batch.
- B vs C changes both invariance and batch construction; not a pure causal contrast.

## Arm: A

- bug_original: random parse batch + buggy adjacent paired_indices invariance.
- Selected checkpoint step `256` sha256 `f0970c21d7a5330c0b4ca84fdad2415b97007ecedc50233760f62995f4361c2b`.
- Exam parse exact `144/152`; novel `8`; beam faithful `102/144 seen, 7/8 novel`.
- Gates failed: `['realize_beam_faithful']`.

## Arm: B

- no_invariance: random parse batch, invariance weight 0.
- Selected checkpoint step `256` sha256 `02ffae3681914f4cfa4511946086da775464a38d9b0c821531713587f2c1fb19`.
- Exam parse exact `144/152`; novel `8`; beam faithful `102/144 seen, 6/8 novel`.
- Gates failed: `['realize_beam_faithful']`.

## Arm: C

- correct_pairs: paired batch, correct positive/negative pair invariance.
- Selected checkpoint step `256` sha256 `51e39937d7883280584f0cce34f3ca0e572b32e90ec48a8f2db1a99bb00cf9ad`.
- Exam parse exact `144/152`; novel `8`; beam faithful `103/144 seen, 6/8 novel`.
- Gates failed: `['realize_beam_faithful']`.

## Arm: D

- deranged_pairs: paired batch, mismatched positive/negative partners.
- Selected checkpoint step `256` sha256 `9c93062049dd5044bac9a8e9c36521bb7e203bb62b3764d9eecc7c913358804c`.
- Exam parse exact `144/152`; novel `8`; beam faithful `103/144 seen, 6/8 novel`.
- Gates failed: `['realize_beam_faithful']`.

## Arm: E

- paired_no_invariance: paired batch, invariance weight 0.
- Selected checkpoint step `256` sha256 `2bda9f81a34d9041270bb50313c8f0fbbd661927beba15024d2d89ccd9d87784`.
- Exam parse exact `144/152`; novel `8`; beam faithful `103/144 seen, 6/8 novel`.
- Gates failed: `['realize_beam_faithful']`.

## Scope note

Fresh split excludes NEXUS-115/NEXUS-116/NEXUS-116R1 prepared surfaces; template 6 is exhausted and skipped. Historical checkpoints remain frozen; only NEXUS-130R1 arms are trained. Promotion remains NONE.

