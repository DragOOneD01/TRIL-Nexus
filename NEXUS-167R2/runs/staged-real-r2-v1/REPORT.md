# NEXUS-167R2 — PARTIAL_OR_FAILED

Production promotion — none.
167 Staged Real-Language ConceptMemory: L (litere/ortografie) → W (cuvinte → ConceptMemory) → P (fraze simple) → C (fraze compuse), cu competențe anterioare înghețate/reutilizate, Academy-style safe-step rollback + LR halving, replay + KL/cosine distillation în Stage C, controale no-letters/no-words și comparație matched cu 164B; fără antrenament SVAMP/GSM8K; fără LLM extern; promotion NONE.

protocol_gates_all_true — `False`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `UNKNOWN`
promotion — `NONE`.

## Stage evidence (ordered L→W→P→C)

- stage split threshold (train relation count <=): `1`; counts `{'train_simple': 1339, 'train_composed': 731, 'dev_simple': 152, 'dev_composed': 81, 'sealed_simple': 176, 'sealed_composed': 95, 'train_relation_histogram': {'1': 1339, '2': 713, '3': 12, '4': 4, '5': 2}}`
- word types: total `3138`, train `2819`, heldout `319`
- **Stage L letters**: heldout char accuracy `0.25390625` (threshold `0.4`, mastery `False`); rollbacks `4`, LR halvings `4`
- **Stage W words**: dev micro-F1 `0.8820375335120644` / macro-F1 `0.8569128937651509` / exact-set `0.5236051502145923` (threshold micro `0.55` macro `0.25`, mastery `True`); sealed micro-F1 `0.8623481781376519`; rollbacks `0`, LR halvings `0`
- **Stage P phrases (simple dev)**: extraction exact `0.6447368421052632` / end2end `0.34210526315789475` (threshold `0.4` / `0.3`, mastery `True`); rollbacks `2`, LR halvings `2`
- **Stage C composed**: full dev extraction `0.6008583690987125` / end2end `0.24892703862660945`; sealed extraction `0.5793357933579336` / end2end `0.2066420664206642` (threshold `0.35` / `0.3`, mastery `False`); rollbacks `3`, LR halvings `3`
- prior-stage retention: Stage W max param diff `0.0` (retained `True`); Stage P simple-dev extraction `0.6447368421052632` → Stage C simple-dev extraction `0.618421052631579` (retained `True`)

## René transfer controls

- no-letters Stage W: dev micro-F1 `0.8809286898839137` vs main `0.8820375335120644` → gain `0.0011088436281506686`
- no-words Stage P: dev simple extraction exact `0.6842105263157895` vs main `0.6447368421052632` → gain `-0.03947368421052633`

## ConceptMemory projection diagnostics (Stage W, dev)

