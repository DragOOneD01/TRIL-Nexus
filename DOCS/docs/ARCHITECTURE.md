# TRIL-Nexus Architecture

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

TRIL-Nexus is a versioned cognitive architecture inside Project Wall-E. Its
central design goal is not to wrap a large external model, but to organize
bounded local competencies so that the system can acquire, retain, verify and
communicate knowledge on accessible hardware.

This document describes the architecture and the permanent access invariant.
It is a public overview; exact implementation details live in the immutable
`NEXUS-###` directories.

## High-level flow

```mermaid
flowchart TD
    U[Human utterance or environment observation] --> L[Learned language interface<br/>factorized parsing, constraints, copy/binding]
    L -->|advisory hypotheses + provenance| H[HLR/HRL + Frontier<br/>cognitive backbone]
    U -->|raw utterance preserved| H
    H --> P[Planning, relevance selection and composition]
    P --> V[Verification, rollback and recovery]
    V --> N[Native execution and relational binding<br/>math, inventory, procedural operations]
    H --> M[Associative, episodic and contextual memory]
    N --> R[Semantic result + evidence status]
    M --> R
    R --> W[Realizer<br/>positive base realization + learned polarity edit]
    W --> O[Human language or structured output]
    L -. parser failure, ambiguity or contradiction .-> H
    H -. unresolved objective + independent evidence .-> V
    V -. verified facts only .-> M
```

## Invariants

### 1. HLR/HRL and Frontier are the cognitive backbone

HLR/HRL and Frontier own cognitive operations, planning, composition,
verification, rollback, recovery and relevance selection. Language is an
interface to these mechanisms, not a replacement for them.

Permanent access principle:

> Every linguistic interpretation is a revisable hypothesis. No parser,
> semantic encoder, lexical matcher, confidence threshold or recovery adapter
> may veto HRL access to available evidence. Preserve the unresolved objective
> and send independently grounded evidence to Frontier when language output is
> empty, faulty or contradictory.

The native access regressions introduced in NEXUS-090R1 and the native core
interfaces are referenced by `NEXUS-090R1/access090r1.py`,
`NEXUS-090R1/gates090r1.py`, `NEXUS-090R3/runtime090r3.py` and related
versioned runtime modules.

### 2. Every linguistic reading is a hypothesis

The learned language interface produces candidate semantic structures with
provenance. Explicit Semantic Contract v2 constraints represent generically
typed conditions such as `(attribute, value)` (`@type`, `@color`) and
`@which_entity`, rather than encoding one hardcoded container slot.

Parser uncertainty, ambiguity and failure are valid observations. The original
utterance and scoped evidence remain available when the language interface
abstains or is unreliable.

### 3. Native evidence is authoritative, uncertainty is preserved

The epistemic layer separates:

- translator hypotheses;
- evidence status from the real frozen native core;
- multiple competing hypotheses;
- realizer failure;
- verifier/parser conflicts and parser-verification exploits;
- abstention or unresolved state.

A realizer or parser cannot authorize a semantic commitment merely from
candidate uniqueness, confidence or successful surface execution.

### 4. Competencies are reused, not duplicated

Before adding a capability, the project inventories earlier validated
components and states what is being reused:

- HLR/HRL, native relational binding and Frontier composition;
- verification, rollback and error recovery;
- associative, episodic and contextual memory with attribution;
- epistemic and counterfactual investigation, source discovery and
  provenance;
- Academy/curriculum, structured learning and replay;
- the learned language interface.

A new module must not replace these with an isolated classifier, lookup table
or hidden symbolic solver.

### 5. Immutable versioning

Every implementation, fix, configuration, curriculum, checkpoint, journal,
script and report is delivered in a new versioned directory. Earlier artifacts
are read-only. Reuse happens through imports or copying into newly named
versioned files. The full protocol lives in `agent_handoff/VERSIONING_v1.md`.

### 6. Separation of evaluation and runtime

Study, development, exam and runtime paths remain separate. A test target is
never visible to the inference being tested. Sealed exams are not opened until
selection is finalized. The strict faithful metric is kept distinct from any
diagnostic oracle, and `PASS` or promotion requires independent evidence.

## Component map

