# NEXUS-170-DESIGN-A — Educational Evidence Boundaries

**Design only; `promotion=NONE`.** Payload schemas are in
`schemas/payloads.schema.json`; operation mapping is in
`NATIVE_OPERATION_MAPPING.md` / `native_operation_mapping.json`.

## Distinct payload types

1. **Explicit teaching / form–meaning examples** (`teach`, track
   `supervised_form_meaning`): public example id, stage (L/W/P/C/S/TIER4),
   observed form/tokens/structure node, target concept/atom/type/structure,
   public evidence refs. The tutor supplies examples, never the learner's
   hypothesis or repairs. Stage callables are the native L/W/P/C/S/Tier4
   teaching methods listed in the operation mapping.
2. **Observable world evidence** (`observe`, track `situated_grounding`):
   public observation id, tokens (optional), before inventory, after inventory,
   evidence refs. Native callables are R12 `extract_delta`,
   `HypothesisGenerator`, `ObservableVerifier`, `DiscoveryRuntime.discover`/
   `observe_acquire`; HRL selection is available through the frozen selector.
3. **Corrective feedback linked to previous commitments** (`feedback`):
   feedback id, previous `event_id`, `commitment_ref`, feedback kind
   (`contradiction`, `correction`, `retraction`, `confirmation`), public
   evidence refs and optional public observation, requested policy
   (`record_conflict`, `retract_then_reobserve`, `abstain_only`). It must not
   contain hidden gold or a tutor-generated repair/hypothesis.
4. **Raw-English examination queries** (`query`, `query_kind=
   raw_english_examination`, `mode=examination`): public utterance or public
   tokenization, plus only legitimately available context. The current native
   chain has no raw-English parser; honest `unsupported`/`abstain` outcomes are
   required rather than fabricated answers.
5. **Legitimately available examination context** (`query` payload
   `legitimately_available_context`): only public predeclared observations,
   shared context or glossary; same availability to all experiment arms; no
   gold, answer key, scoring, hidden structure or tutor-derived semantic
   representation.

## Separation rules

- Supervised form–meaning education and situated grounding remain
  **distinguishable experimental tracks** (`curriculum_track` enum); they are
  never silently mixed or reported as the same exposure.
- Offered evidence refs are declared before the operation; consumed evidence
  refs are reported after the operation; both are counted separately.
- Tutor restrictions: no learner hypothesis generation, no semantic repair, no
  hidden examination representation, no evaluation gold/scoring. The learner's
  own native generator/verifier/HRL/evidence path must do cognitive work.
- No raw third-party question text in learner journals/artifacts unless
  licensing and protocol allow; public observations/examples use ids/hashes
  and explicit public payloads.
- All evidence is bounded by declared scope; an unsupported payload must fail
  closed (`rejected_invalid_request` or `unsupported_operation`), never be
  silently converted into a guess.
