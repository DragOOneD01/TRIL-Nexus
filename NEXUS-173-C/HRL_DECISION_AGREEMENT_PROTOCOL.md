# NEXUS-173-C — HRL and Classical Decision Agreement Protocol

**Status:** protocol/preparation only; runtime validation `NOT_RUN`; no HRL superiority or causal-decisiveness claim.

## 1. Research question

Why does TRIL consider its epistemic decision justified, and why does its conclusion agree with the corresponding non-HRL or classical implementation?

Agreement is a valid and potentially desirable result. The objective is to understand the origin of agreement using actual traces, not to manufacture behavioral differences or demonstrate HRL superiority.

## 2. Controls reused from NEXUS-173-B

| Control | Role | Native? | HRL selection/planner |
|---|---|---|---|
| A | Frozen native baseline | Yes | No |
| B | No-reconsideration baseline; conflicts recorded, old commitment persists | Yes | No |
| C | Native reconsideration with frozen HRL/Frontier | Yes | Frozen HRL where meaningful |
| D | Native reconsideration without HRL selection; ties abstain | Yes | Disabled |
| E | Evaluator-side classical belief-revision/truth-maintenance reference | No | Not applicable; separate module/process |
| F | No-conflict-trigger control | Yes | No |

Control configurations are loaded from the preserved NEXUS-173-B `controls.py`; NEXUS-173-C does not alter their policy. Native controls are run through the instrumented runtime over identical public bootstrap/observation/query data. Control E is evaluated separately by the preserved NEXUS-173-B classical reference and receives only public case data plus, when needed, a public bootstrap-derived prior schema/context; it is never passed to the native learner.

## 3. Comparable decision fields recorded

For each comparable decision, `decision_comparison.py` records:

- final outcome and reason;
- evidence considered;
- evidence acceptance and exclusion (with actual reasons);
- alternative hypotheses and signatures;
- verification operations and support/contradiction counts;
- decision conditions (policy parameters, selection status, corroboration threshold, assessment counts);
- actual HRL involvement (enabled, status, called, calls delta, selection status, planner traces, causal status);
- actual deterministic policy involvement;
- commitment changes;
- remaining uncertainty/evidence need.

Controls A/B/F that do not produce a reconsideration decision are represented explicitly as `final_outcome = null` with baseline/control evidence; no reconsideration provenance is fabricated for them.

## 4. Agreement attribution factors

Classification is derived from recorded traces, not labels. Supported factors may include:

- `IDENTICAL_PUBLIC_EVIDENCE_CONSIDERED`;
- `IDENTICAL_VERIFICATION_CONSTRAINTS_C_D` or `..._NATIVE_AND_REFERENCE`;
- `UNIQUELY_ADMISSIBLE_CONCLUSION_UNDER_RECORDED_EVIDENCE`;
- `SHARED_NATIVE_OUTCOME_POLICY_C_D` (actual same native policy when C/D agree);
- `FUNCTIONALLY_EQUIVALENT_OUTCOME_PATTERN_NATIVE_AND_REFERENCE`;
- `FUNCTIONALLY_EQUIVALENT_OPERATION_RESULTS` only when actual verification maps/outcomes support it;
- `DISTINCT_IMPLEMENTATIONS_NATIVE_R12_AND_CLASSICAL_REFERENCE` when E and native controls agree;
- `HRL_NOT_CALLED_FOR_THIS_DECISION_NO_HRL_CONTRIBUTION_OBSERVED` when actual C trace shows no HRL call/selection;
- `INSUFFICIENT_EVIDENCE_TO_DISTINGUISH_MECHANISMS` when a unique admissible conclusion or absent HRL participation makes attribution indistinguishable on that decision;
- disagreement/non-comparable trace markers when central controls disagree or a control failed closed.

The classifier reports both supported attributions and unestablished/not-distinguishable ones. It never claims causal decisiveness from agreement alone (`causal_status = NO_CAUSAL_DECISIVENESS_CLAIMED_WITHOUT_ISOLATED_INTERVENTION`).

## 5. Expected honest scenarios

- If C, D and E agree because one candidate is uniquely admissible, the classifier will normally report identical evidence/constraints where actually equal, unique admissibility and insufficient ability to distinguish mechanism contribution. It will not attribute the outcome to HRL.
- If C does not call HRL or HRL returns no unique selection, this is recorded. Under NEXUS-173-B's policy, C may abstain on an HRL tie whereas D abstains because HRL is disabled; that is a trace-supported difference in recorded participation, not a superiority claim.
- If E and native controls agree while their evidence accounting differs (for example, native reconsideration counts a public bootstrap-derived prior observation among applicable evidence, while evaluator reference E treats the prior schema as given and counts only observations), the classifier reports the difference in verification constraints/evidence sets rather than pretending the mechanisms are identical.
- If mode C checkpoints/torch are unavailable, the native control fails closed and is reported as an execution error; no fallback is presented as HRL.
- `--controls` can select subsets. A missing C result reduces the central set; the classifier reports `all_central_agree` only for actually available central controls.

## 6. Procedure (owner-run later)

Use commands in `RUN_INSTRUCTIONS.md`; each is a single-line PowerShell command. Recommended staged sequence:

1. Run Python/stdlib comparison A,B,D,E,F to inspect baseline/reference agreement without checkpoint loading.
2. Run instrumented mode C in the torch environment with frozen checkpoints via the all-controls comparison.
3. Inspect `comparable_decisions`, `controls.C.last_decision_provenance.hrl_participation`, `controls.E.reference_result`, and `agreement_classification` in the output JSON.
4. Treat classification as trace-grounded evidence for further intervention, not as final causal proof.

## 7. Non-claims

- No HRL superiority is claimed, required or manufactured.
- No control is assumed to use a different mechanism merely from its label.
- The classical reference is not required to imitate TRIL's internal representation.
- The protocol does not modify NEXUS-173-B policy or frozen checkpoints.
- Runtime results remain `NOT_RUN` until the owner executes separately.
