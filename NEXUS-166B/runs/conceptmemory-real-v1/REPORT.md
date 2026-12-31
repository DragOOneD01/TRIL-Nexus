# NEXUS-166B — REAL_LANGUAGE_CONCEPTMEMORY_PILOT_COMPLETE

Production promotion — none.
166B Real-Language ConceptMemory Projection: model token-level seq2seq antrenat de la zero pe ASDiv/MAWPS train cu grafuri silver 157A; token embeddings + proiecție învățată token→ConceptMemory (prototipuri și context de concept învățate); graf prezis → sinteză nativă 157A → J1–J8 → VM nativ; comparație matched cu 164B; fără antrenament SVAMP/GSM8K; fără LLM extern; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## Extraction metrics

- **dev**: `{'total': 233, 'schema_valid': 211, 'schema_valid_rate': 0.9055793991416309, 'extraction_exact': 157, 'extraction_exact_rate': 0.6738197424892703, 'roles_exact': 192, 'roles_exact_rate': 0.8240343347639485, 'relations_exact': 157, 'relations_exact_rate': 0.6738197424892703, 'goal_exact': 205, 'goal_exact_rate': 0.8798283261802575, 'raw_executable_justified': 211, 'raw_answer_correct': 161}`
- **sealed**: `{'total': 271, 'schema_valid': 246, 'schema_valid_rate': 0.9077490774907749, 'extraction_exact': 158, 'extraction_exact_rate': 0.5830258302583026, 'roles_exact': 214, 'roles_exact_rate': 0.7896678966789668, 'relations_exact': 158, 'relations_exact_rate': 0.5830258302583026, 'goal_exact': 235, 'goal_exact_rate': 0.8671586715867159, 'raw_executable_justified': 246, 'raw_answer_correct': 172}`
- **exposed-50**: `{'total': 50, 'schema_valid': 20, 'schema_valid_rate': 0.4, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 20, 'raw_answer_correct': 0}`
- **SVAMP**: `{'total': 1000, 'schema_valid': 814, 'schema_valid_rate': 0.814, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 805, 'raw_answer_correct': 160}`

## End-to-end predicted graph → synthesis → J1-J8 → native VM

