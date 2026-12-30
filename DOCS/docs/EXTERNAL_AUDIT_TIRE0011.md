# Independent Evaluation Audit — `tire0011/tril-nexus-evaluation`

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

**Audit date:** 2026-12-29  
**Audit nature:** read-only source/report inspection of the external evaluation
repository. No external code was executed, no checkpoint was retrained, no
upstream source was modified, and no finding below is a new experimental PASS.

**External repository:** <https://github.com/tire0011/tril-nexus-evaluation>  
**Upstream commit pinned by the external evaluation:**
`91e14de5a00123b599ab3a6c4228b9351dd6d887` (2026-12-25)  
**Current upstream provenance-fix commit:**
`9f7b6c44c44ffafa1aca1590526f924d7aa84767` (2026-12-29)

The external evaluation is an independent, read-only technical assessment of
the public TRIL-Nexus snapshot. It contains reports, harnesses, frozen tests,
evidence JSON/JSONL, isolated experimental code under `experiment/`, and
reproduction scripts. Its own code is MIT-licensed; the upstream TRIL-Nexus
project remains AGPL-3.0-only. No external code should be copied into the
public TRIL-Nexus tree without attribution/provenance review.

## 1. Executive summary

The external evaluation is useful for three different purposes:

1. **Independent reproduction and criticism of the current baseline.** It
   reproduced the documented NEXUS-115 / NEXUS-116R1 language metrics from
   SHA-256-verified checkpoints and tested the native VM, memory and HLR core
   independently. It also identifies real architectural limitations:
   the learned language line is not wired into the native dialogue loop, and
   the full Engine import chain pulls undeclared `spacy`/`transformers`
   dependencies.
2. **A concrete inference-time fix for unseen-entity binding (Phase 3).**
   Dynamic entity masking raises unseen-entity parsing from 1/22 to 22/22 on
   their frozen NEXUS-115 test set without retraining or new parameters. It is
   directly relevant to future generalization work, but it must be adapted
   carefully to preserve TRIL's OOV-predicate character-n-gram path.
3. **Clear negative baselines for concept learning and autonomous acquisition
   (Phase 4/5).** Storing assertions is not concept inheritance/transfer, and
   import-based formal-VM acquisition is not native induction. The Phase 5
   adapter shows a bounded enumerate-and-test synthesis pattern, but its
   hypothesis space is fixed and library learning is absent.

One external finding is already superseded: the Task 1 provenance report
diagnosed the 015H/015IR2 mismatch as a stale content/provenance mismatch and
concluded that no public artifact matches. Local verification shows the
mismatch is **CRLF vs LF line-ending normalization**, not different content.
The upstream fix commit `9f7b6c44` restores the original CRLF bytes and a fresh
clone verifies all six historical hashes.

## 2. External evaluation results relevant to the current project

### 2.1 Baseline reproduction and architecture limits

The external report (`TRIL-NEXUS-EVALUATION.md`) reports:

- NEXUS-115 documented metrics reproduced exactly on CPU from verified
  checkpoints: parse 152/160, novel 8/8, constraints/arguments 160/160, etc.;
- NEXUS-116R1 composed realization reproduced the held-out negative candidate;
- the learned neural language line (NEXUS-093..116R2R1) is not imported by the
  native dialogue runtime (`NEXUS-090R4`/`dialogue087`); dialogue answers use
  deterministic templates;
- the full Engine import chain transitively imports `spacy` and
  `transformers`/HuggingFace through historical research modules, despite the
  minimal `requirements.txt` and the no-external-LLM invariant;
- the full Engine boot in their environment was blocked first by the 015H
  formal-memory provenance gate; the dependency issue remains a separate
  integration blocker to verify locally.

These are independent observations pinned to `91e14de`; they do not evaluate
NEXUS-117R1/R2. The language lineage remains a research interface, not an
end-to-end integrated dialogue system.

### 2.2 Phase 3 — dynamic entity binding

The external Phase 3 experiment (`PHASE3-LANGUAGE-GENERALIZATION.md`) uses the
same frozen NEXUS-115 parse checkpoint and compares four inference-time
variants. Their reported headline results:

