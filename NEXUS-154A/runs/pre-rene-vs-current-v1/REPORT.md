# NEXUS-154A — COMPARISON_COMPLETE

Production promotion — none.
Comparație controlată pre-René vs curent pe același split real sigilat, exposed-50 și SVAMP; fără antrenament; fără GSM8K test; fără LLM extern; promotion NONE.

capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Definirea celor două metode

- **Pre-René (151)**: model frozen NEXUS-151 antrenat de la zero pe curriculum nostru sintetic de sloturi, semnături acoperite originale 151, fără strat evidence-graph/J1-J8, fără antrenament pe corpus real.
- **Curent (153CR3R1)**: checkpoint frozen 153CR3R1 antrenat pe corpusul real ASDiv/MAWPS (warm-start 151) dacă rularea există; altfel brațul curent este raportat lipsă și comparația rămâne incompletă.
- Ambele brațe folosesc același split salted `NEXUS-153CR3`, aceeași calibrare de siguranță pe dev (wrong <= correct, fallback abstain-all), același runtime slot/planner/verificare; nu se antrenează nimic aici.

## Rezultate

- **Pre-René sealed real**: corect=1/243, greșite=4, abțineri=238, raw_top_corect=28, raw_program_exact=26; la prag original 0.8: corect=25, greșite=140, abțineri=78
- **Curent sealed real**: corect=74/243, greșite=49, abțineri=120, raw_top_corect=105, raw_program_exact=98
- **Pre-René exposed-50 regression**: corect=0/50, greșite=1, abțineri=49, raw_top_corect=1, raw_program_exact=0
- **Curent exposed-50 regression**: corect=0/50, greșite=14, abțineri=36, raw_top_corect=0, raw_program_exact=0
- **Pre-René SVAMP observed regression**: corect=1/1000, greșite=1, abțineri=998, raw_top_corect=72, raw_program_exact=0
- **Curent SVAMP observed regression**: corect=48/1000, greșite=308, abțineri=644, raw_top_corect=110, raw_program_exact=0

## Calibrare dev-only

- Pre-René: `{'threshold': 0.9999752640724182, 'policy': 'maximize dev accepted correct subject to accepted wrong <= accepted correct; ties prefer fewer wrong then higher threshold', 'dev_total': 242, 'dev_candidates': 162, 'dev_correct_candidates': 35, 'dev_wrong_candidates': 127, 'dev_accepted_correct': 1, 'dev_accepted_wrong': 0, 'dev_precision': 1.0, 'dev_recall': 0.02857142857142857, 'dev_f1': 0.05555555555555556, 'dev_correct_coverage': 0.004132231404958678, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`
- Curent: `{'threshold': 0.9404274821281433, 'policy': 'maximize dev accepted correct subject to accepted wrong <= accepted correct; ties prefer fewer wrong then higher threshold', 'dev_total': 242, 'dev_candidates': 218, 'dev_correct_candidates': 82, 'dev_wrong_candidates': 136, 'dev_accepted_correct': 57, 'dev_accepted_wrong': 56, 'dev_precision': 0.504424778761062, 'dev_recall': 0.6951219512195121, 'dev_f1': 0.5846153846153846, 'dev_correct_coverage': 0.23553719008264462, 'gold_used_for_calibration': True, 'calibration_scope': 'curriculum dev selection only'}`

## Comparație pereche (dacă brațul curent e disponibil)

- `{'arm_pre': 'pre_rene_151_frozen', 'arm_current': 'current_153cr3r1_real', 'sealed': {'pre': {'total': 243, 'correct': 1, 'wrong': 4, 'active_abstentions': 238, 'exact_accuracy': 0.00411522633744856, 'raw_top_correct': 28, 'raw_top_executable': 198, 'raw_program_exact': 26}, 'current': {'total': 243, 'correct': 74, 'wrong': 49, 'active_abstentions': 120, 'exact_accuracy': 0.3045267489711934, 'raw_top_correct': 105, 'raw_top_executable': 240, 'raw_program_exact': 98}, 'delta_current_minus_pre': {'correct': 73, 'wrong': 45, 'active_abstentions': -118, 'exact_accuracy': 0.3004115226337449, 'raw_top_correct': 77}, 'transitions': {'abstain->correct': 73, 'abstain->abstain': 119, 'abstain->wrong': 46, 'wrong->wrong': 3, 'wrong->abstain': 1, 'correct->correct': 1}}, 'exposed50': {'pre': {'total': 50, 'correct': 0, 'wrong': 1, 'active_abstentions': 49, 'exact_accuracy': 0.0, 'raw_top_correct': 1, 'raw_top_executable': 34, 'raw_program_exact': 0}, 'current': {'total': 50, 'correct': 0, 'wrong': 14, 'active_abstentions': 36, 'exact_accuracy': 0.0, 'raw_top_correct': 0, 'raw_top_executable': 48, 'raw_program_exact': 0}, 'delta_current_minus_pre': {'correct': 0, 'wrong': 13, 'active_abstentions': -13, 'exact_accuracy': 0.0, 'raw_top_correct': -1}, 'transitions': {'abstain->wrong': 14, 'abstain->abstain': 35, 'wrong->abstain': 1}}, 'svamp': {'pre': {'total': 1000, 'correct': 1, 'wrong': 1, 'active_abstentions': 998, 'exact_accuracy': 0.001, 'raw_top_correct': 72, 'raw_top_executable': 635, 'raw_program_exact': 0}, 'current': {'total': 1000, 'correct': 48, 'wrong': 308, 'active_abstentions': 644, 'exact_accuracy': 0.048, 'raw_top_correct': 110, 'raw_top_executable': 948, 'raw_program_exact': 0}, 'delta_current_minus_pre': {'correct': 47, 'wrong': 307, 'active_abstentions': -354, 'exact_accuracy': 0.047, 'raw_top_correct': 38}, 'transitions': {'abstain->wrong': 307, 'abstain->abstain': 644, 'abstain->correct': 47, 'correct->correct': 1, 'wrong->wrong': 1}}}`

## Gates

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- pre_checkpoint_integrity: `True`
- pre_covered_signatures_loaded: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- pre_sealed_reported: `True`
- pre_exposed50_reported: `True`
- svamp_regression_reported: `True`
- current_arm_available: `True`
- current_sealed_reported: `True`
- comparison_written: `True`
- no_training_performed: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed50_not_used_for_training: `True`
- no_external_llm: `True`
- no_gsm8k_training_data_used: `True`
- no_training_on_svamp_challenge: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_promotion: `True`

## Limits

- Pre-René arm este checkpoint-ul frozen 151, nu o re-antrenare; metoda noastră dinainte de René este astfel exact artefactul validat atunci.
- Dacă 153CR3R1 nu a fost rulat, comparația nu poate arăta diferența pe același split; se raportează doar brațul pre-René și gate-ul `current_arm_available=False`.
- SVAMP și exposed-50 sunt regresie/observate, nu unseen; noul split salted este held-out din corpusul aprobat, nu benchmark extern; testul oficial GSM8K rămâne sigilat.
- `promotion = NONE`; audit semantic uman în așteptare.
