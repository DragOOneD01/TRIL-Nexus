# NEXUS-166A — Phase-0 Native Cognitive Language Grounding audit

Read-only static audit + experiment design; no training, no inference, no weight/threshold/core change, no GSM8K access, no external LLM; promotion NONE.

## Checks

- read_only_static_audit: `True`
- all_targets_present: `True`
- all_expected_symbols_present: `True`
- all_summaries_present: `True`
- checkpoints_intact: `True`
- prior_100pct_cold_exam_verified: `True`
- hrl_8_contracts_detected: `True`
- concept_memory_interfaces_present: `True`
- lexical_memory_interfaces_present: `True`
- math_native_verification_interfaces_present: `True`
- prior_164B_semantic_baseline_present: `True`
- prior_164A_hrl_baseline_present: `True`
- prior_163A_structured_raw_gap_present: `True`
- design_166A_present: `True`
- no_training_inference_performed: `True`
- no_raw_third_party_text_stored: `True`
- no_gsm8k_test_access: `True`
- no_external_llm: `True`
- no_promotion: `True`

## Interfaces found

| File | Role | Present | Missing symbols |
|---|---|---:|---|
| `NEXUS-136R3/model136.py` | concept-grounded Factor136 model: ConceptMemory + HRLAdapter + pointer queries | True | — |
| `NEXUS-136R4/model136.py` | 136R4 pooling-fixed Factor136 model | True | — |
| `NEXUS-136R4/run.py` | 136R4 training/cold-exam runner | True | — |
| `NEXUS-136/train136.py` | 136 concept-acquisition trainer | True | — |
| `NEXUS-136R1/corpus136.py` | 136 formal-inventory corpus/concepts | True | — |
| `NEXUS-144B/harness144b.py` | autonomous hypothesis loop: retrieval/HRL/native verify/selection/memory | True | — |
| `NEXUS-144B/probes144b.py` | 144B streams/evidence/memory probes | True | — |
| `NEXUS-145B-R1/probes145b.py` | 145B semantic-category probes | True | — |
| `NEXUS-146R2/language146r2.py` | 146R2 natural-phrasing evidence parser | True | — |
| `NEXUS-146R2/probes146r2.py` | 146R2 unseen-surface/phrasing probes | True | — |
| `NEXUS-139/binding139.py` | lexical alias binding/expansion | True | — |
| `NEXUS-140/binding140.py` | definition acquisition/binding | True | — |
| `NEXUS-143/induce143.py` | progressive category/evidence probes | True | — |
| `NEXUS-126/frontier126.py` | frozen HRL Frontier evidence selector | True | — |
| `NEXUS-128/relational128.py` | candidate-local relational selector | True | — |
| `nexus021r1.py` | HRL contract planner/graph/composer (8 contracts) | True | — |
| `nexus039_frontier_core.py` | frozen Frontier core engine | True | — |
| `NEXUS-086R1/quant086.py` | quantitative role binding/proposals | True | — |
| `NEXUS-151/quantities151.py` | transparent quantities + slot programs | True | — |
| `NEXUS-151/slot_runtime151.py` | slot verifier + stepwise native execution | True | — |
| `NEXUS-157A/evidence157a.py` | real-derived evidence graph schema/parser | True | — |
| `NEXUS-157A/synthesis157a.py` | native evidence-graph synthesizer (strict gap guard) | True | — |
| `NEXUS-162A/model162a.py` | frozen direct concept-math baseline (4 ops/2 pointers) | True | — |

## Prior evidence (verified from summaries)