| Variant | In-scope exact (n=33) | Unseen subset (n=22) | Seen retention | Negative-control false accept |
|---|---:|---:|---:|---:|
| A original | 8/33 | 1/22 | 7/7 | 8/10 |
| B dynamic entity binding | 32/33 | 22/22 | 7/7 | 6/10 |
| C constrained/structural validator | 8/33 | 1/22 | 7/7 | 8/10 |
| D combined | 32/33 | 22/22 | 7/7 | 6/10 |
| Deterministic rule baseline | 32/33 | 22/22 | 7/7 | 1/10 |

The claimed mechanism is consistent with our static reading of
`NEXUS-115/model115.py:encode_parse115`: only known `model.entity_words` are
masked to `@ent`; unseen entity tokens keep raw shape/character n-grams that
the pointer and factor heads were not trained to select. The external
implementation replaces the fixed lexicon with a closed-class-exclusion mask
(`experiment/PHASE3-LANGGEN-R1/src/phase3_core.py`):

- function words are derived from the template surface grammar in
  `corpus113.TEMPLATES113`;
- verbs are taken from `corpus109r1.VERBS`;
- every other token is normalized to `@ent` for encoder input;
- the existing role/constraint pointers copy the original raw token from the
  preserved token list;
- no retraining and no parameter changes (`1,343,034` parameters unchanged).

**Limitations verified in their own artifacts:**

- Their closed-class verb set is the older small set (`have/own/possess/hold/
  contain` forms); it does not include newer NEXUS-115/117 predicate forms such
  as `keep/keeps`, `store/stores`, `house/houses`, and does not include
  open-lexeme probes such as `retain`/`enclose`. The report explicitly records
  an OOV-verb tradeoff.
- A blanket "mask everything not closed-class" rule would regress TRIL's
  NEXUS-115 strength: preserving OOV predicate shape/character n-grams.
- The structural validator (`validate_frame`) catches malformed frames but not
  well-formed-but-semantically-unsupported input; 6/10 false accepts remain.
- Improved parsing fixes the verify bottleneck for unseen entities, but it is
  identity binding, not conceptual/semantic understanding.
- The Phase 3 experiment runs on NEXUS-115 with the older 31-word study lexicon;
  it is not a test of NEXUS-117R2 category heads or its sealed splits.

### 2.3 Phase 4 — incremental concept learning

The external Phase 4 report (`PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`)
separates native mechanisms from an adapter reference:

- native `nexus010` memory stores, retrieves and persists assertions;
- it has no native `isa`/inheritance/transitive transfer or contradiction
  reconsideration;
- the deterministic concept store with inheritance is clearly labeled an
  adapter, not a TRIL capability;
- the Phase 3 parser can bind an OOV concept token such as `daxu` into a
  possession/containment frame, but that is role binding, not acquisition of
  the concept's meaning.

This matters for NEXUS-117: its `type_category`/`item_category` heads are
learned supervised categories inside the language model. They are not a native
semantic concept memory with inheritance and transfer; claims must keep those
levels separate.

### 2.4 Phase 5 — autonomous competency acquisition

The external Phase 5 report (`PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`)
concludes:

- the native formal VM (`nexus015g`) supports import, execution, verification,
  abstention, persistence and bounded transfer of written procedures;
- it has no native induction/hypothesis generation;
- their adapter adds fixed-space enumerate-and-test synthesis, depth-2
  composition, active query selection and correction;
- native acquisition presented with examples only scores 0/5; native+adapter
  scores 5/5 on the bounded targets;
- there is no open-ended synthesis, no library learning/abstraction
  compression, and no autonomous learning-objective formulation.

The adapter code (`experiment/PHASE5-ACQUISITION-R1/src/synthesis.py`) uses a
small fixed list of 10 unary integer procedures, checks candidates through the
native VM, and persists induced ASTs with provenance. It is useful as a
controlled baseline and as a source of design questions for a future typed
synthesis/library-learning experiment, not as a native TRIL capability claim.

## 3. Provenance report correction

The external `TASK1-PROVENANCE-INVESTIGATION.md` is pinned to `91e14de` and
reports that the recorded summary hashes match no committed artifact. That
conclusion is incomplete:

- the checked-out LFS blob for
  `runs/NEXUS-015H-CURRICULUM-DISCOVERY/formal_memory.json` has SHA-256
  `e83d71aa68e2a2cf8459142acd7d9dc899b0b989e20621d9a90a4b330e86b7c1`;
