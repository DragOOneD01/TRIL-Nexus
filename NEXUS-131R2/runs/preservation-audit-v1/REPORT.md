# NEXUS-131R2 — DIAGNOSTIC

Production promotion — none.
Semantic Information Preservation Audit: parser vs internal representation vs reverse/realizer; frozen checkpoints; fresh contrastive relation probes; no training, no loss/gradient evidence, no inference synonym dictionary.
Teacher calls — 0; training updates — 0.

## Audit scope

- Probes: `22`; relation contrast pairs: `7`; beam width: `8`.
- The explicit fine-relation vocabulary is evaluation-only; it never enters parser/mask/realizer inference. Human semantic audit remains pending.
- Roundtrip hybrid exact is reported as internal consistency only, not semantic fidelity.

## Checkpoint: NEXUS-115-parse

- Version: `NEXUS-115`; step: `512`; integrity before/after: `True`; core unchanged: `True`.

| Audit metric | Value | Total |
|---|---:|---:|
| Parser original contract exact | 2 | 22 |
| Parser hybrid contract exact | 22 | 22 |
| Contract pair distinctions represented by parser | 0 | 7 |
| Greedy surface faithful (mismatch <= 1) | 0 | 22 |
| Greedy lexeme preserved | 6 | 22 |
| Greedy fine-relation preserved (audit rubric) | 0 | 22 |
| Greedy roundtrip hybrid contract exact | 0 | 22 |
| Beam fine-relation preserved any (audit rubric) | 1 | 22 |
| Beam roundtrip hybrid exact any | 0 | 22 |
| Error classes | `{'semantic_information_loss_under_audit_rubric': 22}` | |

### Relation pairs

| Pair | Contract | Fine left/right | Parser distinct | Greedy left/right | Fine preserved left/right | Both fine | Both roundtrip |
|---|---|---|---:|---|---:|---:|---:|
| own_vs_keep | @possession | ownership/keeping | False | `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| own_vs_grasp | @possession | ownership/physical_contact | False | `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| grasp_vs_hold | @possession | physical_contact/holding | False | `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| keep_vs_hold | @possession | keeping/holding | False | `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house contains house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| contain_vs_store | @containment | containment/storage | False | `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| contain_vs_house | @containment | containment/housing | False | `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |
| contain_vs_enclose | @containment | containment/enclosure | False | `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` / `house house contains house contains contains house contains house contains house contains house with house contains contains house contains house contains contains house house contains house contains house contains house contains house` | False/False | False | False |

### By category

| Category | Parser hybrid | Greedy fine | Greedy lexeme | Roundtrip hybrid |
|---|---:|---:|---:|---:|
| inflection_control | 1/1 | 0/1 | 0/1 | 0/1 |
| oov_control | 1/1 | 0/1 | 0/1 | 0/1 |
| pair_contain_vs_enclose | 2/2 | 0/2 | 1/2 | 0/2 |
| pair_contain_vs_house | 2/2 | 0/2 | 1/2 | 0/2 |
| pair_contain_vs_store | 2/2 | 0/2 | 1/2 | 0/2 |
| pair_grasp_vs_hold | 2/2 | 0/2 | 0/2 | 0/2 |
| pair_keep_vs_hold | 2/2 | 0/2 | 0/2 | 0/2 |
| pair_own_vs_grasp | 2/2 | 0/2 | 0/2 | 0/2 |
| pair_own_vs_keep | 2/2 | 0/2 | 0/2 | 0/2 |
| seen_control | 2/2 | 0/2 | 1/2 | 0/2 |
| unseen_control | 4/4 | 0/4 | 2/4 | 0/4 |

### Examples of semantic loss despite contract roundtrip


## Checkpoint: NEXUS-115-reverse

- Version: `NEXUS-115`; step: `512`; integrity before/after: `True`; core unchanged: `True`.