- `{'metrics': {'total': 233, 'exact_set': 122, 'exact_set_rate': 0.5236051502145923, 'micro_tp': 1316, 'micro_fp': 202, 'micro_fn': 150, 'micro_precision': 0.8669301712779973, 'micro_recall': 0.897680763983629, 'micro_f1': 0.8820375335120644, 'macro_f1': 0.8569128937651509, 'per_label': [{'label': 'op_add', 'support': 100, 'tp': 91, 'fp': 21, 'fn': 9, 'precision': 0.8125, 'recall': 0.91, 'f1': 0.8584905660377358}, {'label': 'op_sub', 'support': 114, 'tp': 101, 'fp': 21, 'fn': 13, 'precision': 0.8278688524590164, 'recall': 0.8859649122807017, 'f1': 0.8559322033898306}, {'label': 'op_mul', 'support': 50, 'tp': 39, 'fp': 4, 'fn': 11, 'precision': 0.9069767441860465, 'recall': 0.78, 'f1': 0.8387096774193548}, {'label': 'op_div', 'support': 37, 'tp': 36, 'fp': 8, 'fn': 1, 'precision': 0.8181818181818182, 'recall': 0.972972972972973, 'f1': 0.8888888888888891}, {'label': 'op_frac_of', 'support': 0, 'tp': 0, 'fp': 0, 'fn': 0, 'precision': None, 'recall': None, 'f1': None}, {'label': 'root_add', 'support': 57, 'tp': 45, 'fp': 20, 'fn': 12, 'precision': 0.6923076923076923, 'recall': 0.7894736842105263, 'f1': 0.7377049180327868}, {'label': 'root_sub', 'support': 93, 'tp': 84, 'fp': 21, 'fn': 9, 'precision': 0.8, 'recall': 0.9032258064516129, 'f1': 0.8484848484848486}, {'label': 'root_mul', 'support': 46, 'tp': 37, 'fp': 5, 'fn': 9, 'precision': 0.8809523809523809, 'recall': 0.8043478260869565, 'f1': 0.8409090909090908}, {'label': 'root_div', 'support': 37, 'tp': 36, 'fp': 7, 'fn': 1, 'precision': 0.8372093023255814, 'recall': 0.972972972972973, 'f1': 0.9}, {'label': 'role_all_used', 'support': 190, 'tp': 168, 'fp': 11, 'fn': 22, 'precision': 0.9385474860335196, 'recall': 0.8842105263157894, 'f1': 0.9105691056910569}, {'label': 'role_has_distractor', 'support': 43, 'tp': 37, 'fp': 36, 'fn': 6, 'precision': 0.5068493150684932, 'recall': 0.8604651162790697, 'f1': 0.6379310344827587}, {'label': 'qty_1', 'support': 0, 'tp': 0, 'fp': 0, 'fn': 0, 'precision': None, 'recall': None, 'f1': None}, {'label': 'qty_2', 'support': 127, 'tp': 108, 'fp': 3, 'fn': 19, 'precision': 0.972972972972973, 'recall': 0.8503937007874016, 'f1': 0.907563025210084}, {'label': 'qty_3plus', 'support': 106, 'tp': 101, 'fp': 14, 'fn': 5, 'precision': 0.8782608695652174, 'recall': 0.9528301886792453, 'f1': 0.9140271493212669}, {'label': 'rel_1', 'support': 152, 'tp': 131, 'fp': 12, 'fn': 21, 'precision': 0.916083916083916, 'recall': 0.8618421052631579, 'f1': 0.888135593220339}, {'label': 'rel_2', 'support': 79, 'tp': 69, 'fp': 19, 'fn': 10, 'precision': 0.7840909090909091, 'recall': 0.8734177215189873, 'f1': 0.8263473053892215}, {'label': 'rel_3plus', 'support': 2, 'tp': 0, 'fp': 0, 'fn': 2, 'precision': None, 'recall': 0.0, 'f1': None}, {'label': 'goal_quantity', 'support': 0, 'tp': 0, 'fp': 0, 'fn': 0, 'precision': None, 'recall': None, 'f1': None}, {'label': 'goal_computed', 'support': 233, 'tp': 233, 'fp': 0, 'fn': 0, 'precision': 1.0, 'recall': 1.0, 'f1': 1.0}]}, 'attention': {'attention': {'tokens': 4222, 'mean_entropy': 0.3212152421474457, 'normalized_entropy': 0.1090921715206951, 'mean_max_weight': 0.8996508121490479, 'active_concepts_gt_uniform': 1, 'max_concept_usage': 0.8863453269004822}, 'prototypes': {'shape': [19, 192], 'effective_rank': 19.0, 'mean_off_diagonal_cosine': 0.1023545190691948, 'temperature': 0.0598660483956337, 'residual_scale': 0.20000000298023224}}}`

## Final extraction metrics

- **dev**: `{'total': 233, 'schema_valid': 208, 'schema_valid_rate': 0.8927038626609443, 'extraction_exact': 140, 'extraction_exact_rate': 0.6008583690987125, 'roles_exact': 186, 'roles_exact_rate': 0.7982832618025751, 'relations_exact': 140, 'relations_exact_rate': 0.6008583690987125, 'goal_exact': 195, 'goal_exact_rate': 0.8369098712446352, 'raw_executable_justified': 204, 'raw_answer_correct': 145}`
- **sealed**: `{'total': 271, 'schema_valid': 242, 'schema_valid_rate': 0.8929889298892989, 'extraction_exact': 157, 'extraction_exact_rate': 0.5793357933579336, 'roles_exact': 225, 'roles_exact_rate': 0.8302583025830258, 'relations_exact': 157, 'relations_exact_rate': 0.5793357933579336, 'goal_exact': 238, 'goal_exact_rate': 0.8782287822878229, 'raw_executable_justified': 241, 'raw_answer_correct': 169}`
- **exposed-50**: `{'total': 50, 'schema_valid': 15, 'schema_valid_rate': 0.3, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 15, 'raw_answer_correct': 0}`
- **SVAMP**: `{'total': 1000, 'schema_valid': 650, 'schema_valid_rate': 0.65, 'extraction_exact': 0, 'extraction_exact_rate': 0.0, 'roles_exact': 0, 'roles_exact_rate': 0.0, 'relations_exact': 0, 'relations_exact_rate': 0.0, 'goal_exact': 0, 'goal_exact_rate': 0.0, 'raw_executable_justified': 648, 'raw_answer_correct': 125}`

