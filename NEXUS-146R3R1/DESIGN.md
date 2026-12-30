# NEXUS-146R3R1 design — historical manifest documentation drift fix

## R3 failure

`NEXUS-090R4/run.py:verify()` iterates `NEXUS-090R4/manifest.json['files']`,
which includes the repository root `AGENTS.md` hash
(`5cf97d81...`). Root `AGENTS.md` has since been updated with later NEXUS
sections (current sha256 `136751b3...`), so `NEXUS-090/sealed` raised
`ValueError: Seal mismatch at ...\AGENTS.md` before `setup()`/dialogue started.
The code, data and checkpoint were not corrupted; the historical manifest
pinned a documentation file that evolved.

## R3R1 verification policy

`_verify_historical_manifests()` checks every entry in:

- `NEXUS-090R4/manifest.json['files']`
- `NEXUS-090R3/manifest.json['files']`
- `NEXUS-090R2/manifest.json['files']`
- `NEXUS-090R1/manifest.json['sources']`

plus the frozen checkpoint `NEXUS-090R1/runs/train-.../recovery-032.pt` hash.

Classification:

- `runtime_critical`: any non-`.md` path, manifest, data file, `.py` source,
  checkpoint. Any mismatch raises `RuntimeError` and the session does not start
  (fail closed; integrity checks are not disabled).
- `documentation`: `.md` files. Mismatches are recorded in
  `documentation_drift` (path, expected, actual) and printed at start and in
  `LIVE_REPORT.md`/`summary.json`; docs are never imported or executed.

Provenance reporting:

- `provenance_status = VERIFIED` only if the full historical manifest matches,
  checkpoint matches start/end, core unchanged start/end; else `MISMATCH`
  (documentation drift alone yields top-level `MISMATCH` while
  `runtime_provenance_status = VERIFIED`).
- `capability_result = NOT_RUN` (exploratory live session, no sealed exam);
  `promotion = NONE`.

## Runtime

Unchanged validated NEXUS-090R4 `setup` + `dialogue090r4.Dialogue` read-only;
open-vocabulary first-person inventory, unfamiliar item names, corrections,
definitions, contextual questions, session snapshots. No training/LLM/internet/
hardcoded answer lookup. Honest limits: no identity/self-model, no cross-item
aggregate total; unsupported input remains `UNRESOLVED`.
