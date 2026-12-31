# NEXUS-153A — real-language data & evaluation audit

Mode: read-only scan of locally supplied datasets; no download, training, inference, or official GSM8K test access.

- Datasets directory: `F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets`
- Datasets found: `1`; total records: `1000`; clean candidates (zero exposed-50 overlap): `1`

## Checks

- read_only_data_audit: `True`
- no_training_or_inference: `True`
- no_official_gsm8k_test_access: `True`
- design_documents_present: `True`
- local_prior_hashes_available: `True`
- exposed_50_not_used_for_training: `True`
- no_dataset_downloaded_by_script: `True`

## Datasets

### SVAMP

- Files: `55`; records: `1000`; duplicates normalized: `0`
- License file present: `True`; README present: `True`; doc files: `['code\\constrained\\src\\components\\readme.md', 'code\\rnn_seq2seq\\src\\components\\readme.md', 'LICENSE', 'README.md']`
- Answer parse rate: `1.0`
- Overlap with local prior: `{'nlsynth151': 0, 'eval152b': 0, 'gap152b': 0, 'eval152c': 0, 'exposed_50_gsm8k_diagnostic': 0}`
- Read errors: `[{'file': 'data\\cv_asdiv-a\\fold0\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold0\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold1\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold1\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold2\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold2\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold3\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold3\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold4\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a\\fold4\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold0\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold0\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold1\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold1\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold2\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold2\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold3\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold3\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold4\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_asdiv-a_without_questions\\fold4\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold0\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold0\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold1\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold1\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold2\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold2\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold3\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold3\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold4\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps\\fold4\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold0\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold0\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold1\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold1\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold2\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold2\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold3\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold3\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold4\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_mawps_without_questions\\fold4\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold0\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold0\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold1\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold1\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold2\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold2\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold3\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold3\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold4\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\cv_svamp_augmented\\fold4\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\mawps-asdiv-a_svamp\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\mawps-asdiv-a_svamp\\train.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\mawps-asdiv-a_svamp_without_questions\\dev.csv', 'error': 'unsupported_file_type:.csv'}, {'file': 'data\\mawps-asdiv-a_svamp_without_questions\\train.csv', 'error': 'unsupported_file_type:.csv'}]`

## Exposed diagnostic rule

- The 50-row GSM8K diagnostic is exposed; only used here as a contamination reference (local normalized question hash), not for training or selection. Official GSM8K test was NOT opened; dataset overlap with it cannot be checked without violating the seal and must be addressed by independent-source provenance.

## Next step

- If no clean real dataset is present: place a licensed, independent, non-GSM8K dataset under external/real-datasets/ (gitignored), verify license and overlap, then rerun audit-v2. NEXUS-153B will require separate owner approval for any training on real-language data.