| Audit metric | Value | Total |
|---|---:|---:|
| Parser original contract exact | 2 | 22 |
| Parser hybrid contract exact | 22 | 22 |
| Contract pair distinctions represented by parser | 0 | 7 |
| Greedy surface faithful (mismatch <= 1) | 1 | 22 |
| Greedy lexeme preserved | 1 | 22 |
| Greedy fine-relation preserved (audit rubric) | 3 | 22 |
| Greedy roundtrip hybrid contract exact | 22 | 22 |
| Beam fine-relation preserved any (audit rubric) | 14 | 22 |
| Beam roundtrip hybrid exact any | 22 | 22 |
| Error classes | `{'match': 3, 'semantic_information_loss_under_audit_rubric': 19}` | |

### Relation pairs

| Pair | Contract | Fine left/right | Parser distinct | Greedy left/right | Fine preserved left/right | Both fine | Both roundtrip |
|---|---|---|---:|---|---:|---:|---:|
| own_vs_keep | @possession | ownership/keeping | False | `mira possesses 43 gems` / `mira possesses 43 gems` | True/False | False | True |
| own_vs_grasp | @possession | ownership/physical_contact | False | `mira possesses 43 gems` / `mira possesses 43 gems` | True/False | False | True |
| grasp_vs_hold | @possession | physical_contact/holding | False | `mira possesses 43 gems` / `mira possesses 43 gems` | False/False | False | True |
| keep_vs_hold | @possession | keeping/holding | False | `mira possesses 43 gems` / `mira possesses 43 gems` | False/False | False | True |
| contain_vs_store | @containment | containment/storage | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |
| contain_vs_house | @containment | containment/housing | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |
| contain_vs_enclose | @containment | containment/enclosure | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |

### By category

| Category | Parser hybrid | Greedy fine | Greedy lexeme | Roundtrip hybrid |
|---|---:|---:|---:|---:|
| inflection_control | 1/1 | 0/1 | 0/1 | 1/1 |
| oov_control | 1/1 | 0/1 | 0/1 | 1/1 |
| pair_contain_vs_enclose | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_contain_vs_house | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_contain_vs_store | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_grasp_vs_hold | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_keep_vs_hold | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_own_vs_grasp | 2/2 | 1/2 | 0/2 | 2/2 |
| pair_own_vs_keep | 2/2 | 1/2 | 0/2 | 2/2 |
| seen_control | 2/2 | 0/2 | 0/2 | 2/2 |
| unseen_control | 4/4 | 1/4 | 1/4 | 4/4 |

### Examples of semantic loss despite contract roundtrip

