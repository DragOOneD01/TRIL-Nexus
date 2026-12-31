# NEXUS-170-DESIGN-A — Examination Isolation Contract (PROPOSED)

**Design only — not implemented, not conformance-tested, `promotion=NONE`.**

## 1. Default examination mode

- Requests with `payload.mode="examination"` are **read-only by default**:
  `examination_mode.state_mutation_allowed` is `false`; acquired state hashes
  before/after MUST be equal; no teach/observe/feedback learning mutation may
  be persisted during examination unless a future protocol explicitly declares
  and seals a separate learning-during-exam experiment.
- `inspect` is diagnostic-only (`diagnostic_only: true`) and may never expose
  evaluator gold, scoring thresholds or hidden exam state.
- The independent evaluator process owns sealed gold and scoring. The learner
  receives only public query payloads, public examination context and its own
  current state. No gold/scoring fields exist in the request/response schemas.

## 2. Explicit outcomes

Responses separate protocol execution from cognitive outcome:

- `protocol_status`: `completed`, `rejected_invalid_request`, `error`, or
  `unsupported_operation`;
- `cognitive_outcome.status`: explicit `answer`, `abstain`, `unsupported`,
  `unknown` (and non-exam learning statuses elsewhere).
- `answer` must be present only for `answer`; `abstain`/`unsupported`/`unknown`
  must carry `evidence_need` and `uncertainty`. No answer may be fabricated
  from missing evidence.
- `evidence_refs` and `consumed_evidence_refs` make evidence provenance
  explicit; offered versus consumed evidence is counted separately.

## 3. Raw-English queries and independent evidence

- Raw English examination queries may be passed as `utterance` (or public
  tokenization supplied by the exam contract); the current validated native
  chain has no raw-English parser, so `unsupported` or `abstain` is a valid
  honest outcome (R169-B: current chain 0/N unsupported/abstain on real
  ASDiv/MAWPS/SVAMP/exposed-50).
- **No parser or semantic layer veto:** even when linguistic interpretation
  fails or is uncertain, HRL/Frontier and independently available public
  evidence remain accessible to the learner; responses must not block that
  access.
- `legitimately_available_context` may contain only public context declared
  by the examination protocol (e.g. shared observations/glossary); the tutor
  must not supply hidden examination representations, generated hypotheses,
  semantic repairs or gold.

## 4. Process and state isolation

- Proposed architecture: independent evaluator process sends request envelopes
  over a bounded boundary and receives response envelopes; it alone holds gold
  and scoring. It verifies response hashes/versions and can reject or mark
  invalid responses; it never passes gold to learner.
- Examination uses an isolated learner copy/snapshot; read-only query must not
  persist journals to learner state. If any state hash changes during an
  examination, the response is protocol-invalid (`state_mutation_allowed=false`).
- Inspect returns only declared diagnostic fields; gold, scoring and hidden
  evaluator data are never permitted. R169-A/B sealed evaluator separation is
  the reference pattern; current native code does not enforce this boundary.
- Cold reload/restoration must preserve examination isolation; no examination
  gold is passed to a cold child (R12R1/R169-A precedent).

## 5. Joint agreement required

- Exact representation of raw-English utterance/tokenization responsibility.
- Definition of `unsupported` vs `abstain` vs `unknown` and evidence_need
  requirements.
- Process/IPC boundary, allowed inspect fields, and state-hash canonicalization.
- Rules for any future learning-during-examination experiment (current default
  is strictly no persistent learning).
