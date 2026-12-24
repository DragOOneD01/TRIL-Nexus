# NEXUS-100R1 design notes

## Bug fixed

`train100.fit()` called `make_model(...)`, which returns `(model, templates)`,
and assigned the tuple directly to `model`. `fingerprint(model)` then failed
with `AttributeError: 'tuple' object has no attribute 'state_dict'`.

NEXUS-100R1 changes the call to `model, _ = make_model(...)` and keeps the rest
of the factorized top-k parser design unchanged.

## Inherited design

- `Translator100`: canonical frame skeleton + separate topic head for
  `@identity/@skills/@limits/@turn` + slot pointers.
- Ranked top-k candidates (`--top-k`, default 8; 4/8/12/16 allowed).
- Development-only conflict-aware commit threshold; top-k set preserved in
  analysis traces.
- Reports separate raw greedy, `oracle_at_k`, commits, false positives,
  conflict abstentions, realization and retention.
- NEXUS-100 modules (`corpus100.py`, `lessons100.py`, `models100.py`) are
  imported read-only and pinned in `run.py`.
