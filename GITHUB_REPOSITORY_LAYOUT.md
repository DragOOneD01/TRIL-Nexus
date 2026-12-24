# GitHub Repository Layout and Publication Guide

This `DOCS/` directory is the staging area for the public TRIL-Nexus GitHub
repository documentation and metadata. It intentionally leaves all earlier
project files untouched.

## Mapping from `DOCS/` to the public repository root

When preparing the public GitHub repository, place the contents of `DOCS/` at
the repository root:

| Staged path | Public repository path | Purpose |
|---|---|---|
| `DOCS/README.md` | `README.md` | Project presentation |
| `DOCS/LICENSE` | `LICENSE` | Full GNU AGPL v3 text (AGPL-3.0-only) |
| `DOCS/NOTICE` | `NOTICE` | Authorship, attributions and historical training note |
| `DOCS/CITATION.cff` | `CITATION.cff` | Citation metadata (GitHub account `DragOOneD01`; author full name Drimbe Dragos Nicolae Petrisor) |
| `DOCS/CONTRIBUTING.md` | `CONTRIBUTING.md` | Contribution rules and DCO 1.1 |
| `DOCS/CODE_OF_CONDUCT.md` | `CODE_OF_CONDUCT.md` | Community rules |
| `DOCS/GOVERNANCE.md` | `GOVERNANCE.md` | Project governance |
| `DOCS/SECURITY.md` | `SECURITY.md` | Vulnerability reporting |
| `DOCS/AGENTS.md` | `AGENTS.md` | Public architectural invariants (preserve historical root AGENTS.md read-only) |
| `DOCS/requirements.txt` | `requirements.txt` | Reproducible environment |
| `DOCS/.gitignore` | `.gitignore` | Public snapshot inclusion/exclusion boundary |
| `DOCS/THIRD_PARTY_NOTICES.md` | `THIRD_PARTY_NOTICES.md` | Third-party attribution summary |
| `DOCS/licenses/` | `licenses/` | Upstream licence texts and notices |
| `DOCS/docs/` | `docs/` | Architecture, experiments and references |
| `DOCS/tests/` | `tests/` | Public reproducible tests (see its README) |
| `DOCS/reports/` | `reports/` | Publicly cleared reports (see its README) |
| `DOCS/examples/` | `examples/` | Public contract demo and usage examples |

## Versioned implementations, shared modules and run artifacts

Owner decision for the first public release: **publish the complete cognitive
architecture**, not only the final translator version.

- Copy all immutable `NEXUS-###/` and `NEXUS-###R#/` implementation folders and
  their non-private source/config/data files.
- Copy root shared `nexus*.py` modules, the `nexus/` package, root reference and
  curriculum JSON/JSONL files, `academy_*` files, `tests/`, and `agent_handoff/`
  after checking for personal paths.
- Copy the pinned non-sealed run artifacts and checkpoints required by the
  integrity checks and current audit (for example `runs/NEXUS-005R6/...` through
  the NEXUS-090R3/NEXUS-092R1/NEXUS-115/NEXUS-116R1 artifact chain).
- The optional Brave Search provider source is included. It contains **no
  Brave API key**; it reads `BRAVE_API_KEY` from the environment and fails
  closed when unset. See `licenses/Brave_Search_NOTICE.md`.

The new public `.gitignore` is `DOCS/.gitignore`: it no longer ignores whole
`runs/` or `*.pt` trees, and the provisional broad Brave exclusions were
removed. It still excludes private/sealed material, local environments, caches,
logs and compressed archives.

## Exclusions that remain mandatory

Do **not** publish:

- `.venv/`, `.venv-neural/`, `__pycache__/`, `.pytest_cache/`, `*.pyc`;
- `private/`, `sealed/`, `custodian/`, `custodian*.json`, `evaluator_private/`,
  sealed exam references and credentials;
- `*.log`, `tests_output.txt`, compressed archives (`*.zip`, `*.tar`, etc.);
- `.env` files, API keys/tokens and local configuration;
- internal staging files (`PRIVATE_RELEASE_EXCLUSIONS.md`, `RELEASE_AUDIT_v1.md`,
  `RELEASE_MANIFEST_DRAFT_v1.json`, duplicate `README-GITHUB*.md`, old
  `LICENSE.txt` duplicates).

Data resources and external model references are included/preserved with the
notices in `licenses/`; do not remove or relicense those notices.

## Author, citation and licence note

Author and founder: **Drimbe Dragos Nicolae Petrisor** (TRIL-Nexus / Project
Wall-E). Copyright (c) 2026 Drimbe Dragos Nicolae Petrisor.

The citation URLs use the GitHub account **DragOOneD01**
(`https://github.com/DragOOneD01/TRIL-Nexus`); the author and copyright notices
use the full name **Drimbe Dragos Nicolae Petrisor**. Project code and
documentation are **AGPL-3.0-only**; third-party components and data remain
under their own licences listed in `THIRD_PARTY_NOTICES.md` and `licenses/`.

## Size and integrity caution

The complete snapshot includes model checkpoints and run JSON/JSONL artifacts.
Before `git push`, check repository size and the hosting provider's per-file
limit (GitHub rejects individual files over 100 MB unless Git LFS is used).
Do not drop required pinned artifacts silently; if size becomes a blocker,
record a new versioned packaging decision.

## Public demo

After staging `DOCS/` contents at the repository root, the public contract demo
runs without checkpoints:

```powershell
.\.venv-neural\Scripts\python.exe .\examples\public_contract_demo.py
```
