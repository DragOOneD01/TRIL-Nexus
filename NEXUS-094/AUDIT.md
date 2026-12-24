# NEXUS-094 architectural and cognitive audit

## Scope and baseline

This audit is based on read-only inspection of the local TRIL-Nexus sources and
owner-run artifacts. No NEXUS-094 training or examination has been executed by
the coding agent. The structural parent is NEXUS-093; no historical file was
modified to produce this release.

- Parent implementation: `NEXUS-093/` (read-only).
- Selected parent checkpoint: `NEXUS-093/runs/owner-run-v1/step-2048.pt`.
- Parent checkpoint SHA-256:
  `5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`.
- Parent selection evidence: NEXUS-093 `training.json` selected step 2048; the
  owner-run `summary.json` records `status=PARTIAL`, `promotion=NONE`,
  `teacher_calls=0`, `human_exam=UNAVAILABLE`, and a general grounded rate of
  `0.0595238` (16/96 raw semantic, 7/96 grounded in the 093 cold exam).
- The 093 checkpoint descends from NEXUS-092R1 arm C step 512
  (`fa0df89d071ec7368875085691337ce4bf6e44868dd56f4a7b122b75176306c9`).

## What was already working

The 093 cold examination and owner-run artifacts show that the historical
cognitive runtime is not the primary defect:

- **HRL/Frontier access and verification**: the native access regressions and
  historical retention gate passed (`native_retention=true`), including
  independent execution, evidence verification, rollback and isolation.
- **Scoped memory and dialogue**: conversational substitution, correction,
  process restart and isolation passed in the 093 dynamic controls.
- **Typed inventory route**: the integrated historical route executed the
  expected inventory transactions on several cases; the raw translator's
  inventory retention was also measured separately from frame realization.
- **Grounding and journal layers**: `cognition093.Contact` correctly grounded
  known frames, rejected user-supplied `@claim` as certification, attributed
  user propositions, and preserved provenance; the 093 failure was not a
  missing runtime authority path.

## Observed NEXUS-093 failure mechanics

The owner-run NEXUS-093 evidence exposed translator and realization defects:

1. **Forward intention generalization was weak.** The historical translator
   produced structurally valid frames for some social, identity, competency,
   limitation, memory, correction and information inputs, but only 16/96 of the
   cold exam rows had exact raw frames and only 7/96 were grounded. In the
   motivating case, `"I saluted you"` was decoded as
   `["@ask", "@self", "@identity"]` and grounded as the project identity
   answer `"My name is tril-nexus."` This is structurally valid syntax with the
   wrong communicative intention.
2. **No semantic reconsideration or calibrated abstention.** The greedy
   forward reading was accepted as if it were the only hypothesis. The
   translator's own reverse score, beam alternatives and teacher-forced
   consistency were not used to challenge a reading, and there was no
   development-selected commitment policy that could abstain while preserving
   Frontier access.
3. **Per-frame realization fragmented complete responses.** NEXUS-093 realized
   each response frame separately and joined the strings. For multi-frame
   answers, especially `@claim` responses containing several competency
   records, this produced inconsistent boundaries and missing or malformed
   argument realization (for example the observed `inventory`, `relations`,
   `mathematics` and `composition` realization failure even when frames and
   evidence were correct).
4. **`@claim` argument coverage was too narrow.** The 093 study supplied only
   the four native competency records and did not systematically supervise a
   broad literal-argument vocabulary or multi-claim sequences. The copy
   mechanism therefore had little evidence for transporting dynamically
   supplied or unseen arguments.
5. **The 093 exam conflated dimensions.** Raw forward semantic accuracy,
   grounded execution, response realization and conversational behavior were
   not fully separated in one report, making it hard to tell whether a failure
   came from the parser, the grounding rule, Frontier, or the surface
   realization. NEXUS-094 records these dimensions explicitly.

## Reused cognitive competencies and frozen components

NEXUS-094 reuses, by import or read-only interaction, the existing validated
competencies instead of adding an isolated classifier:

| Competency | Reused component | Role in 094 |
|---|---|---|
| HRL/Frontier authority | `NEXUS-090R1/access090r1.py`, `NEXUS-090R3/runtime090r3.py` | Independent access, interpretation, verification and state commitment |
| Native relation/inventory/control runtime | `NEXUS-087/reason087.py`, `NEXUS-086R2/runtime086r2.py`, frozen 090R3 runtime | `try_native`, `explore`, `agenda`, relational and inventory execution |
| Epistemic evidence verification | `cognition093.verify_records` (012 compatibility and learned posterior) | Verifies scoped competency records and proposition candidates |
| Scoped dialogue memory and journals | `NEXUS-087/dialogue087.py`, `nexus010.py`, `cognition093` helpers | Persistent turn/fact/competency journals, restart and isolation |
| Bidirectional pointer translator | `NEXUS-093/language093.py`, `NEXUS-081R1/translator081.py`, `NEXUS-091R2/learner091r2.py` | 094 inherits the same 081/R9 pointer decoder, marginal copy objective and typed inventory parser |
| Grounding and response policy | `NEXUS-093/cognition093.py` | 094 extends the existing Contact policy in a new module |
| Historical retention | `NEXUS-091R4`, `NEXUS-092R1`, `NEXUS-092` exam artifacts and `evaluate091r4` helpers | Regression gates for retained native and linguistic competence |

The frozen Academy, 090R3 cognitive runtime, 087 dialogue, 010 memory and all
historical journals/checkpoints remain read-only. No new runtime teacher,
external LLM, dependency or hidden symbolic answer table is introduced.

## Audit conclusion and 094 direction

The failure is primarily in the **bidirectional linguistic interface and
realization**, with secondary gaps in **commitment policy** and **exam
attribution**, not in the native cognitive runtime. NEXUS-094 therefore:

- expands authored social, contrastive, factual and `@claim` study material;
- adds complete-sequence reverse realization and a greedy roundtrip check;
- adds beam-based reconsideration and a dev-only threshold over the
  translator's own bidirectional teacher-forced support;
- preserves the original utterance and always calls `request_access`;
- separates native and integrated examination routes and reports raw greedy,
  committed, grounded, abstention, realization and retention dimensions
  independently;
- keeps the historical P6 unresolved probe visible and does not promote any
  synthetic result automatically.

This is an implementation and evaluation release, not a claim that the gates
will pass. The owner's run will decide the actual status.
