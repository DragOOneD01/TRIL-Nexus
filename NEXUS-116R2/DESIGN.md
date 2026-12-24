# NEXUS-116R2 design notes

## Why not relax the threshold

NEXUS-116R1's strict faithful metric (`frame mismatch <= 1`) rejects 49 seen
rows while still accepting 7/8 novel candidates. Many seen rejections are
likely licensed verb alternations (`has/owns`, `contains/holds`), but relaxing
the threshold would also admit real semantic errors. Therefore NEXUS-116R2
keeps the strict metric untouched and separates three things:

1. **Strict faithful metric** — original gate; reported unchanged.
2. **Authored schema oracle** — independent test oracle generated from the
   synthetic corpus templates and licensed verb alternation sets. It accepts
   corpus-licensed paraphrases and rejects semantic changes. Validated by 20
   contrast cases, including `has/wants`, quantity, polarity, owner, item,
   relation and type/color changes. Not used as a promotion gate.
3. **Human audit** — all 8 novel selected candidates and all 49 seen rows
   rejected by the strict metric are emitted to `human-audit.json` / `.csv`
   with `human_label` null. The audit is pending; no automatic ACCEPT.

The one novel failure is included with its top candidates and scores.

No training, no checkpoint changes, no runtime inference changes.
