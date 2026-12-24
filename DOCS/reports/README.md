# Published Reports

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

This directory is reserved for reports that are explicitly cleared for public
release.

TRIL-Nexus generates versioned run artifacts under `runs/` directories,
including diagnostics, checkpoints, journals and reports. The public research
snapshot includes pinned non-sealed run artifacts required by the
integrity-checked runtime and current audit, as recorded in the release
manifest. Sealed exam material, custodian/evaluator-private files, credentials,
compressed archives, logs and personal filesystem paths remain excluded by
`.gitignore` and the release manifest.

Rules for publishing a report here:

- report only real executed experiments with exact commands, environment,
  parent hashes, training/exam scope and observed results;
- keep failures, unresolved cases, timeouts and unavailable checkpoints
  visible;
- do not include sealed exam content, private checkpoints or credentials;
- keep the strict metric distinct from any diagnostic oracle or contrast suite;
- include the promotion status (`NONE` unless genuine independent gates pass).

The latest evaluation audit report is in
`NEXUS-116R2R1/runs/audit-v1/REPORT.md` and is included in the public snapshot
together with its pinned run artifacts; sealed/custodian/evaluator-private
material remains excluded.
