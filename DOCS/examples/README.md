# Examples

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

This directory contains small, honest usage examples and public smoke demos
that run with the public source and documented dependencies.

## Public contract demo

`public_contract_demo.py` is a standard-library-only, evaluation-only smoke
demo of the Semantic Contract v2 idea (generic `(attribute, value)` constraints,
licensed verb alternants and semantic contrast rejection). It does **not** load
a neural checkpoint, does not run TRIL runtime inference and does not claim
model competence; it gives an external reader a reproducible execution path
that does not depend on private artifacts.

From the public repository root:

```powershell
.\.venv-neural\Scripts\python.exe .\examples\public_contract_demo.py
```

If you use a system Python instead of `.venv-neural`:

```powershell
python .\examples\public_contract_demo.py
```

Examples must:

- call real versioned entry points instead of embedding hardcoded answers;
- avoid presenting a synthetic fixture or mock as a passing capability;
- keep parser/realizer output clearly advisory where native evidence is needed;
- use relative paths and no personal filesystem paths or secrets;
- state required local artifacts when an example depends on historical runs or
  checkpoints.

Full NEXUS-115/NEXUS-116 neural training and audit commands require the pinned
run artifacts/checkpoints recorded in the release manifest. The public research
snapshot includes the full source tree and pinned non-sealed artifacts; sealed
custodian/evaluator-private data, credentials and personal paths remain
excluded. Commands are documented in each version's README and must be executed
locally by the owner.

The demo is still a no-checkpoint, stdlib-only smoke path; it does not replace
the full checkpoint-backed historical experiments.
