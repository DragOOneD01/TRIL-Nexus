# NEXUS-142R1 design

Minimal immutable fix for NEXUS-142 runtime failures.

## Fixes

1. Diagnostics helper `emit(stage, **fields)` collided with the `stage` keyword
   used at the stage log call. The log field is now `stage_id`; the functional
   `stage` field in `stages.json` and reports is unchanged.
2. Reused archive entries now use their relative path under TRIL-Nexus root, so
   `NEXUS-136R4/model136.py` and `NEXUS-136R3/model136.py` no longer share the
   same zip member name.

No protocol, probes, progressive logic, journals, checkpoint or gates changed.
NEXUS-142 modules are imported read-only from `NEXUS-142/`; failed NEXUS-142
run remains untouched. `promotion = NONE` unchanged.
