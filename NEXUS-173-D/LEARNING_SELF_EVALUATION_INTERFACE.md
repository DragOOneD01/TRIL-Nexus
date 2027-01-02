# NEXUS-173-D — Learning / Acquired Knowledge Self-Evaluation Interface

**Status:** implementation foundation; runtime validation `NOT_RUN`; no new language-learning subsystem or unrestricted NL understanding.

## 1. Purpose

Prepare a reusable interface for future Academy learning diagnostics: TRIL evaluates acquired knowledge—not only reconsideration decisions—by inspecting what was acquired, which observations support it, whether it is sufficiently justified, whether applicability is limited to observed examples, and whether additional evidence is required to establish transfer.

## 2. Existing native learning reused

- Native acquisition remains NEXUS-173-B/C `bootstrap_from_experiences` over R12 `DiscoveryRuntime.discover`/`HypothesisGenerator`/`ObservableVerifier`; no new language learning or model.
- Acquired schema stores positional role/delta structure (`length`, `roles`, `role_positions`, `open_tokens`, `source`, `evidence_ids_at_acquisition`) and public evidence records in runtime state.
- D `evaluate_acquired_knowledge(tokens=..., schema_key=...)` operates read-only on this state after native acquisition; it does not modify or re-train the schema.

## 3. Evaluation operations and outputs

For a matching acquired schema, D:
1. retrieves the acquired schema and acquisition evidence ids;
2. reassesses current state evidence structurally, context-applicably, independently (same evidence reassessment machinery as decisions);
3. verifies the acquired schema against independent applicable evidence using R12 `ObservableVerifier`;
4. identifies supporting observations/evidence ids and contradictions;
5. computes whether independent support reaches corroboration threshold (`required_corroboration`, default 2);
6. identifies transfer evidence: supporting evidence ids not present in the schema's original acquisition evidence list;
7. reports applicability scope/limitations and additional evidence required.

Structured payload `acquired_knowledge_evaluation` includes:
- `acquired_knowledge` (what was acquired: length/roles/role_positions/open_tokens/source/acquisition evidence ids);
- `prediction_for_target_tokens` (native query result for supplied tokens);
- `supporting_observations` / verification results;
- `applicability_scope`;
- `transfer_evidence_required`;
- `sufficiently_justified`;
- `additional_evidence_required`.

The surrounding assessment record uses the same versioned `ASSESSMENT_SCHEMA` (`evaluation_objective=EVALUATE_ACQUIRED_KNOWLEDGE`, mode `E2_CURRENT`), includes read-only integrity, reasoning-origin, limitations, recommendations and persists separately.

## 4. Public development demonstrations

- `fixtures/learning_demo_single_example.json`: acquire schema from one public experience. Evaluation expects insufficient/partial justification (below corroboration threshold) even though the observed example is reproduced—correct-looking example is not automatically justified.
- `fixtures/learning_demo_two_examples.json`: acquire from two independent public experiences. Independent support reaches threshold for observed structural examples; **transfer evidence beyond acquisition examples is still required** and flagged.
- `fixtures/learning_demo_transfer.json`: acquire from two examples, then process a later independent public observation matching the schema with unseen names/object/quantity; evaluation finds supporting transfer evidence beyond acquisition ids, reports `transfer_evidence_required=false` and sufficiently justified for that observation pattern.

These are public development foundations, not unrestricted language understanding or general transfer proof.

## 5. Boundaries / limitations

- Acquired knowledge is bounded R12 positional role/delta schema; no natural-language grammar/lexicon discovery is claimed.
- Support/independence/context reflect recorded public evidence only; no external evidence retrieval or fabricated reliability/trust.
- "Transfer evidence" means independent public observation supporting the acquired schema beyond acquisition ids; it does not prove universal generalization/unseen-world correctness.
- HRL is not used to select acquired-knowledge assessment; no meaningful multi-operation choice is required for this bounded check (recorded explicitly).
- Evaluation is read-only; any future curriculum/Academy automatic diagnostic or update requires separate authorization.
- Author did not execute demonstrations; runtime validation remains owner-run.
