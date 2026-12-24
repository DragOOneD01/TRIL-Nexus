# TRIL-Nexus Experiments and Results

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

This document summarizes the recent language research line (NEXUS-107 through
NEXUS-116R2R1) and points to the versioned source and report artifacts.

All numbers below are **diagnostic research results**. They are not a production
promotion. The strict faithful realization metric remains the primary gate;
`promotion` remains `NONE`.

## Version overview

| Version | Main change | Diagnostic result | Key source |
|---|---|---|---|
| NEXUS-107 / 107R2 | Factorized semantic translator with `intent`, `relation`, `structure`, copy/binding | 132/132 on narrow seen-template/unseen-vocabulary split | `NEXUS-107/model107.py` |
| NEXUS-108 / 108R1 | Added polarity and held-out factor combinations; flat vs factorized comparison | Factorized 120/160; novel 0/40; flat 111/160 | `NEXUS-108/model108.py` |
| NEXUS-109 / 109R1 | Balanced 15/16 factorial study with matched polarity pairs and invariance objectives | Dev parse plateau 149/160; novel parse 0/10 | `NEXUS-109/model109.py` |
| NEXUS-110 | Entity masking, factor-specific attention, contrastive/invariance losses | Parse 160/160 including 10/10 novel parse; novel realization 0/10 | `NEXUS-110/model110.py` |
| NEXUS-111 / 111R1 | Staged parse→reverse training with frozen parser verifier and parser-guided beam | Active parse 160/160; parser-verified beam recovered novel candidates, but verifier accepted malformed strings | `NEXUS-111R1/model111r1.py` |
| NEXUS-112 | Evaluation-only audit of NEXUS-111R1 | Identified container-type contract gap, out-of-contract overconfidence, predicate OOV failure and missing multi-frame/context interfaces | `NEXUS-112/audit112.py` |
| NEXUS-113 / 113R1 | Semantic Contract v2 generic `(attribute, value)` constraints and `@which_entity`; isolated verifier and split arms | Exposed relation confound and malformed parser exploits; shifted split achieved parse 160/160 but novel realization 0/8 | `NEXUS-113/model113.py` |
| NEXUS-114 / 114R1 | Layered epistemic audit reusing real frozen native-core evidence statuses | State separation passed diagnostic probes; core unchanged | `NEXUS-114R1/epistemic114r1.py` |
| NEXUS-115 | Open-predicate/morphology: mask only argument roles, preserve OOV predicate shape and char n-grams | Parse 152/160, novel parse 8/8; unseen inflection parse 40/48; unseen open lexemes 6/8; beam faithful 105/160, novel 1/8 | `NEXUS-115/model115.py` |
| NEXUS-116 / 116R1 | Mutual-learning attempt deferred; decomposed faithful realization: positive base + learned polarity edit | Parse 152/160, novel 8/8; beam verified 159/160; beam faithful 110/160, novel 7/8 | `NEXUS-116R1/realizer116.py` |
| NEXUS-116R2 / 116R2R1 | Evaluation-only post-hoc audit of frozen NEXUS-116R1 | Strict faithful unchanged 110/160 (novel 7/8); schema oracle 159/160 (novel 7/8); 20/20 semantic contrasts; 57-item human audit pending | `NEXUS-116R2R1/audit116r2r1.py` |

## Current diagnostic snapshot

| Artifact | Parse exact | Novel parse | Strict faithful realization | Notes |
|---|---:|---:|---:|---|
| NEXUS-115 checkpoint | 152/160 | 8/8 | 105/160 (novel 1/8) | open predicates + morphology |
| NEXUS-116R1 checkpoint | 152/160 | 8/8 | 110/160 (novel 7/8) | decomposed base + polarity edit |
| NEXUS-116R2R1 audit | 152/160 | 8/8 | 110/160 strict; 159/160 schema oracle | 20/20 contrasts; human audit pending |

### Strict vs schema oracle (NEXUS-116R2R1)

The strict metric is defined with `frame mismatch <= 1` and was preserved
unchanged from NEXUS-116R1:

- seen: 103/152 (67.8%);
- novel: 7/8 (87.5%);
- overall: 110/160 (68.75%).

The schema oracle is an authored evaluation-only test oracle for the synthetic
corpus. It accepts licensed corpus verb alternants such as
`has/owns/possesses`, `contains/holds` and `stores` variants, while contrast
tests reject semantic changes (`has/wants`, quantity, polarity, owner, item,
relation, type/color and order changes). Results:

- seen: 152/152;
- novel: 7/8;
- overall: 159/160 (99.38%);
- all 49 seen strict rejections are schema-valid licensed verb alternations
  with `frame_mismatch = 2`;
- semantic contrast suite: 20/20 passed.

The schema oracle does **not** replace independent human adjudication. It is a
diagnostic test oracle with its own authored rules and must be validated by the
57-item human audit before being used as final evidence.

### Remaining novel failure

`novel-06`:

- gold: `there are not 3 apples in the box.`
- selected candidate: `there are 3 apples in not box`
- strict: false; schema: false.

The beam contained only malformed or mismatched candidates; none produced the
correct negative template. This is a real remaining realization failure caused
by negation positioning and determiner handling in the base+edit chain.

## Reproduction and provenance

- Run folders under `runs/` contain versioned diagnostics, checkpoints,
  journals and reports. The public research snapshot includes the pinned
  non-sealed run artifacts required by the integrity-checked runtime and current
  audit, as recorded in the release manifest; sealed/custodian/
  evaluator-private material, logs, archives, credentials and personal paths
  remain excluded.
- Each version's `README.md` records its exact owner-run command, scope,
  constraints and results.
- Training and examination are always started locally by the owner; coding
  agents do not execute training or exam commands.
- Example evaluation-only audit command for NEXUS-116R2R1 (requires a local
  NEXUS-116R1 run folder):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R1\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-116R1\runs\composed-v1 --out .\NEXUS-116R2R1\runs\audit-v1
```

## Reading the results honestly

- **Do not compare NEXUS-107's 132/132 directly with 108/109+ as equivalent.**
  NEXUS-107 used a simpler split where all templates were seen and only role
  vocabulary was unseen.
- Parse performance and realization performance are separate claims. Successful
  native execution does not by itself certify semantic correctness.
- Parser-verified beams can recover candidates, but over-acceptance of malformed
  strings is a real failure mode that prompted Semantic Contract v2 and the
  epistemic/conflict audit.
- Novel realization improved from 1/8 in NEXUS-115 to 7/8 in NEXUS-116R1, but
  the single failure and weak reverse scores on some correct novel candidates
  remain open research issues.
- Current promotion status is `NONE`; no result in this line should be
  described as general natural-language competence or production readiness.
