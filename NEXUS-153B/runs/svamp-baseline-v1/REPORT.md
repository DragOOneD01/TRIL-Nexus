# NEXUS-153B — SEALED_REAL_LANGUAGE_BASELINE

Production promotion — none.
Sealed real-language zero-shot baseline on SVAMP (MIT, 1000 real arithmetic word problems) using frozen 152C evidence extractor + 152B J1-J8 justifier + 151 slot proposals. No training, no tuning on eval, no GSM8K access, official test untouched.

capability_result — `PARTIAL`
provenance_status — `VERIFIED`
promotion — `NONE`.

## Dataset (sealed real eval)

- SVAMP file: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP\SVAMP.json`; SHA-256 `1d87d5abb295d5f27bc59321f3ad27f4990af8c7f57040cda43735b649e1fdd6`; records `1000`; license MIT
- 153A audit: zero overlap with local synthetic prior and exposed 50 GSM8K diagnostic; official GSM8K test never opened.
- ASDiv/MAWPS CSV folds inside the SVAMP repository were intentionally not used/trained on.

## Baseline results

- Total: `1000`; justified correct: `5`; justified wrong: `79`; exact accuracy: `0.005`
- Active abstentions: `916`; status counts: `{'abstained_active': 916, 'justified_answer': 84}`
- Extraction schema valid: `321/1000` (rate `0.321`); issues: `{'role_quantity_count_mismatch': 674, 'trailing_evidence_tokens': 5}`
- Raw top candidate (unjustified context): executable `243`, correct `27`
- Per-type: `{'Subtraction': {'total': 531, 'justified_correct': 1, 'justified_wrong': 40, 'active_abstentions': 490}, 'Addition': {'total': 195, 'justified_correct': 1, 'justified_wrong': 20, 'active_abstentions': 174}, 'Multiplication': {'total': 108, 'justified_correct': 0, 'justified_wrong': 7, 'active_abstentions': 101}, 'Common-Division': {'total': 165, 'justified_correct': 3, 'justified_wrong': 12, 'active_abstentions': 150}, 'Common-Divison': {'total': 1, 'justified_correct': 0, 'justified_wrong': 0, 'active_abstentions': 1}}`

## Gate-uri

- audit_153a_present_and_clean: `True`
- dataset_hash_matches_153a_audit: `True`
- dataset_license_present: `True`
- dataset_no_exposed50_overlap: `True`
- extractor_checkpoint_integrity: `True`
- proposal_checkpoint_integrity: `True`
- lineage_checkpoints_unchanged: `True`
- historical_core_unchanged: `True`
- checkpoint_integrity: `True`
- native_access_regressions: `True`
- native_retention: `True`
- no_training_or_tuning_performed: `True`
- sealed_eval_single_pass: `True`
- no_external_llm: `True`
- official_gsm8k_test_not_accessed: `True`
- exposed_50_diagnostic_not_used_for_selection: `True`
- gold_not_passed_to_runtime: `True`
- results_per_case_persisted: `True`
- full_sealed_eval_not_smoke: `True`

## Limits / next

- This is an honest zero-shot sealed baseline; no weight, threshold or rule was tuned to SVAMP.
- Likely low/zero score confirms synthetic-to-real gap; that is the reality check needed before any real-language training.
- NEXUS-153B-1 (real-language curriculum/training) requires separate owner approval and must never train on SVAMP sealed eval or on ASDiv/MAWPS inherited rows if SVAMP remains sealed eval.
- No external LLM/runtime solver; no GSM8K fitting; `promotion = NONE` pending human semantic audit.