- `own_vs_keep_right`: `mira keeps 43 gems.` -> `mira possesses 43 gems`; gold fine=`keeping`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `own_vs_grasp_right`: `mira grasps 43 gems.` -> `mira possesses 43 gems`; gold fine=`physical_contact`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `grasp_vs_hold_left`: `mira grasps 43 gems.` -> `mira possesses 43 gems`; gold fine=`physical_contact`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `grasp_vs_hold_right`: `mira holds 43 gems.` -> `mira possesses 43 gems`; gold fine=`holding`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `keep_vs_hold_left`: `mira keeps 43 gems.` -> `mira possesses 43 gems`; gold fine=`keeping`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `keep_vs_hold_right`: `mira holds 43 gems.` -> `mira possesses 43 gems`; gold fine=`holding`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_store_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_store_right`: `the cask stores 47 beans.` -> `the cask holds 47 beans`; gold fine=`storage`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_house_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_house_right`: `the cask houses 47 beans.` -> `the cask holds 47 beans`; gold fine=`housing`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_enclose_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_enclose_right`: `the cask encloses 47 beans.` -> `the cask holds 47 beans`; gold fine=`enclosure`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.

## Checkpoint: NEXUS-116R1-composed

- Version: `NEXUS-116R1`; step: `256`; integrity before/after: `True`; core unchanged: `True`.

| Audit metric | Value | Total |
|---|---:|---:|
| Parser original contract exact | 2 | 22 |
| Parser hybrid contract exact | 22 | 22 |
| Contract pair distinctions represented by parser | 0 | 7 |
| Greedy surface faithful (mismatch <= 1) | 1 | 22 |
| Greedy lexeme preserved | 1 | 22 |
| Greedy fine-relation preserved (audit rubric) | 3 | 22 |
| Greedy roundtrip hybrid contract exact | 22 | 22 |
| Beam fine-relation preserved any (audit rubric) | 14 | 22 |
| Beam roundtrip hybrid exact any | 22 | 22 |
| Error classes | `{'match': 3, 'semantic_information_loss_under_audit_rubric': 19}` | |

### Relation pairs

| Pair | Contract | Fine left/right | Parser distinct | Greedy left/right | Fine preserved left/right | Both fine | Both roundtrip |
|---|---|---|---:|---|---:|---:|---:|
| own_vs_keep | @possession | ownership/keeping | False | `mira possesses 43 gems` / `mira possesses 43 gems` | True/False | False | True |
| own_vs_grasp | @possession | ownership/physical_contact | False | `mira possesses 43 gems` / `mira possesses 43 gems` | True/False | False | True |
| grasp_vs_hold | @possession | physical_contact/holding | False | `mira possesses 43 gems` / `mira possesses 43 gems` | False/False | False | True |
| keep_vs_hold | @possession | keeping/holding | False | `mira possesses 43 gems` / `mira possesses 43 gems` | False/False | False | True |
| contain_vs_store | @containment | containment/storage | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |
| contain_vs_house | @containment | containment/housing | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |
| contain_vs_enclose | @containment | containment/enclosure | False | `the cask holds 47 beans` / `the cask holds 47 beans` | False/False | False | True |

### By category

| Category | Parser hybrid | Greedy fine | Greedy lexeme | Roundtrip hybrid |
|---|---:|---:|---:|---:|
| inflection_control | 1/1 | 0/1 | 0/1 | 1/1 |
| oov_control | 1/1 | 0/1 | 0/1 | 1/1 |
| pair_contain_vs_enclose | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_contain_vs_house | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_contain_vs_store | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_grasp_vs_hold | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_keep_vs_hold | 2/2 | 0/2 | 0/2 | 2/2 |
| pair_own_vs_grasp | 2/2 | 1/2 | 0/2 | 2/2 |
| pair_own_vs_keep | 2/2 | 1/2 | 0/2 | 2/2 |
| seen_control | 2/2 | 0/2 | 0/2 | 2/2 |
| unseen_control | 4/4 | 1/4 | 1/4 | 4/4 |

### Examples of semantic loss despite contract roundtrip

- `own_vs_keep_right`: `mira keeps 43 gems.` -> `mira possesses 43 gems`; gold fine=`keeping`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `own_vs_grasp_right`: `mira grasps 43 gems.` -> `mira possesses 43 gems`; gold fine=`physical_contact`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `grasp_vs_hold_left`: `mira grasps 43 gems.` -> `mira possesses 43 gems`; gold fine=`physical_contact`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `grasp_vs_hold_right`: `mira holds 43 gems.` -> `mira possesses 43 gems`; gold fine=`holding`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `keep_vs_hold_left`: `mira keeps 43 gems.` -> `mira possesses 43 gems`; gold fine=`keeping`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `keep_vs_hold_right`: `mira holds 43 gems.` -> `mira possesses 43 gems`; gold fine=`holding`, generated classes=`['ownership']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_store_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_store_right`: `the cask stores 47 beans.` -> `the cask holds 47 beans`; gold fine=`storage`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_house_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_house_right`: `the cask houses 47 beans.` -> `the cask holds 47 beans`; gold fine=`housing`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_enclose_left`: `the cask contains 47 beans.` -> `the cask holds 47 beans`; gold fine=`containment`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.
- `contain_vs_enclose_right`: `the cask encloses 47 beans.` -> `the cask holds 47 beans`; gold fine=`enclosure`, generated classes=`['holding']`, lexeme_preserved=False, roundtrip_hybrid=True.

## Scope note

This audit separates parser contract accuracy, representational capacity of Semantic Contract v2, reverse/realizer lexical/fine-relation preservation, and contract roundtrip consistency. The evaluation-only fine-relation rubric is not an inference synonym dictionary; human semantic audit remains pending. No checkpoint is modified; no training; promotion remains NONE.

