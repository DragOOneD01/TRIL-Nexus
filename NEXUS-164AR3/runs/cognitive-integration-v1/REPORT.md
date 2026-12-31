# NEXUS-164AR3 — COGNITIVE_INTEGRATION_COMPLETE

Production promotion — none.
164A Cognitive Integration: ponderi 162A înghețate + HRL typed_binding / verify_repair / frontier / memorie / buclă 8 contracte vs referință specificație structurată; fără antrenament; promotion NONE.

protocol_gates_all_true — `True`
capability_result — `PARTIAL` (protocol success is not a capability PASS)
provenance_status — `VERIFIED`
promotion — `NONE`.

## HRL configuration

- catalog 8 contracte: `['recall', 'soft_feedback', 'acquire_program', 'typed_binding', 'verify_repair', 'frontier', 'cost_vm', 'formal_vm']`
- planner order: `[('recall', 'recalled'), ('soft_feedback', 'feedback'), ('acquire_program', 'programs'), ('typed_binding', 'binding'), ('verify_repair', 'verified'), ('frontier', 'selected'), ('cost_vm', 'costed'), ('formal_vm', 'answer')]`; planner calls: `38`
- 162A checkpoint: `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-162A\runs\concept-math-v1\models\factor_math162a.pt` sha256 `521e9c8c4d3e223731978c19ad31850c7811332728fee2b17d7a2e548780f601` threshold `0.9953581492106119`

## Rezultate (dev single-op, sealed single-op, sealed full)

| split | arm | total | corect | greșit | abțineri | exact |
|---|---|---:|---:|---:|---:|---:|
| dev-singleop | A | 152 | 76 | 13 | 63 | 0.5 |
| dev-singleop | B | 152 | 76 | 13 | 63 | 0.5 |
| dev-singleop | C | 152 | 76 | 13 | 63 | 0.5 |
| dev-singleop | D | 152 | 76 | 13 | 63 | 0.5 |
| dev-singleop | E | 152 | 152 | 0 | 0 | 1.0 |
| sealed-singleop | A | 176 | 73 | 21 | 82 | 0.4147727272727273 |
| sealed-singleop | B | 176 | 73 | 21 | 82 | 0.4147727272727273 |
| sealed-singleop | C | 176 | 73 | 21 | 82 | 0.4147727272727273 |
| sealed-singleop | D | 176 | 73 | 21 | 82 | 0.4147727272727273 |
| sealed-singleop | E | 176 | 176 | 0 | 0 | 1.0 |
| sealed-full | A | 271 | 74 | 28 | 169 | 0.2730627306273063 |
| sealed-full | B | 271 | 74 | 28 | 169 | 0.2730627306273063 |
| sealed-full | C | 271 | 74 | 28 | 169 | 0.2730627306273063 |
| sealed-full | D | 271 | 74 | 28 | 169 | 0.2730627306273063 |
| sealed-full | E | 271 | 271 | 0 | 0 | 1.0 |

## Recuperări / regresii vs Arm A (baseline 162A)

- **dev-singleop B**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'correct->correct': 76, 'abstain->abstain': 63, 'wrong->wrong': 13}`
- **dev-singleop C**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'correct->correct': 76, 'abstain->abstain': 63, 'wrong->wrong': 13}`
- **dev-singleop D**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'correct->correct': 76, 'abstain->abstain': 63, 'wrong->wrong': 13}`
- **dev-singleop E**: recovered wrong→correct `13`, abstain→correct `63`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'correct->correct': 76, 'abstain->correct': 63, 'wrong->correct': 13}`
- **sealed-singleop B**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 82, 'correct->correct': 73, 'wrong->wrong': 21}`
- **sealed-singleop C**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 82, 'correct->correct': 73, 'wrong->wrong': 21}`
- **sealed-singleop D**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 82, 'correct->correct': 73, 'wrong->wrong': 21}`
- **sealed-singleop E**: recovered wrong→correct `21`, abstain→correct `82`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->correct': 82, 'correct->correct': 73, 'wrong->correct': 21}`
- **sealed-full B**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 169, 'correct->correct': 74, 'wrong->wrong': 28}`
- **sealed-full C**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 169, 'correct->correct': 74, 'wrong->wrong': 28}`
- **sealed-full D**: recovered wrong→correct `0`, abstain→correct `0`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->abstain': 169, 'correct->correct': 74, 'wrong->wrong': 28}`
- **sealed-full E**: recovered wrong→correct `28`, abstain→correct `169`, regressed correct→wrong `0`, correct→abstain `0`; transitions `{'abstain->correct': 169, 'correct->correct': 74, 'wrong->correct': 28}`

## HRL stats D

- dev: `{'D': {'memory_hits': 0, 'typed_rejected_total': 0, 'repaired_total': 0, 'frontier_ambiguous_total': 0, 'rows_with_selected': 152}}`
- sealed: `{'D': {'memory_hits': 0, 'typed_rejected_total': 0, 'repaired_total': 0, 'frontier_ambiguous_total': 0, 'rows_with_selected': 176}}`
- sealed full: `{'D': {'memory_hits': 0, 'typed_rejected_total': 0, 'repaired_total': 0, 'frontier_ambiguous_total': 1, 'rows_with_selected': 270}}`

## Checks

- selfcheck: `True`
- license_acknowledged: `True`
- source_corpus_present: `True`
- source_license_present: `True`
- corpus_valid_rows_ge_1: `True`
- splits_unique: `True`
- splits_disjoint: `True`
- no_exposed50_overlap_in_splits: `True`
- frozen_162a_checkpoint_integrity: `True`
- hrl_catalog_8_contracts: `True`
- hrl_planner_order_resolved: `True`
- hrl_planner_calls_positive: `True`
- arms_A_E_executed: `True`
- structured_spec_reference_reported: `True`
- recovery_regression_metrics_reported: `True`
- no_training_performed: `True`
- no_weight_update: `True`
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

- Contractele math (recall/soft_feedback/acquire_program/typed_binding/verify_repair/frontier/cost_vm/formal_vm) sunt implementate în harness Python transparent peste modelul 162A înghețat; HRL Composer alege ordinea contractelor, dar nu pretindem autonomie nativă completă (ca în 144A/144B).
- `typed_binding` verifică tipul/structura pointerilor și sloturilor; nu are încă dovezi semantice de rol din enunț, deci nu poate distinge singur interpretări executabile diferite; `frontier` se abține la ambiguitate mică.
- Arm E (specificație structurată) primește graful de dovezi din curriculum; este referință, nu intrare runtime pentru A-D. Fără antrenament/greutăți noi; SVAMP/GSM8K rămân neatinse ca antrenament; `promotion = NONE`.
