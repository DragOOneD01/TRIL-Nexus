# References and Internal Documentation

Project founder and maintainer: **Drimbe Dragos Nicolae Petrisor**
(TRIL-Nexus / Project Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae
Petrisor.

## Project handoff and protocol documents

These files in `agent_handoff/` define the project's operating context at the
repository root:

- `PROJECT_CONTEXT_v1.md` — purpose, architecture lineage and known results;
- `VERSIONING_v1.md` — mandatory immutability and release protocol;
- `VALIDATION_v1.md` — experiment and acceptance criteria;
- `START_HERE_v1.md` — takeover workflow;
- `TRAINING_METHODOLOGY_v1.md`, `TRAINING_METHODOLOGY_v2.md` — training rules;
- `manifest_template_v1.json`, `version_guard_v1.py` — provenance/integrity
  helpers.

## Version documentation

Each historical version has its own README and, where locally available, run
reports under `NEXUS-###/runs/.../REPORT.md`. The public research snapshot
includes the full cognitive source tree and pinned non-sealed run artifacts
recorded in the release manifest; sealed/custodian/evaluator-private data and
personal paths remain excluded. Consult the version README for exact commands
and artifact requirements.

Key recent version READMEs and reports referenced by the main README:

- `NEXUS-107/README.md`, `NEXUS-107R2/README.md`;
- `NEXUS-108/README.md`, `NEXUS-108R1/README.md`;
- `NEXUS-109/README.md`, `NEXUS-109R1/README.md`;
- `NEXUS-110/README.md`;
- `NEXUS-111/README.md`, `NEXUS-111R1/README.md`;
- `NEXUS-112/README.md`;
- `NEXUS-113/README.md`, `NEXUS-113R1/README.md`;
- `NEXUS-114/README.md`, `NEXUS-114R1/README.md`;
- `NEXUS-115/README.md`;
- `NEXUS-116/README.md`, `NEXUS-116R1/README.md`, `NEXUS-116R2/README.md`,
  `NEXUS-116R2R1/README.md`.

## External software references

When citing or redistributing dependencies, link to the exact upstream project
and license for the verified versions:

- Python — <https://www.python.org/>
- PyTorch — <https://pytorch.org/>
- NumPy — <https://numpy.org/>
- NVIDIA CUDA — <https://developer.nvidia.com/cuda-toolkit>
- Hugging Face libraries (historical/optional tooling) —
  <https://huggingface.co/docs>
- spaCy (historical/optional tooling) — <https://spacy.io/>

License attribution details are collected in `THIRD_PARTY_NOTICES.md` and
`licenses/` (including WordNet 3.0, UD English PUD CC BY-SA 3.0, Project
Gutenberg texts, historical Qwen/Ollama provenance, optional Hugging Face model
references, optional Brave Search provider and the archived Coq source
snapshot). Any external data resource actually included in a public release
must preserve its own upstream license and citation requirements.