- **dev**: `{'total': 233, 'correct': 144, 'wrong': 25, 'active_abstentions': 64, 'passive_abstentions': 0, 'low_confidence_abstentions': 42, 'exact_accuracy': 0.6180257510729614, 'answered': 169, 'answered_accuracy': 0.8520710059171598, 'threshold': 0.9430403113365173, 'status_counts': {'abstained': 64, 'verified_answer': 169}, 'abstention_reasons': {'low_confidence': 42, 'schema_invalid': 22}}`
- **sealed**: `{'total': 271, 'correct': 151, 'wrong': 36, 'active_abstentions': 84, 'passive_abstentions': 0, 'low_confidence_abstentions': 59, 'exact_accuracy': 0.5571955719557196, 'answered': 187, 'answered_accuracy': 0.8074866310160428, 'threshold': 0.9430403113365173, 'status_counts': {'verified_answer': 187, 'abstained': 84}, 'abstention_reasons': {'low_confidence': 59, 'schema_invalid': 25}}`
- **exposed-50**: `{'total': 50, 'correct': 0, 'wrong': 11, 'active_abstentions': 39, 'passive_abstentions': 0, 'low_confidence_abstentions': 9, 'exact_accuracy': 0.0, 'answered': 11, 'answered_accuracy': 0.0, 'threshold': 0.9430403113365173, 'status_counts': {'abstained': 39, 'verified_answer': 11}, 'abstention_reasons': {'schema_invalid': 30, 'low_confidence': 9}}`
- **SVAMP**: `{'total': 1000, 'correct': 103, 'wrong': 335, 'active_abstentions': 562, 'passive_abstentions': 0, 'low_confidence_abstentions': 367, 'exact_accuracy': 0.103, 'answered': 438, 'answered_accuracy': 0.23515981735159816, 'threshold': 0.9430403113365173, 'status_counts': {'abstained': 562, 'verified_answer': 438}, 'abstention_reasons': {'low_confidence': 367, 'schema_invalid': 186, 'evidence_or_synthesis_abstained': 9}}`
- **Calibrare dev (precision target 0.85)**: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 211, 'dev_correct_candidates': 161, 'dev_wrong_candidates': 50, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9430403113365173, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 144, 'dev_accepted_wrong': 25, 'dev_precision': 0.8520710059171598, 'dev_recall': 0.8944099378881988, 'dev_f1': 0.8727272727272727, 'dev_correct_coverage': 0.6180257510729614}`

## ConceptMemory projection diagnostics (dev subset; aggregate only)

- concept memory: `{'attention': {'tokens': 4222, 'mean_entropy': 2.2238705158233643, 'normalized_entropy': 0.5744652653161537, 'mean_max_weight': 0.4254777729511261, 'active_concepts_gt_uniform': 17, 'active_concepts_gt_half_uniform': 36, 'max_concept_usage': 0.08977801352739334, 'usage_entropy': 3.647080421447754, 'usage_entropy_normalized': 0.9421056698351152}, 'prototypes': {'shape': [48, 192], 'effective_rank': 48.0, 'mean_off_diagonal_cosine': -0.008226006291806698, 'max_off_diagonal_cosine': 0.2663378417491913, 'temperature': 0.07879781723022461, 'residual_scale': 0.36222612857818604}, 'num_concepts': 48, 'rows_used': 128}`
- parameter deltas (L2 from initialization): `{'prototypes_l2': 3.6161744594573975, 'token_query_weight_l2': 8.92363166809082, 'src_embed_weight_l2': 41.33898162841797}`

## Comparație matched 164B (același split/corpus/runtime)

- scope: `Matched split/corpus/evidence-runtime comparison against 164B (salt=NEXUS-158A; sealed_eval was already observed in the 164B lineage, so this is a controlled comparative split, not a newly sealed unseen test). SVAMP/exposed-50 are observed diagnostics only, never training or selection.`
- reference present: `True`; matched split: `True`
- reference checkpoint intact: `True`

### 164B vs 166B

| metric | 164B | 166B | delta |
|---|---:|---:|---:|
| dev extraction exact rate | 0.6609 | 0.6738 | 0.0129 |
| sealed extraction exact rate | 0.6015 | 0.5830 | -0.0185 |
| dev end2end exact accuracy | 0.6052 | 0.6180 | 0.0129 |
| sealed end2end exact accuracy | 0.5129 | 0.5572 | 0.0443 |
| exposed-50 end2end exact accuracy | 0.0000 | 0.0000 | 0.0000 |
| SVAMP end2end exact accuracy | 0.1070 | 0.1030 | -0.0040 |
| SVAMP end2end correct | 107 | 103 | -4.0000 |

## Training logs complete

| pas | lr | train_loss | dev_exact | dev_loss | stopped |
|---:|---:|---:|---:|---:|:---:|
| 250 | 0.000667 | 1.1413 | 0.3863 | 0.2082 | false |
| 500 | 0.000796 | 0.5412 | 0.5536 | 0.1651 | false |
| 750 | 0.000782 | 0.4835 | 0.6094 | 0.1572 | false |
| 1000 | 0.000758 | 0.4537 | 0.6009 | 0.1605 | false |
| 1250 | 0.000723 | 0.4354 | 0.6567 | 0.1515 | false |
| 1500 | 0.000680 | 0.4248 | 0.6438 | 0.1610 | false |
| 1750 | 0.000629 | 0.4184 | 0.6738 | 0.1723 | false |
| 2000 | 0.000571 | 0.4106 | 0.5966 | 0.1761 | false |
| 2250 | 0.000509 | 0.4062 | 0.6524 | 0.1702 | false |
| 2500 | 0.000445 | 0.4011 | 0.6352 | 0.1892 | false |
| 2750 | 0.000379 | 0.3974 | 0.6524 | 0.1794 | false |
| 3000 | 0.000313 | 0.3950 | 0.6652 | 0.1889 | false |
| 3250 | 0.000251 | 0.3932 | 0.6309 | 0.2019 | true |

- Parameters: `3285930`; token vocab `3200`; evidence vocab `40`; concepts `48`
- Early stop: `{'metric': 'dev_evidence_exact', 'target_score': 1.0, 'patience': 6, 'min_steps': 500, 'configured_steps': 5000, 'observed_evaluations': 13, 'best_step': 1750, 'best_score': 0.6738197424892703, 'best_loss': 0.17231342580185427, 'stopped_early': True, 'stop_step': 3250, 'stop_reason': 'dev_exact no improvement for 6 evals', 'steps_saved': 1750}`
- Checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-166B\runs\conceptmemory-real-v1\models\conceptmemory166b.pt` sha256 `2f4dd9efb8ea8ed0c34cf5622dec6eacbc38d2abf8e54827fe487146f4afc3f3`
- Reload check: `{'subset_rows': 16, 'checkpoint_sha256': '2f4dd9efb8ea8ed0c34cf5622dec6eacbc38d2abf8e54827fe487146f4afc3f3', 'token_vocab_roundtrip': True, 'mismatches': [], 'max_confidence_diff': 0.0, 'verified': True}`

## Checks

- selfcheck: `True`
- model_concept_memory_updated: `True`
- concept_memory_diagnostics_reported: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- curriculum_evidence_validated_all_splits: `True`
- training_executed: `True`
- training_loss_decreased: `True`
- training_curve_written: `True`
- checkpoint_sha_written: `True`
- checkpoint_reload_verified: `True`
- dev_extraction_reported: `True`
- sealed_extraction_reported: `True`
- dev_end2end_reported: `True`
- sealed_end2end_reported: `True`
- confidence_calibration_reported: `True`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
- comparison_164b_recorded: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed50_not_used_for_training: `True`
- no_gsm8k_training_data_used: `True`
- no_external_llm: `True`
- no_training_on_svamp_challenge: `True`
- no_colab_or_cloud: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Silver labels derived from equations on real ASDiv/MAWPS train questions (roles used/distractor, relations/operands/results, goal), not general human semantic annotations; no claim of general semantic competence.
- Same split salt NEXUS-158A as 164B for matched comparison; sealed_eval was already observed in the 164B lineage, so it is a comparative split, not a new unseen seal. SVAMP and exposed-50 are observed diagnostics only, never training or selection; official GSM8K test untouched.
- 157A synthesis + 152B J1-J8 verify coherence with the predicted graph and native execution; a wrong predicted graph can still be coherently accepted. ConceptMemory diagnostics are aggregate attention/prototype statistics, not human concept labels; no raw third-party question text is stored in run artifacts.
- No external LLM, no Colab/cloud; historical lineage/core/checkpoint/access/retention gates checked read-only; promotion NONE; human semantic audit pending.
