# NEXUS-142R2 design

Minimal immutable fix for the NEXUS-142R1 probe-data arithmetic error.

## Cause

R1 `probes142.py` set `maves-obs-1` initial 7, quantity 2, observed final 10.
Native add gives 9, sub gives 5, so both miss 10; cumulative stage 2 became
`inconsistent` rather than `effect_resolved add({gets,receives})`. Consequently
stage 3 could not be a retraction (previous effect was not committed), and the
provisional stage-2 maves query was refused instead of answered.

## Fix

R2 `probes142.py` sets `maves-obs-1` observed final 9 (and final_text 9),
leaving all other observations, stages and queries unchanged. R2 `run.py`
reuses NEXUS-142 progressive/inventory modules read-only and carries the R1
diagnostics/archive fixes. Failed/inconclusive runs of NEXUS-142 and
NEXUS-142R1 remain untouched. Protocol, attribution honesty and
`promotion = NONE` unchanged.