## Final end-to-end predicted graph → synthesis → native VM

- **dev**: `{'total': 233, 'correct': 58, 'wrong': 10, 'active_abstentions': 165, 'passive_abstentions': 0, 'low_confidence_abstentions': 136, 'exact_accuracy': 0.24892703862660945, 'answered': 68, 'answered_accuracy': 0.8529411764705882, 'threshold': 0.9700446128845215, 'status_counts': {'abstained': 165, 'verified_answer': 68}, 'abstention_reasons': {'low_confidence': 136, 'evidence_or_synthesis_abstained': 4, 'schema_invalid': 25}}`
- **sealed**: `{'total': 271, 'correct': 56, 'wrong': 10, 'active_abstentions': 205, 'passive_abstentions': 0, 'low_confidence_abstentions': 175, 'exact_accuracy': 0.2066420664206642, 'answered': 66, 'answered_accuracy': 0.8484848484848485, 'threshold': 0.9700446128845215, 'status_counts': {'verified_answer': 66, 'abstained': 205}, 'abstention_reasons': {'low_confidence': 175, 'schema_invalid': 29, 'evidence_or_synthesis_abstained': 1}}`
- **exposed-50**: `{'total': 50, 'correct': 0, 'wrong': 0, 'active_abstentions': 50, 'passive_abstentions': 0, 'low_confidence_abstentions': 15, 'exact_accuracy': 0.0, 'answered': 0, 'answered_accuracy': None, 'threshold': 0.9700446128845215, 'status_counts': {'abstained': 50}, 'abstention_reasons': {'low_confidence': 15, 'schema_invalid': 35}}`
- **SVAMP**: `{'total': 1000, 'correct': 51, 'wrong': 121, 'active_abstentions': 828, 'passive_abstentions': 0, 'low_confidence_abstentions': 476, 'exact_accuracy': 0.051, 'answered': 172, 'answered_accuracy': 0.29651162790697677, 'threshold': 0.9700446128845215, 'status_counts': {'abstained': 828, 'verified_answer': 172}, 'abstention_reasons': {'schema_invalid': 350, 'low_confidence': 476, 'evidence_or_synthesis_abstained': 2}}`
- calibration: `{'target_min_precision': 0.85, 'dev_total': 233, 'dev_candidates': 204, 'dev_correct_candidates': 145, 'dev_wrong_candidates': 59, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only', 'threshold': 0.9700446128845215, 'policy': 'maximize dev accepted correct subject to accepted precision >= target_min_precision; ties prefer fewer wrong then higher threshold', 'dev_accepted_correct': 58, 'dev_accepted_wrong': 10, 'dev_precision': 0.8529411764705882, 'dev_recall': 0.4, 'dev_f1': 0.5446009389671361, 'dev_correct_coverage': 0.24892703862660945}`

## Comparație matched 164B (non-staged baseline)

- scope: `Matched split/corpus/evidence-runtime comparison against 164B (salt=NEXUS-158A; sealed_eval was already observed in the 164B lineage, so this is a controlled comparative split, not a newly sealed unseen test). 164B is the non-staged baseline; 167 adds L->W->P->C staged competence reuse.`
- reference present: `True`; matched split: `True`; checkpoint intact: `True`

### 164B vs 167

| metric | 164B | 167 | delta |
|---|---:|---:|---:|
| dev extraction exact rate | 0.6609 | 0.6009 | -0.0601 |
| sealed extraction exact rate | 0.6015 | 0.5793 | -0.0221 |
| dev end2end exact accuracy | 0.6052 | 0.2489 | -0.3562 |
| sealed end2end exact accuracy | 0.5129 | 0.2066 | -0.3063 |
| exposed-50 end2end exact accuracy | 0.0000 | 0.0000 | 0.0000 |
| SVAMP end2end exact accuracy | 0.1070 | 0.0510 | -0.0560 |
| SVAMP end2end correct | 107 | 51 | -56.0000 |

## Stage C training logs