- the historical `summary.json` records
  `5f6aeefccc078e21fb887d5e5ec1d104254e2c91f3ac147cf6d32f344a27561a`;
- converting the same content from LF to CRLF reproduces the recorded hash
  exactly.

The same class affected the four 015H/015IR2 memory/notation files and the two
later sealed journals (`NEXUS-086R1/operations.jsonl`, `NEXUS-088/
transformations.jsonl`). Commit `9f7b6c44` restores the original CRLF bytes;
the issue is tracked in upstream GitHub issue #8 (open, with the fix
comment). The external evaluator should re-test from a fresh clone after that
commit rather than continue from the old pinned snapshot.

## 4. What is useful for our current problems

### 4.1 Current language experiments (NEXUS-117R1/R2)

The main R1/R2 problem is not the same as the external unseen-entity problem:

- our category-balanced corpus covers every entity token used by development
  and exam in the study vocabulary;
- R1's mixed result was driven by held-out structure/polarity (`there_in`
  negative) and faithful realization, not by OOV entity masking;
- R2 is already prepared with the curriculum-schedule fix and the reused
  NEXUS-116R1 decomposed realizer; it should be run and evaluated unchanged.

Dynamic entity binding is nevertheless the right next separate experiment for
genuine unseen entities/lexical items outside the study coverage. It should not
be patched into R2 or mixed into its result.

### 4.2 Parser uncertainty and fabrication

Phase 3's structural validator demonstrates a useful but limited pattern:
abstaining on an invalid parser commitment while preserving the raw utterance.
It is compatible with TRIL's permanent-access invariant only if it remains an
advisory layer: HRL/Frontier must still receive the original utterance,
evidence and unresolved objective. It must not become a parser veto, and it
does not solve semantic unsupported-input fabrication by itself.

### 4.3 Full Engine integration

The external report's two integration observations should be handled as a
separate engineering audit:

1. the 015H/015IR2 provenance blocker is fixed upstream at `9f7b6c44`;
2. `spacy`/`transformers` transitive imports still need local verification and
   isolation (lazy imports should not be confused with runtime model use, but
   undeclared import-time dependencies also matter for reproducibility).

The learned language line's lack of wiring into the native dialogue runtime is
an architectural fact to address explicitly in a future integration version,
not something the current NEXUS-117R2 experiment fixes.

## 5. Recommended next steps

1. **Run and evaluate NEXUS-117R2 first**, without changing it based on this
   audit.
2. **Complete the 57-item human audit** for NEXUS-116R2R1.
3. **Design NEXUS-118 (separate version)** for dynamic entity binding with a
   hybrid criterion:
   - dynamically normalize argument/entity spans to `@ent`;
   - preserve non-argument OOV predicate shape and character n-grams;
   - keep any deterministic structural validator advisory and preserve raw
     text/evidence for HRL/Frontier;
   - evaluate on genuinely unseen entities in separate study/dev/exam data,
     report seen retention, unseen accuracy, false-accept/abstention and OOV
     predicate retention separately.
4. Add MIT attribution/third-party notice if any external code or test case is
   reused.
5. Audit and isolate the full-Engine `spacy`/`transformers` import path in a
   separate version after the language experiments.

## 6. Inspected external artifacts

Read-only review covered the external repository at
`external/tire0011-evaluation` (gitignored locally), including:

- `README.md`, `TRIL-NEXUS-EVALUATION.md`;
- `TASK1-PROVENANCE-INVESTIGATION.md`;
- `PHASE3-LANGUAGE-GENERALIZATION.md`,
  `experiment/PHASE3-LANGGEN-R1/src/phase3_core.py`,
  `experiment/PHASE3-LANGGEN-R1/src/frozen_tests.py`,
  `experiment/PHASE3-LANGGEN-R1/run_phase3.py`, `phase3-results.json`;
- `PHASE4-INCREMENTAL-CONCEPT-LEARNING.md`,
  `experiment/PHASE4-CONCEPT-R1/src/concept_core.py`;
- `PHASE5-AUTONOMOUS-COMPETENCY-ACQUISITION.md`,
  `experiment/PHASE5-ACQUISITION-R1/src/synthesis.py`;
- `scripts/04-owner-run-commands.ps1`, harness shims and selected results.

No code from the external repository was copied into the upstream source tree.
