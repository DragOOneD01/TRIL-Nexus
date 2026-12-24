# Versioning and artifact immutability v1 — mandatory

## Principle

A delivered version is frozen forever. Git history alone is insufficient: older versions must remain available side by side, directly runnable with their original entry points. Even a bug fix is a separate new version. A failed implementation remains an immutable historical experiment; it is not the next baseline by default.

## Naming (examples, not allocations)

- Next independent stage: NEXUS-029; source `nexus029.py`.
- Correction/iteration within stage 028: NEXUS-028R1; source `nexus028r1.py`.
- Further correction: NEXUS-028R2; source `nexus028r2.py`.
- Associated modules/configs/data must carry the same new version identifier or live inside a new versioned directory, e.g. `nexus028r1_iface.py`, `nexus028r1_curriculum.json`.
- A unique run under `runs/NEXUS-028R1-<DESCRIPTOR>/<unique_run_id>/`; use exclusive creation, no reuse of run ID. Unique names for exported ZIP and report.
- A fix after delivery never alters `nexus028.py` or even that same release's README, tests or configuration. Create the R1 sibling and import the old implementation where safe. If an old shared module needs changes, create a new versioned module and explicitly route the new entry point to it; no hidden edits to shared dependencies.
- Verify that the proposed name does not already exist. These examples do not grant authorization to implement R1/029.

## Release procedure

1. Inventory source/checkpoints/reports plus current working tree status. Identify owner changes, untracked data and existing released dependencies. Do not reset, clean or revert them.
2. Record prior SHA-256 for all protected files in a before-manifest. Include old shared code, existing checkpoints, semantic/Academy data, journals, source snapshots, run outputs and relevant summaries. Keep exact paths and hashes. The manifest belongs in the NEW run. Avoid reading virtualenv/cache artifacts as project state; explicitly document exclusions.
3. Create only fresh files/directories. If immutable parent state must be adapted, read it, verify hash and write a separate candidate artifact. Do not resume training into the old checkpoint or write into its journal. Any transitive dependency that writes must receive a NEW output path; if not possible, wrap/redirect in the new version.
4. Freeze/hash completed candidate before exam. No exam-based tuning or choosing best exam checkpoint; use dev selection. Changes after delivery or after a failed exam become another revision.
5. Verify previous protected files still exist and are byte-for-byte unchanged after execution, including artifacts not loaded successfully. Compare against the before-manifest and review git diff/status. Old paths must never be deleted, renamed or edited. Fail integrity if any differs.
6. Save a manifest for the new version with version ID, parent/version/run hashes, dependencies, exact run command, code and checkpoint hashes, test counts, gate results, limitations, and explicit promotion decision. Record failures as failures. A new accepted baseline is selected by an explicit new release record approved by owner; do not overwrite a mutable `selected.pt` in an old directory.
7. No destructive git commands, force push, changes to old tags/history, overwriting existing ZIPs, or cleaning prior runs. If space is constrained, ask owner for archival decision. Do not silently remove files.

## Status distinctions

- IMPLEMENTED_NOT_RUN: code exists, no real experiment.
- SMOKE_ONLY: syntax/import/structural/mocked tests, not cognitive validation.
- PARTIAL / FAIL: experiment ran but required gates missing/failed, not promoted.
- BLOCKED: missing/corrupted prerequisites or other blocking issue.
- BOUNDED_PASS: real tests passed within explicitly declared scope, not necessarily suitable for full system promotion.
- PROMOTED: only after integrated retention, all declared necessary gates and owner acceptance. No automatic promotion.

A run's original status string may differ. Preserve it exactly in evidence and separately map to this vocabulary where justified.

## Machine enforcement

Use the supplied example manifest and guard script, or an equivalent verified mechanism. This script snapshots only explicitly selected paths, not an automatic full tree: the agent MUST choose complete protected source/state coverage and record any exclusions. It is an audit aid, not a filesystem sandbox or replacement for integrated tests. Never run old code that writes to old locations unless it has been safely isolated.
