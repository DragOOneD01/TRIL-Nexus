# NEXUS-116R2R1 — EVALUATION_ONLY

Production promotion — none.
Evaluation-only audit of the frozen NEXUS-116R1 checkpoint; zero neural updates; strict metric preserved unchanged.
Source fit dir — `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-116R1\runs\composed-v1`.
Core unchanged — `True`; external teacher calls — 0.
Human audit — **PENDING** (`human-audit.json` / `human-audit.csv`).

## Strict metric (original, unchanged)

| Bucket | Strict faithful | Total | Rate |
|---|---:|---:|---:|
| Seen | 103 | 152 | 0.6776 |
| Novel | 7 | 8 | 0.8750 |
| Overall | 110 | 160 | 0.6875 |

## Independent schema-oracle metric (evaluation-only)

| Bucket | Schema faithful | Total | Rate |
|---|---:|---:|---:|
| Seen | 152 | 152 | 1.0000 |
| Novel | 7 | 8 | 0.8750 |
| Overall | 159 | 160 | 0.9938 |

Strict-rejected but schema-ok: seen 49, novel 0. The strict metric is **not** replaced by this oracle.

## Semantic contrast suite

Passed: 20/20; failed: 0.

## Audit sheet

Items prepared: 57 (novel 8, seen rejected by strict 49, novel failures 1).

### Novel candidates (all 8)

| ID | Gold | Selected candidate | Strict | Schema | Frame mismatch |
|---|---|---|---:|---:|---:|
| novel-00 | there are not 7 stones in the basket. | there are not 7 stones in the basket | True | True | 0 |
| novel-01 | there are not 5 cups in the box. | there are not 5 cups in the box | True | True | 0 |
| novel-02 | there are not 3 cups in the basket. | there are not 3 cups in the basket | True | True | 0 |
| novel-03 | there are not 2 pens in the jar. | there are not 2 pens in the jar | True | True | 0 |
| novel-04 | there are not 3 stones in the jar. | there are not 3 stones in the jar | True | True | 0 |
| novel-05 | there are not 3 pens in the crate. | there are not 3 pens in the crate | True | True | 0 |
| novel-06 | there are not 3 apples in the box. | there are 3 apples in not box | False | False | 1 |
| novel-07 | there are not 7 books in the shelf. | there are not 7 books in the shelf | True | True | 0 |

### Seen rows rejected by strict metric (49)

