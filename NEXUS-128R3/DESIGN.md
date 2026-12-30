# NEXUS-128R3 design

Minimal immutable fix for NEXUS-128R2 action query integration.

## Cause

R2 final journal entries used `induce143.journal_entry`, whose schema includes
`role`, `compatible_surfaces`, `resolved`, `committed`, etc. but not
`effect_resolved`. The NEXUS-141 action query evaluator
(`induce141.evaluate_induced_probe`) checks `entry.get('effect_resolved')` and
returned `no_commitment` for every action entry (vorns and maves), so action
query gate failed even though HRL stages were correct and attribute/item query
check passed.

## Fix

R3 uses `make_journal_entry(result)` = `journal_entry(result)` plus
`effect_resolved` copied from the HRL stage result. No selection protocol,
streams, selector, HRL config, checkpoints or gates changed. R2 and earlier
runs remain preserved; `promotion = NONE`.
