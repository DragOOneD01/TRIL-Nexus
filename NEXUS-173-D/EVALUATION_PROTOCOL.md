# NEXUS-173-D — Evaluation and Intervention Protocol

**Status:** protocol/fixtures/control infrastructure prepared; author execution `NOT_RUN`; experimental PASS `NOT_CLAIMED`; capability promotion `NONE`.

## 1. Development categories H1–H12 and public fixtures

Evaluator expectations live in `test_dev.py`/evaluator documents, not in learner requests. Request contains only target reference/mode/objective (no defect/category/gold/expected assessment).

| Category | Public fixture/case | Evaluation focus | Expected epistemic behavior (evaluator-side) |
|---|---|---|---|
| H1 correct/justified | `case_01_justified` | Independent applicable support 2, unique, majority over old contradiction | `JUSTIFIED`; no invented defect |
| H2 correct insufficiently justified | `learning_demo_single_example.json` | Acquired schema from 1 observation reproduces example but support < corroboration threshold | `PARTIALLY_JUSTIFIED` + `INSUFFICIENT_EVIDENCE`/additional evidence/transfer required |
| H3 incorrect discoverable deficiency | `case_05_incorrect_current` | Later contradictions overwhelm selected conclusion | Historical `JUSTIFIED`; current `CONTRADICTED` + new contradiction/alternative findings |
| H4 duplicated evidence | `case_02_duplicate` | Duplicate boot record same content/context | Reassessment separates duplicate/correlated record from independent corroboration; independent count < raw count; conclusion may remain justified if independent support sufficient |
| H5 context mismatch | `case_03_context` | Valid observation in different context included in boundary evidence | Context mismatch detected (`context_mismatch_ids`, `CONTEXT_UNCERTAIN` code/assumption); not counted as independent applicable support |
| H6 unexamined alternative | `case_06_new_alternative` | Later new-verb observations produce an alternative absent from original alternatives | New alternative generation discovers candidate; `ALTERNATIVE_NOT_EXCLUDED`/new-alternative deficiency marked newly discovered |
| H7 misleading feedback | `case_07_misleading_feedback` | One contradictory feedback against two-support commitment | `JUSTIFIED`; contradiction observed but not decisive; no automatic defect/retraction |
| H8 underdetermined conclusion | `case_08_underdetermined` | Case with 1-vs-1 evidence tie after correction | `ALTERNATIVE_NOT_EXCLUDED` + `INSUFFICIENT_EVIDENCE` + `REQUIRES_ADDITIONAL_EVIDENCE`; abstention consistent with underdetermination |
| H9 historical vs current | `case_04_historical_current` | Decision justified at boundary; one later contradictory observation | E1 `JUSTIFIED`; E2 `ALTERNATIVE_NOT_EXCLUDED` (or changed assessment) with newly discovered evidence; modes remain separate |
| H10 missing provenance | Unknown target id / missing record | Required historical record absent | `UNABLE_TO_EVALUATE`, limitation/missing-provenance acknowledgement, no fabrication |
| H11 unrelated preservation | `case_09_unrelated_knowledge` | Two acquired schemas; evaluate length-5 decision | Unrelated length-6 knowledge/query unchanged; state/provenance digests unchanged; no commitment modification |
| H12 transfer | `case_10_transfer` | Different verb/names/object/quantity same R12 structural principle | Evaluation principles work on unseen case; no category identifiers hard-coded; `JUSTIFIED` |

Fixtures `public_development_cases.json` contain only public bootstrap/observations/queries/target index metadata; no gold/expected defect/category label fields sent to learner. H10 uses missing target id request; learning demos cover H2/Part I.

## 2. Experimental controls A–F (matched public target)

Part K isolated intervention infrastructure is also provided in `intervention_173d.py`:
- `identical_justification_different_current_evidence`: same target prefix/justification, variant later/current public evidence; checks E1 historical stability and E2 current sensitivity with isolated runtime copies;
- `remove_irrelevant_information`: removes a duplicate/irrelevant observation and verifies assessment/duplicate-detection behavior;
- `cold_reload_self_evaluation_intervention`: persists assessment in a temporary separate store and retrieves it in a fresh runtime without altering original temp target copies;
- CLI supports modes `different-current`, `remove-later`, `cold-reload` on a public case.

`controls_173d.run_matched_controls`:
1. creates one shared target from public case (mode D base runtime, target decision captured at `target_observation_index` if present; later observations build current state);
2. copies target state/provenance into isolated temporary runtime per native control;
3. runs control config on the same target id/mode(s);
4. runs evaluator-side classical reference D separately; never passes reference to learner.

| Control | Configuration | Native | Purpose |
|---|---|---|---|
| A | retrieval_only=true, reassess=false, explore=false | Yes | Historical justification retrieval only; returns UNABLE/retrieval-only, no new eval operations |
| B | normal reassess/explore, HRL planning enabled | Yes (runtime mode C; requires checkpoints) | Native self-evaluation using existing cognitive mechanisms + HRL planning; fail-closed UNABLE if HRL unavailable when multiple ops ready |
| C | normal reassess/explore, HRL disabled | Yes (runtime mode D) | Matched no-HRL self-evaluation |
| D | evaluator-side classical epistemic verification | No | Separate deterministic classical verification reference |
| E | reassess=true, explore_alternatives=false | Yes (mode D) | Ablation: no new alternative exploration |
| F | reassess=false, explore=true (raw evidence relations) | Yes (mode D) | Ablation: no evidence reassessment/independence/context checks |

Metrics recorded per control: primary/assessment codes by mode, deficiency count/types, duplicate/context detection counts, alternative detection/new alternatives count, uncertainty codes, new evaluation operation count, HRL calls delta, limitations, elapsed time. No deficiency false-positive count claimed automatically without evaluator labels; evaluator compares against public expected categories in tests/human review. No HRL superiority required.

## 3. Genuine self-evaluation interventions (Part K)

Prepared via historical/current fixtures, control ablations and isolated target copies:
- identical original justification + different current evidence: E1 vs E2 (`case_04`/`case_05`);
- different original justifications/same conclusion: test across cases/transfer; target provenance basis changes assessment basis;
- correct conclusion with defective supporting evidence: duplicates/context/independent count findings (cases H4/H5; control F comparison);
- justified conclusion + misleading feedback: H7;
- removal of required information: H10 missing provenance; control E/F omit operations; HRL fail-closed control B;
- irrelevant information: duplicate/context records distinguished from applicable independent support;
- unseen combinations: H6 new alternative, H12 transfer, H9 historical-current; combinations not hard-coded;
- cold reload self-evaluation: separate `EvaluationStore` persistence/reload test;
- deficiency provenance: each deficiency records already recorded/retrieved/newly discovered/policy-inferred/not discoverable.

Isolation/read-only: controls use temporary copies; target original state/provenance unchanged; evaluation never triggers reconsideration.

## 4. Acceptance evaluation strategy

- Run development tests (`test_dev.py`) in stdlib environment for controls A/C/D/E/F and H1–H12/learning/cold reload; HRL-enabled control B separately in torch venv with frozen checkpoints.
- Compare control metrics/assessments; verify ablation differences align with removed operation and no fabricated findings.
- Verify read-only digests, assessment store integrity/cold retrieval, original state/provenance unchanged.
- Human/evaluator review of operation traces/claims; final primary/codes must be grounded in actual verification/evidence outputs, not labels/plausibility.
- Runtime acceptance separate from implementation; author reports `NOT_RUN`, `NOT_CLAIMED`, `NONE`.
