# NEXUS-170-DESIGN-B-R1 fixtures

Synthetic schema fixtures only; no learner execution, training, inference or
examination. **26 valid** files in `fixtures/valid/` and **37 negative** files
in `fixtures/negative/`.

## Naming convention = validation entry point

- `request_*.json` → validate against `schemas/request_envelope.schema.json`
- `response_*.json` → validate against `schemas/response_envelope.schema.json`
- `payload_<op>_*.json` → validate against `schemas/ops/<op>.payload.schema.json`
  (op in reset, teach, observe, feedback, query, save, reload, inspect)

`fixtures/valid/` expects schema acceptance; `fixtures/negative/` expects schema
rejection. The runner records expected vs actual for every fixture, counts any
mismatch as a failure and never hardcodes success. Required regression probes
R01–R09 are:

- R01: `request_R01_empty_object.json` + `response_R01_empty_object.json`
- R02: `request_R02_prohibited_gold_fields.json`
- R03: `request_R03_unknown_operation.json`
- R04: `request_R04_raw_query_supplied_interpretation.json`
- R05: `request_R05_before_after_missing_state.json`
- R06: `request_R06_paired_annotation_missing.json`
- R07: `request_R07_feedback_without_valid_target.json`
- R08: `request_R08_reload_verify_hashes_false.json`
- R09: `response_R09_accepted_with_protocol_violation.json`

Valid fixtures cover all eight operations for request and response, plus one
valid payload fixture per operation and both query contracts (raw-language
examination in `request_query_raw.json` and structured native probe in
`request_query_structured.json`). Valid response query fixtures cover honest
`unsupported` raw-language fallback and a structured diagnostic `answer`; they
do not claim native execution or independent correctness.

Structural rejection of explicit gold/interpretation fields does not detect
semantic leakage inside arbitrary free text; that remains a procedural
evaluator/lifecycle control. See `../EXAMINATION_ISOLATION_CONTRACT.md`.
