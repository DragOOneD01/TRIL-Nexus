# NEXUS-170-DESIGN-A — Open Interface Questions

**Design only; require joint agreement with the independent evaluator and
explicit owner approval before implementation. `promotion=NONE`.**

## Contract-level questions

1. **Versioning and compatibility**
   - Confirm schema version policy (`tril-educational-interface/0.2-proposed`)
     and whether one envelope serves all arms or separate versioned profiles
     are required.
   - Confirm how architecture baseline identifiers and core hashes are named
     (L/W/P/C/S/TIER4/R12 + HRL checkpoints + audit artifact hashes).

2. **Reset**
   - What exactly is a declared initial knowledge/competency baseline? Which
     journal hashes must be recorded for fresh vs from-baseline reset?
   - Does reset count as exposure/resource consumption? Must reset be a
     separate event or allowed only before a run?
   - How is reset isolation enforced across arms/learners without mutating
     frozen artifacts?

3. **Teach payloads and exposure accounting**
   - What is the canonical lesson shape per stage (L form/letter concept, W
     form→concept with synonyms/paradigm grouping, P phrase tokens→tuple,
     C explicit node→structure concept, S/Tier4 concept→atom/type/evidence)?
   - Is one request allowed to carry batches? How are offered vs consumed
     lessons/repetitions counted for matched exposure budgets?
   - How are multiple surface forms mapped to the same concept represented and
     verified without a parser? Who supplies tokenization/structure nodes?
   - How are unsupported stages/unequal effective exposure surfaced in records?

4. **Observe / world evidence**
   - What is the canonical public inventory state schema and delta extraction
     contract (R12 currently declares lose/gain/object/quantity)?
   - How are multi-event, context-dependent, noisy or ambiguous observations
     represented? Should unsupported observation shapes be rejected explicitly?
   - What evidence references must be recorded as consumed for each
     acquisition/conflict/retraction?

5. **Feedback and contradictions**
   - How does `previous_commitment` identify a prior event/commitment
     unambiguously (event id + schema key/lexicon concept/state hash)?
   - What is the required learner behavior on contradiction: record conflict
     and preserve old commitment (existing R12 behavior), retract/abstain, or
     retract-then-reobserve? This must be jointly agreed; R169-A showed
     preserving old commitment yields false accepts.
   - Does corrective feedback include the corrected observation/evidence only,
     or any additional public context? It must not contain hidden repair/answer.
   - What recovery/rollback provenance is required in response?
   - How should 090R1/090R4 reconsideration references be integrated later
     without changing frozen architecture or creating a veto?

6. **Query and raw-English examination**
   - Who tokenizes/segments raw English? Is the learner expected to receive
     raw utterance string or public tokens? Current native chain has no
     validated raw-English front-end; this must be explicit.
   - What distinguishes `abstain` (insufficient evidence/uncertainty) from
     `unsupported` (no validated interface/operation) and `unknown`?
   - Which public context is legitimately available during exam? How is it
     guaranteed identical across arms and disjoint from gold?
   - How is "read-only examination by default" enforced and measured
     (state hash before == after; no persisted journal writes; diagnostic-only
     inspect)?
   - How is HRL/independent evidence access preserved when language fails?

7. **Inspect**
   - Which diagnostic fields are permitted (state summary, conflicts,
     retractions, evidence scope, hashes)? What must be redacted?
   - What canonical state hash algorithm/serialization is accepted?

8. **Save / reload / isolation**
   - Is save/reload per-component journals or a unified manifest with atomic
     multi-journal validation? What dependency/version rules apply?
   - How is cold-process reload isolation verified and recorded?
   - What is the required multi-learner/session/merge/evidence-scope contract
     (currently absent)?

9. **Experiment arms and controls**
   - Confirm exact definitions and ordering for Arm A (cumulative L→W→P→C→S),
     Arm B (parallel form–meaning), Arm C (matched shuffled-order where
     prerequisites permit), no-teaching control and selected-competency
     ablations.
   - Confirm paired seeds, matched resource/exposure units, offered vs
     consumed evidence accounting, and retention/cold-reload exam schedule.
   - Confirm budget fields/units (`max_steps`, `max_wall_ms`, `max_hrl_calls`,
     `max_candidate_evaluations`, `max_evidence_items`) and how HRL call
     accounting is exposed.

10. **Independent evaluator boundary**
    - Confirm process/IPC boundary, request/response transport, sealing of
      logs/results, gold access restrictions and which party computes scores.
    - Confirm how schema validation/conformance is tested later and what
      counts as protocol PASS vs capability PARTIAL/FAIL.
    - Confirm whether any proposed protocol/payload change requires a new
      schema version/interface version before implementation.

11. **Historical defect remediation**
    - Confirm that no future implementation may import
      `NEXUS-156A/synthesis156a.py`; any needed synthesis pattern must be
      reimplemented in a fresh corrected file under its own version and pass
      AST/selfcheck tests. This design task does not fix the old source.

12. **Joint approval and stop point**
    - This design stops here; no implementation, training or inference is
      authorized until joint contract review and explicit owner approval.
