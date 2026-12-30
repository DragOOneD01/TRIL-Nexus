# NEXUS-139R1

Fix for NEXUS-139 cold-reload failure. Root TRIL-Nexus instructions apply;
NEXUS-120..139 and all earlier artifacts/runs remain read-only.

- Error: `reload_eval` called `sha(info['path'])` where `info['path']` is a
  string, causing `AttributeError: 'str' object has no attribute 'read_bytes'`.
- Fix: wrap `info['path']` with `Path(...)` in cold reload and post-run
  checkpoint integrity checks.
- Reuses NEXUS-139 probes/binding/library/inventory modules read-only
  (`probes139.py`, `stepc139.py`, `inventory139.py`, `binding139.py`).
- Same Steps A/B/C protocol: inventory -> contextual lexical binding ->
  bounded alias-library reuse -> cold reload -> checkpoint/access/retention
  gates. No training, no checkpoint changes, no external LLM, no internet.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-139R1/runs`.
