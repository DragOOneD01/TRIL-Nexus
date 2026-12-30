# NEXUS-121

Acquisition-order experiment for the NEXUS-120 bounded synthesis + library
learning setup. Root TRIL-Nexus instructions apply; NEXUS-120 and all earlier
artifacts remain read-only.

- Reuses NEXUS-120`tasks120.py` and `synth120.py` read-only; no neural weights,
  no frozen neural model, no neural training, no external LLM.
- Evaluates five fixed acquisition orders on the same eight tasks with the
  same grammar, size limit, node budget and empty initial library (only native
  `add` prelude): `simple_to_complex`, `complex_to_simple`, and three
  pre-registered random permutations (`random_1..3` with fixed seeds).
- Each arm resets its isolated library and learns only from its own verified
  solutions; native `nexus015g.VM`/`Selector` executes/verifies candidates.
- Visible examples are solver input; holdout values are scoring-only.
- New outputs go under fresh `NEXUS-121/runs` folders. Promotion remains `NONE`.
