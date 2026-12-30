# NEXUS-139R1 design

NEXUS-139R1 is the minimal immutable fix for the NEXUS-139 cold-reload crash.

## Cause

`_load_direct_frozen` stores `info['path']` as a string for JSON output. The
cold-reload function and final checkpoint gate called `sha(info['path'])`,
while `corpus091r3.sha()` expects a `Path` (`path.read_bytes()`).

## Fix

Use `sha(Path(info['path']))` in:
- `reload_eval` (`checkpoint_unchanged`);
- post-run main checkpoint gate (`checkpoint_unchanged`).

No protocol, probes, binding logic, journal format, model, checkpoint or gates
were changed. NEXUS-139 source modules are imported read-only from
`NEXUS-139/`; all earlier artifacts and the failed NEXUS-139 run stay
untouched. Steps A/B/C and `promotion = NONE` remain unchanged.