| ID | Gold | Candidate | Frame mismatch | Schema oracle |
|---|---|---|---:|---:|
| seen-rejected-00 | alice keeps 3 apples. | alice possesses 3 apples | 2 | True |
| seen-rejected-01 | emma keeps 4 pens. | emma possesses 4 pens | 2 | True |
| seen-rejected-02 | emma keeps 8 coins. | emma possesses 8 coins | 2 | True |
| seen-rejected-03 | alice keeps 7 pens. | alice possesses 7 pens | 2 | True |
| seen-rejected-04 | alice keeps 4 pens. | alice possesses 4 pens | 2 | True |
| seen-rejected-05 | alice keeps 4 stones. | alice possesses 4 stones | 2 | True |
| seen-rejected-06 | emma keeps 8 stones. | emma possesses 8 stones | 2 | True |
| seen-rejected-07 | alice keeps 2 coins. | alice possesses 2 coins | 2 | True |
| seen-rejected-08 | who keeps 4 stones? | who owns 4 stones | 2 | True |
| seen-rejected-09 | who keeps 7 apples? | who owns 7 apples | 2 | True |
| seen-rejected-10 | who keeps 8 books? | who owns 8 books | 2 | True |
| seen-rejected-11 | who keeps 6 stones? | who owns 6 stones | 2 | True |
| seen-rejected-12 | who keeps 6 apples? | who owns 6 apples | 2 | True |
| seen-rejected-13 | who keeps 7 coins? | who owns 7 coins | 2 | True |
| seen-rejected-14 | who keeps 2 stones? | who owns 2 stones | 2 | True |
| seen-rejected-15 | who keeps 1 coins? | who owns 1 coins | 2 | True |
| seen-rejected-16 | the shelf houses 5 stones. | the shelf holds 5 stones | 2 | True |
| seen-rejected-17 | the shelf stores 6 apples. | the shelf holds 6 apples | 2 | True |
| seen-rejected-18 | the crate stores 6 pens. | the crate holds 6 pens | 2 | True |
| seen-rejected-19 | the shelf houses 1 pens. | the shelf holds 1 pens | 2 | True |
| seen-rejected-20 | the basket houses 3 stones. | the basket holds 3 stones | 2 | True |
| seen-rejected-21 | the bag stores 4 pens. | the bag holds 4 pens | 2 | True |
| seen-rejected-22 | the shelf stores 2 books. | the shelf holds 2 books | 2 | True |
| seen-rejected-23 | the shelf stores 3 coins. | the shelf holds 3 coins | 2 | True |
| seen-rejected-24 | which basket houses 5 pens? | which basket holds 5 pens | 2 | True |
| seen-rejected-25 | which box stores 1 apples? | which box holds 1 apples | 2 | True |
| seen-rejected-26 | which shelf stores 7 pens? | which shelf holds 7 pens | 2 | True |
| seen-rejected-27 | which crate houses 6 stones? | which crate holds 6 stones | 2 | True |
| seen-rejected-28 | which shelf houses 6 apples? | which shelf holds 6 apples | 2 | True |
| seen-rejected-29 | which bag stores 5 cups? | which bag holds 5 cups | 2 | True |
| seen-rejected-30 | which shelf houses 7 cups? | which shelf holds 7 cups | 2 | True |
| seen-rejected-31 | which box stores 6 cups? | which box contains 6 cups | 2 | True |
| seen-rejected-32 | which red shelf houses 1 books? | which red shelf holds 1 books | 2 | True |
| seen-rejected-33 | which red jar stores 4 apples? | which red jar contains 4 apples | 2 | True |
| seen-rejected-34 | which red crate houses 7 apples? | which red crate contains 7 apples | 2 | True |
| seen-rejected-35 | which red shelf houses 2 stones? | which red shelf contains 2 stones | 2 | True |
| seen-rejected-36 | which red basket stores 5 stones? | which red basket contains 5 stones | 2 | True |
| seen-rejected-37 | which blue basket stores 5 pens? | which blue basket contains 5 pens | 2 | True |
| seen-rejected-38 | which blue basket houses 3 stones? | which blue basket contains 3 stones | 2 | True |
| seen-rejected-39 | which blue bag houses 8 coins? | which blue bag contains 8 coins | 2 | True |
| seen-rejected-40 | which red basket does not house 8 coins? | which red basket does not contain 8 coins | 2 | True |
| seen-rejected-41 | which worker keeps 2 pens? | which worker owns 2 pens | 2 | True |
| seen-rejected-42 | which child keeps 3 coins? | which child owns 3 coins | 2 | True |
| seen-rejected-43 | which worker keeps 5 pens? | which worker owns 5 pens | 2 | True |
| seen-rejected-44 | which worker keeps 2 apples? | which worker owns 2 apples | 2 | True |
| seen-rejected-45 | which worker keeps 1 books? | which worker has 1 books | 2 | True |
| seen-rejected-46 | which child keeps 2 pens? | which child owns 2 pens | 2 | True |
| seen-rejected-47 | which worker keeps 2 stones? | which worker owns 2 stones | 2 | True |
| seen-rejected-48 | which child keeps 3 pens? | which child owns 3 pens | 2 | True |

### Novel failure analysis

- **novel-06**: gold `there are not 3 apples in the box.`, selected `there are 3 apples in not box` (strict=False, schema=False).
  - score=-1.6410, exact=False, frame_mismatch=1, path=base+edit: `there are 3 apples in not box`
  - score=-1.7861, exact=False, frame_mismatch=0, path=base+edit: `there are 3 apples in not the`
  - score=-1.9865, exact=False, frame_mismatch=2, path=base+edit: `there are not 3 apples`
  - score=-2.3729, exact=False, frame_mismatch=2, path=base+edit: `there are in 3 apples`
  - score=-6.5713, exact=False, frame_mismatch=3, path=base+edit: `there are not 3 apples with`
  - score=-7.2354, exact=False, frame_mismatch=3, path=base+edit: `there are not 3 apples with box`
  - score=-7.3672, exact=False, frame_mismatch=1, path=base+edit: `there are not 3 apples in`

## Human audit

Human review is pending on all 8 novel candidates and all 49 seen rows rejected by the strict metric. Fill `human_label` with ACCEPT/REJECT and `human_notes` in `human-audit.json` or edit `human-audit.csv`. The authored schema oracle is an evaluation-only test oracle for this synthetic corpus, not human adjudication.

Promotion remains none.
