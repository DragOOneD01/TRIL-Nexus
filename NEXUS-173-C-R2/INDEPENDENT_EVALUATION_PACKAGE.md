# NEXUS-173-C-R2 — Independent Evaluation Package Preparation

**Status:** package prepared for owner review; independent evaluation `PENDING`; not published/shared/contacted. No sealed examination material or learner-visible gold included.

## 1. Versioned implementation references

- **Immediate reference implementation:** `NEXUS-173-B` staged at `D:\TRIL-Storage\Staging\NEXUS-173-B\` (preserved unchanged; intended repo path `NEXUS-173-B/`).
- **Native self-justification implementation:** `NEXUS-173-C` staged at `D:\TRIL-Storage\Staging\NEXUS-173-C\` (preserved unchanged; intended repo path `NEXUS-173-C/`).
- **Corrected test revision:** `NEXUS-173-C-R1` staged at `D:\TRIL-Storage\Staging\NEXUS-173-C-R1\` (test-only overlay, imports C; preserved).
- **Validation/consolidation revision:** `NEXUS-173-C-R2` staged at `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\` (this package; no cognitive policy changes).
- Frozen native baseline commit `5334647cba1ce42146328754347ecf628b49901b`; educational contract `NEXUS-170-DESIGN-B-R2R2-R1 @ 8b16ca157218c6e1a5d3c593f5cf97f295e971a1`; M1-R2 reference pinned but not modified/copied/repaired.
- Active repository `F:\Project Wall-E\components\TRIL-Nexus` remains unmodified by these staging tasks.

## 2. Dependency paths and integrity

- `NEXUS-173-C-R2/DEPENDENCY_MANIFEST.json` records R2 files, preserved C/R1/B references, frozen source hashes from NEXUS-173-B manifest, and checkpoint hashes.
- No checkpoints, venv, Git history or LFS bulk artifacts copied. Large immutable dependencies referenced by path/hash.
- `consolidate_results.py` hashes existing and stage artifacts; persistence/runner checks validate provenance/state bundle integrity.
- Staged C/B file self-hashes were not computed by author because execution was forbidden; manifest marks them `sha256: null` with note. Owner/independent evaluator can compute hashes from mounted copies and compare release manifest.

## 3. Public interface, fixtures, schemas

- Public request/justification interface: `NEXUS-173-C/native_justification.py` (13 structured kinds; public evidence actions; supplied-justification/gold rejection).
- Public development fixtures (no sealed/gold): `NEXUS-173-C/fixtures/dev_public_case.json`, `dev_justification_requests.jsonl`, `dev_cold_reload_requests.jsonl`, `dev_substitute_observation.json`.
- Request/output schema descriptions: `NEXUS-173-C-R2/PUBLIC_REQUEST_SCHEMA.json` and `EXPECTED_OUTPUT_SCHEMA.json` (supplementary; C also has `DECISION_PROVENANCE_SCHEMA.json` / `JUSTIFICATION_SCHEMA.json`).
- Expected native outputs: structured justification (`nexus-173c-justification/1`), provenance (`nexus-173c-decision-provenance/1`), query commitment status/event, read-only cognitive access.

## 4. Execution instructions

All owner commands are single-line PowerShell commands in `NEXUS-173-C-R2/RUN_INSTRUCTIONS.md`; stages 1–6 create unique output directories and preserve prior artifacts. Stage 1/4/5/6 use Python314t (stdlib); Stages 2/3 require existing torch venv + frozen checkpoints. No command performs training, model downloads, repo modification or sealed exam access.

## 5. Acceptance criteria and limitations

- Explicit acceptance matrix: `VALIDATION_MATRIX.json` (faithfulness, evidence/operation grounding, completeness, uncertainty, historical consistency, counterfactual sensitivity, persistence, non-interference, native accessibility, plus R1 correction, complete A–F, HRL intervention, package readiness).
- Scoring rule: plausible explanation or final-decision agreement is insufficient; faithful partial vs unsupported complete explicitly separated; COMPLETE not silently redefined.
- Protocols: `A_F_COMPARISON_PROTOCOL.md`, `DECISION_AGREEMENT_ANALYSIS_PROTOCOL.md`, `F1_F10_VALIDATION_PROTOCOL.md`, `HRL_INTERVENTION_PROTOCOL.md`, `NATIVE_JUSTIFICATION_ACCESSIBILITY.md`.
- Known limitations: `LIMITATIONS.md`; existing results audit and gaps: `EXISTING_RESULTS_AUDIT.md`; R1 review: `R1_STATIC_REVIEW.md`.
- No sealed examination material; no independent exam gold generated; no contact with René; no publication. Owner must review package before sharing.

## 6. Artifact integrity requirements for independent evaluator

- Keep historical C/R1/B artifacts and existing runs immutable; validate release manifest/hashes before/after runs.
- Separate public development fixtures from evaluator-held sealed examination/gold; do not expose evaluator-private fields to native requests.
- Preserve raw outputs/logs and unique run directories; no overwriting.
- Report failures/unknowns/timeouts/HRL unavailability honestly; do not claim experimental PASS from static code or plausible justification.

## 7. Package status

- Versioned refs and frozen IDs: prepared.
- Dependencies/hashes: prepared where available; staged-file hashes pending owner-run tooling.
- Public fixtures/schemas/instructions/criteria/limitations/controls: prepared.
- Independent evaluation: `PENDING`; owner review required; no publication/contact done.