- 136R4 cold exam 100% all 4 arms: `True`
- 163AR1 structured spec sealed exact: `1.0`; raw single-op exact: `0.4147727272727273`
- 164A HRL arms exact accuracy: `{'dev_singleop': {'A': 0.5, 'B': 0.5, 'C': 0.5, 'D': 0.5, 'E': 1.0}, 'sealed_singleop': {'A': 0.4147727272727273, 'B': 0.4147727272727273, 'C': 0.4147727272727273, 'D': 0.4147727272727273, 'E': 1.0}, 'sealed_full': {'A': 0.2730627306273063, 'B': 0.2730627306273063, 'C': 0.2730627306273063, 'D': 0.2730627306273063, 'E': 1.0}}`
- 164B dev extraction: `{'total': 233, 'schema_valid': 208, 'schema_valid_rate': 0.8927038626609443, 'extraction_exact': 154, 'extraction_exact_rate': 0.6609442060085837, 'roles_exact': 188, 'roles_exact_rate': 0.8068669527896996, 'relations_exact': 154, 'relations_exact_rate': 0.6609442060085837, 'goal_exact': 203, 'goal_exact_rate': 0.871244635193133, 'raw_executable_justified': 208, 'raw_answer_correct': 159}`
- 164B sealed extraction: `{'total': 271, 'schema_valid': 245, 'schema_valid_rate': 0.9040590405904059, 'extraction_exact': 163, 'extraction_exact_rate': 0.6014760147601476, 'roles_exact': 218, 'roles_exact_rate': 0.8044280442804428, 'relations_exact': 163, 'relations_exact_rate': 0.6014760147601476, 'goal_exact': 235, 'goal_exact_rate': 0.8671586715867159, 'raw_executable_justified': 245, 'raw_answer_correct': 174}`
- 164B end-to-end dev/sealed/SVAMP: `{'total': 233, 'correct': 141, 'wrong': 24, 'active_abstentions': 68, 'passive_abstentions': 0, 'low_confidence_abstentions': 43, 'exact_accuracy': 0.6051502145922747, 'answered': 165, 'answered_accuracy': 0.8545454545454545, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 68, 'verified_answer': 165}, 'abstention_reasons': {'low_confidence': 43, 'schema_invalid': 25}}` / `{'total': 271, 'correct': 139, 'wrong': 27, 'active_abstentions': 105, 'passive_abstentions': 0, 'low_confidence_abstentions': 79, 'exact_accuracy': 0.5129151291512916, 'answered': 166, 'answered_accuracy': 0.8373493975903614, 'threshold': 0.9521701335906982, 'status_counts': {'abstained': 105, 'verified_answer': 166}, 'abstention_reasons': {'low_confidence': 79, 'schema_invalid': 26}}` / `{'total': 1000, 'correct': 107, 'wrong': 351, 'active_abstentions': 542, 'passive_abstentions': 0, 'low_confidence_abstentions': 309, 'exact_accuracy': 0.107, 'answered': 458, 'answered_accuracy': 0.2336244541484716, 'threshold': 0.9521701335906982, 'status_counts': {'verified_answer': 458, 'abstained': 542}, 'abstention_reasons': {'low_confidence': 309, 'schema_invalid': 231, 'evidence_or_synthesis_abstained': 2}}`

## 8 HRL contracts detected

- `['recall', 'soft_feedback', 'acquire_program', 'typed_binding', 'verify_repair', 'frontier', 'cost_vm', 'formal_vm']`

## 166A design summary

- Hypothesis: linguistic forms become revisable associations inside TRIL cognitive space (concept prototypes, typed relations, state transformations, HRL/VM verification, memory/cold reload), not an external transformer/parser translator.
- Stages 1-6: word->concept, expression->relation, sentence->state transformation, composition, unseen combinations, new meanings from verbal explanations.
- Mandatory causal interventions: retract/mask/lesion lexical association or concept prototype and measure selective behavioral drop; contrast/negative/unknown/insufficient-evidence probes; native verification/abstention; retention + integrity gates.
- Full design: `DESIGN_166A.md` (SHA in summary).

## Limits

- This is Phase-0 audit/design only (no 166A-1 experiment yet); next implementation requires separate approval. 164B/165A remain comparative baselines; no promotion; human semantic audit pending.