- step `100` lr `0.000800` train_loss `1.6309` replay_ce `0.4308847486972809` kl `0.024348516017198563` cos_loss `0.13121885061264038` composed_exact `14/32` simple_exact `25/32` rollback `False` reason `None`
- step `200` lr `0.000400` train_loss `1.3172` replay_ce `0.49159663915634155` kl `0.060843996703624725` cos_loss `0.13056820631027222` composed_exact `10/32` simple_exact `25/32` rollback `True` reason `safe_history_floor`
- step `300` lr `0.000200` train_loss `1.2846` replay_ce `0.41388413310050964` kl `0.026840606704354286` cos_loss `0.11546874046325684` composed_exact `17/32` simple_exact `25/32` rollback `True` reason `safe_history_floor`
- step `400` lr `0.000100` train_loss `1.2682` replay_ce `0.4391111135482788` kl `0.023629944771528244` cos_loss `0.11601704359054565` composed_exact `18/32` simple_exact `25/32` rollback `True` reason `safe_history_floor`
- step `500` lr `0.000100` train_loss `1.2678` replay_ce `0.4051661193370819` kl `0.02321392297744751` cos_loss `0.11445355415344238` composed_exact `17/32` simple_exact `25/32` rollback `False` reason `None`
- step `600` lr `0.000100` train_loss `1.2306` replay_ce `0.39658471941947937` kl `0.018395259976387024` cos_loss `0.10915231704711914` composed_exact `18/32` simple_exact `24/32` rollback `False` reason `None`
- step `700` lr `0.000100` train_loss `1.2063` replay_ce `0.5187406539916992` kl `0.02962636575102806` cos_loss `0.11279106140136719` composed_exact `20/32` simple_exact `24/32` rollback `False` reason `None`
- step `800` lr `0.000100` train_loss `1.1677` replay_ce `0.4052972197532654` kl `0.023631738498806953` cos_loss `0.10035842657089233` composed_exact `21/32` simple_exact `24/32` rollback `False` reason `None`
- step `900` lr `0.000100` train_loss `1.1520` replay_ce `0.4169341027736664` kl `0.01841738075017929` cos_loss `0.09626275300979614` composed_exact `22/32` simple_exact `25/32` rollback `False` reason `None`
- step `1000` lr `0.000100` train_loss `1.1425` replay_ce `0.4032500088214874` kl `0.020793933421373367` cos_loss `0.09778773784637451` composed_exact `24/32` simple_exact `24/32` rollback `False` reason `None`
- step `1100` lr `0.000100` train_loss `1.1368` replay_ce `0.41790658235549927` kl `0.02316155470907688` cos_loss `0.1009557843208313` composed_exact `23/32` simple_exact `24/32` rollback `False` reason `None`
- step `1200` lr `0.000100` train_loss `1.1179` replay_ce `0.43020349740982056` kl `0.020101912319660187` cos_loss `0.10003656148910522` composed_exact `24/32` simple_exact `23/32` rollback `False` reason `None`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- curriculum_evidence_validated_all_splits: `True`
- staged_word_type_split: `True`
- stage_l_executed: `True`
- stage_w_executed: `True`
- stage_p_executed: `True`
- stage_c_executed: `True`
- sequential_stage_lineage: `True`
- stage_l_mastery: `False`
- stage_w_mastery: `True`
- stage_p_mastery: `True`
- stage_c_mastery: `False`
- concept_memory_diagnostics_reported: `True`
- academy_safe_step_protocol: `True`
- academy_replay_and_distillation: `True`
- stage_w_frozen_retention: `True`
- prior_stage_phrase_retention: `True`
- rene_transfer_controls_reported: `True`
- comparison_164b_recorded: `True`
- training_executed: `True`
- training_curves_written: `True`
- checkpoint_sha_written: `True`
- dev_extraction_reported: `True`
- sealed_extraction_reported: `True`
- dev_end2end_reported: `True`
- sealed_end2end_reported: `True`
- confidence_calibration_reported: `True`
- exposed50_regression_reported: `True`
- svamp_regression_reported: `True`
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

- Staged curriculum is derived from real ASDiv/MAWPS train rows only; stage concepts/relations are equation-derived silver annotations, not general human semantics.
- Same split salt NEXUS-158A as 164B for matched comparison; sealed_eval was already observed in the 164B lineage, so it is a comparative split, not a new unseen seal. SVAMP and exposed-50 are observed diagnostics only; official GSM8K test untouched.
- Transfer controls report empirical gains; structural reuse is enforced by frozen Stage L→W→P checkpoints and Stage C replay/retention. Negative or zero gain is reported honestly, not hidden. Mastery thresholds are declared stage floors, not a universal 0.90 competence claim.
- Aggregate diagnostics only; no raw third-party question text stored. No LLM/Colab/cloud; historical lineage/core/checkpoint/access/retention read-only; promotion NONE; human semantic audit pending.