| Component | Responsibility | Example implementation paths |
|---|---|---|
| HLR/HRL + Frontier | Planning, composition, verification and recovery | `NEXUS-090R1/access090r1.py`, `NEXUS-090R3/runtime090r3.py` |
| Native execution | Grounded arithmetic, inventory and procedural operations | `NEXUS-086R2/runtime086r2.py`, `NEXUS-087/reason087.py` |
| Language interface | Factorized parsing, constraints, copy/binding and candidate hypotheses | `NEXUS-110/model110.py`, `NEXUS-113/model113.py`, `NEXUS-115/model115.py` |
| Epistemic layer | Evidence status, multiple hypotheses, realizer failure and conflict checks | `NEXUS-114R1/epistemic114r1.py` |
| Realizer | Positive-normalized base realizer plus learned polarity edit | `NEXUS-116R1/realizer116.py` |
| Evaluation audit | Strict metric, schema oracle, contrasts and human audit sheet | `NEXUS-116R2R1/audit116r2r1.py` |
| Academy / curriculum | Structured learning, prerequisite discovery and replay | `nexus_academy*.py`, `NEXUS-083R2-ACADEMY-R1` lineage |
| Memory and epistemic research | Contextual memory, source provenance and counterfactuals | Historical `NEXUS-012`–`NEXUS-015` and later versions |

Some historical files belong to earlier Project Wall-E / TRIL-Nexus versions.
They are preserved for provenance, not all are required by the latest compact
language experiments.

## Language interface architecture

The recent language experiments (NEXUS-107 through NEXUS-116R2R1) explore
systematic composition rather than memorizing surface templates.

### Parse path

1. Tokenize an utterance.
2. Preserve OOV predicate shape and character n-grams while masking argument
   roles rather than masking the predicate itself (NEXUS-115).
3. Predict a factorized semantic structure and explicit contract constraints.
4. Copy and bind grounded entities, quantities, owners, items, attributes and
   predicate forms with provenance.
5. Expose candidate hypotheses to the verifier and epistemic layer without
   vetoing HRL/Frontier access to independent evidence.

### Realization path

NEXUS-116R1 decomposes faithful realization into:

- a **positive-normalized base realizer** that produces an affirmative
  surface form;
- a **learned polarity editor** that applies negative polarity changes;
- parser-guided verifier/ranking logic that checks candidate faithfulness.

This decomposition improved novel faithful realization to 7/8 on the frozen
diagnostic split. It did not solve every case: `novel-06` still produces a
malformed candidate, and reverse ranking remains weak for some correct novel
candidates. These are recorded limitations, not claimed success.

### Contract and constraints

Semantic Contract v2 uses generic `(attribute, value)` constraints instead of a
dedicated container slot. This supports expressions such as type and color
constraints and generalized `@which_entity` queries. The verifier checks
constraints and semantic fidelity; the schema oracle introduced in
NEXUS-116R2R1 is an evaluation-only test oracle and is not a runtime solver.

## Memory, evidence and epistemic status

TRIL-Nexus preserves associative and contextual memory, attributed
observations, persisted procedures and notation maps. Epistemic investigation
covers source discovery, provenance, trust, counterfactual evaluation and
uncertainty. External public evidence retrieval is allowed as research
grounding; external LLM inference is not a runtime component.

The epistemic status layer distinguishes:

- `unresolved` — insufficient or missing evidence;
- `evidence_sufficient` — supported by independently grounded native evidence;
- `evidence_insufficient` — evidence exists but is not enough for commitment;
- `multiple_hypotheses` — competing readings remain viable;
- `realizer_failed` — semantic result exists but surface realization failed;
- `verifier_conflict` / exploit — parser and verifier disagree or a malformed
  candidate is accepted superficially.

## Hardware and budget

The reference environment is an Intel i7-6700K, 16 GB RAM and an NVIDIA
GTX 1060 with 6 GB VRAM on Windows/PowerShell, with Python 3.10.2,
PyTorch 2.7.1+cu118 and NumPy 2.2.6. Recent language experiments use a compact
128×2 transducer. Progress is sought through composition, verification, reuse
and better organization of existing competencies rather than through unbounded
parameter growth.

## Boundaries and known limitations

- Current artifacts are research diagnostics; promotion status is `NONE`.
- The schema oracle for NEXUS-116R2R1 is authored for the synthetic corpus and
  is not independent human ground truth; the 57-item human audit is pending.
- Novel realization is strong (7/8) but not complete; overall strict faithful
  realization remains 110/160 (68.75%) because the strict metric penalizes
  licensed verb paraphrases with `frame_mismatch = 2`.
- Multi-frame, multi-turn/context interfaces and broad natural-language
  generalization are not claimed.
- No production SLA, security certification or general-purpose assistant claim
  is made.
