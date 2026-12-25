# TRIL-Nexus

**An open-source, locally running cognitive architecture within Project Wall-E.**

**Author and maintainer:** Drimbe Dragos Nicolae Petrisor

TRIL-Nexus is an independent open research project exploring how a compact,
bounded cognitive system can learn, reason, retain competencies, verify its own
work and communicate in human language on accessible hardware. It began as a
private research project and is now released as an open-source research
snapshot.

> **Intelligence should not be a privilege reserved for those who can afford the most computation.**
>
> **TRIL-Nexus explores an alternative path toward artificial intelligence, where cognitive efficiency, continuous learning, and reusable competencies enable independent researchers to innovate on accessible hardware.**
>
> **Open research. Equal rights. Independent intelligence.**

## Feedback Wanted

TRIL-Nexus is an open research project. Independent perspectives, constructive criticism, and alternative approaches are strongly encouraged.

We are particularly interested in the following questions:

- How could semantic generalization and compositional language understanding be improved without replacing the native HLR/HRL cognitive backbone with an external LLM?
- What architectural weaknesses, methodological limitations, or unexplored research directions do you identify?
- Can the documented experiments be independently reproduced or improved on modest consumer hardware?

You do not need expensive hardware, academic credentials, or corporate affiliation to contribute.

- [GitHub Discussions](https://github.com/DragOOneD01/TRIL-Nexus/discussions) — Research ideas, architectural discussions, and general feedback.
- [GitHub Issues](https://github.com/DragOOneD01/TRIL-Nexus/issues) — Technical problems, reproduction attempts, and questions.

Negative results and well-founded criticism are just as valuable as successful experiments.

**Open research. Equal rights. Independent intelligence.**

## Origin and motivation

Before November 2026, I discussed with ChatGPT the potential I would have if I
had my own personal AI running on my computer: an Intel i7-6700K, 16 GB RAM,
and an NVIDIA GTX 1060 with 6 GB VRAM.

On December 1, 2026 — my birthday — I began developing TRIL-Nexus as a private
research project within Project Wall-E, a project started long before. The
first results came on December 8, 2026, and then on December 16, 2026.

### Independent external context

On December 21, 2026, OpenAI announced GPT-Ada, less than a week after the
much-hyped launch of GPT-6.3 Astra, which reported impressive results compared
with current AIs. This is recorded only as independent external context for the
project timeline; it is not a claim of derivation, influence or any connection
between GPT-Ada and TRIL-Nexus.

Sources for the external timeline:

- OpenAI — *Introducing GPT-6.3 Astra*:
  <https://openai.com/index/introducing-gpt-6-3-astra/>
- OpenAI — *Addendum to GPT-6.3 Astra System Card: GPT-Ada* (published
  December 21, 2026): <https://deploymentsafety.openai.com/gpt-ada>
- OpenAI Community — *Introducing OpenAI Voyager and GPT-Ada*:
  <https://community.openai.com/t/introducing-openai-voyager-and-gpt-ada/1444596>

## What TRIL-Nexus is

TRIL-Nexus is a versioned cognitive architecture built around:

- **HLR/HRL and Frontier** as the cognitive backbone for compositional
  reasoning, validation, rollback and recovery;
- **native relational binding and procedural execution** for grounded
  operations rather than Python answer lookup;
- **associative, episodic and contextual memory** with explicit provenance;
- **epistemic and counterfactual investigation** with uncertainty preserved;
- **Academy/curriculum and replay** for structured, bounded learning;
- **a learned language interface** that proposes semantic interpretations and
  realizes native results without becoming a veto over independent evidence.

Every linguistic interpretation is a revisable hypothesis. The parser is
advisory: when language fails, is ambiguous, or contradicts independently
grounded evidence, the unresolved objective and available evidence remain
visible.

### Permanent access principle

> **HRL Frontier is the cognitive backbone. Every linguistic interpretation is a
> revisable hypothesis. No parser, semantic encoder, lexical matcher,
> confidence threshold or recovery adapter may veto HRL access to available
> evidence.**

When language output is empty, faulty or contradictory, the unresolved
objective is preserved and independently grounded evidence is sent to Frontier.
Conditional results remain separate from verified conclusions.

## What TRIL-Nexus is not

- **No external LLM at runtime.** Current TRIL runtime inference does not call
  Qwen, Ollama, a remote inference service, an external agent or any external
  LLM as a translator, reasoner, teacher or answer generator.
- **Runtime independence is not the same as training provenance.** Historical
  development included early discussions and design review with ChatGPT, and
  historical training/research included supervision experiments with Qwen.
  External models used in development or historical training were not runtime
  components of the current local translator; their use is subject to their
  respective provider terms and is recorded separately from current runtime
  claims.
- **Not a phrase-to-answer lookup or hidden symbolic solver masquerading as
  learned language competence.** Explicit interface schemas, safety checks and
  evaluation test oracles are permitted only when separated from runtime
  inference.
- **Not an endless transformer-scaling project.** The recent language
  experiments use a compact 128×2 transducer and seek progress through
  composition, verification and better organization of existing competencies.
- **Not promoted from synthetic probe success alone.** Mocks, fixtures,
  training scores and unchanged weights never authorize a `PASS` or production
  promotion.
- **Not a finished product.** Current code is a sequence of immutable research
  versions with diagnostic evidence and explicit unresolved limitations.

## Hardware target and exact local environment

TRIL-Nexus is designed and evaluated on accessible local hardware.

| Component | Target / verified value |
|---|---|
| CPU | Intel i7-6700K |
| RAM | 16 GB |
| GPU | NVIDIA GTX 1060, 6 GB VRAM |
| OS | Windows / PowerShell |
| Python | 3.10.2 (verified local `pyvenv.cfg`) |
| PyTorch | 2.7.1+cu118 (verified local environment) |
| CUDA wheel/runtime | 11.8 (`cu118` PyTorch build; CUDA runtime bundled in the wheel) |
| NumPy | 2.2.6 (verified local environment) |
| Runtime directory | `.venv-neural` |
| Core dependency file | `requirements.txt` (`torch==2.7.1+cu118`, `numpy==2.2.6`) |
| External inference | None in the current TRIL runtime experiments |

The verified environment above is the environment used for the latest
NEXUS-115 / NEXUS-116 runs. Other packages present in the local environment
belong to historical research/tooling or optional utilities and are not
required by the current compact translator experiments. Newer compatible
versions may work but are not claimed as verified.

The project deliberately keeps GPU memory, runtime and training budgets
bounded. Progress is sought through **reuse, composition, verification and
better organization of existing competencies**, not through ever-larger
models.

## Cognitive architecture

```mermaid
flowchart TD
    U[Human utterance / environment] --> L[Learned language interface<br/>factorized parse, constraints, copy/binding]
    L -->|advisory hypotheses + provenance| H[HLR/HRL + Frontier<br/>cognitive backbone]
    H --> V[Verification, rollback, recovery]
    V --> N[Native execution and relational binding<br/>math, inventory, procedures]
    H --> M[Associative, episodic and contextual memory]
    N --> R[Semantic result + evidence state]
    R --> W[Realizer<br/>base realization + learned polarity edit]
    W --> O[Human language / structured output]
    L -. parser failure or ambiguity .-> H
    H -. unresolved objective + independent evidence .-> V
    V -. verified facts only .-> M
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and
[`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md) for component references and
version history.

## Language research line

Recent versions progress from factorized translation toward faithful
compositional realization and explicit epistemic status:

- **NEXUS-107 / 107R2** — factorized `intent/relation/structure` + copy/binding;
  132/132 on seen-template lexical transfer (narrow split; not equivalent to
  later novel-factor splits).
- **NEXUS-108 / 108R1** — polarity and held-out factor combinations; showed
  limits of separate linear heads.
- **NEXUS-109 / 109R1** — balanced 15/16 factorial study with polarity pairs;
  parse plateau 149/160 dev, 0/10 novel parse.
- **NEXUS-110** — entity masking, factor-specific attention,
  contrastive/invariance; 160/160 parse including 10/10 novel parse; novel
  realization 0/10.
- **NEXUS-111 / 111R1** — staged parse→reverse with frozen parser verifier and
  parser-guided beam; later audit exposed malformed-candidate over-acceptance.
- **NEXUS-112** — evaluation-only audit: container-type contract gap,
  overconfidence, predicate OOV failure and missing multi-frame/context.
- **NEXUS-113 / 113R1** — Semantic Contract v2 with generic
  `(attribute, value)` constraints and isolated verifier/split arms.
- **NEXUS-114 / 114R1** — layered epistemic audit reusing native core
  evidence statuses.
- **NEXUS-115** — argument-only masking and preserved OOV predicate
  morphology; unseen inflection parse 40/48; open lexemes 6/8.
- **NEXUS-116 / 116R1** — decomposed faithful realization: positive base
  realizer + learned polarity edit; novel faithful realization 7/8.
- **NEXUS-116R2 / 116R2R1** — evaluation-only strict/schema/human audit;
  20/20 semantic contrasts; 57-item human audit pending.

### Current diagnostic snapshot

These numbers are **diagnostic only** and are not a production promotion.

| Artifact | Parse exact | Novel parse | Strict faithful realization | Notes |
|---|---:|---:|---:|---|
| NEXUS-115 checkpoint | 152/160 | 8/8 | 105/160 (novel 1/8) | open-predicate experiment |
| NEXUS-116R1 checkpoint | 152/160 | 8/8 | 110/160 (novel 7/8) | decomposed base + polarity edit |
| NEXUS-116R2R1 audit | 152/160 | 8/8 | 110/160 strict; 159/160 schema oracle | 20/20 contrasts; human audit pending |

The strict metric (`frame mismatch <= 1`) remains the primary gate. The
schema oracle is an authored evaluation-only test oracle for the synthetic
corpus, validated with contrast cases (`has/owns` accepted as licensed corpus
alternants; `has/wants`, quantity, polarity, owner, item, relation and
type/color changes rejected). It does not replace human adjudication.

**Promotion status: `NONE`.** Current artifacts are research diagnostics.
Human audit of the 57 NEXUS-116R2R1 cases remains pending.

## Running locally from zero

The verified target environment is Windows with Python 3.10.2. The commands
below create a fresh `.venv-neural` from zero and install the core packages
used by the current compact translator experiments.

```powershell
py -3.10 -m venv .venv-neural
.\.venv-neural\Scripts\python.exe -m pip install --upgrade pip
.\.venv-neural\Scripts\python.exe -m pip install torch==2.7.1+cu118 --index-url https://download.pytorch.org/whl/cu118
.\.venv-neural\Scripts\python.exe -m pip install numpy==2.2.6
```

If a different NVIDIA driver/GPU requires another PyTorch CUDA build, install
a compatible `torch` wheel instead; `requirements.txt` records the verified
core dependencies and notes that wheel selection is hardware-dependent.

### Public demo (no private artifacts required)

`examples/public_contract_demo.py` uses only the Python standard library and
demonstrates the Semantic Contract v2 idea (generic constraints, licensed verb
alternants and semantic contrast rejection). It is an evaluation-only smoke
demo: it does not load neural checkpoints, does not perform TRIL runtime
inference and does not claim trained model competence.

From the repository root (after moving `DOCS/` contents to the repository
root):

```powershell
.\.venv-neural\Scripts\python.exe .\examples\public_contract_demo.py
```

The same command also works with the system Python if the venv is not created:
`python .\examples\public_contract_demo.py`.

### Full historical experiments

Historical integrity checks and the full NEXUS-115 / NEXUS-116 training and
audit runs require the pinned TRIL artifacts and checkpoints recorded in the
release manifest. The public research snapshot includes the full cognitive
source tree and the pinned non-sealed run artifacts required by the
integrity-checked runtime and current audit; private sealed material,
custodian/evaluator-private data, credentials and personal filesystem paths
remain excluded. The public contract demo above is the independent execution
path that does not depend on those private files.

Example evaluation-only audit command for NEXUS-116R2R1 (requires a local
NEXUS-116R1 run folder):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R1\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-116R1\runs\composed-v1 --out .\NEXUS-116R2R1\runs\audit-v1
```

Each version's `README.md` contains its exact owner-run command and the scope
of its results. Training and examination are always started locally by the
owner.

## Licensing

TRIL-Nexus is licensed under the **GNU Affero General Public License v3.0 only
(AGPL-3.0-only)**.

Copyright (c) 2026 Drimbe Dragos Nicolae Petrisor.

There is no dual-licensing or commercial-license alternative in this release.
Third-party dependencies, historical data resources, external models and tools
remain under their own respective licenses; see [`LICENSE`](LICENSE),
[`NOTICE`](NOTICE), [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) and
[`licenses/`](licenses/). The `licenses/` directory includes upstream texts and
notices for WordNet 3.0, Universal Dependencies English PUD (CC BY-SA 3.0),
Project Gutenberg texts, historical Qwen/Ollama provenance, optional Hugging
Face model references, optional Brave Search provider code and the archived Coq
source snapshot.

New project source files should carry the SPDX identifier:

```text
SPDX-License-Identifier: AGPL-3.0-only
```

Before a public GitHub release, ensure that:

- the full **AGPL-3.0-only** license text is present in `LICENSE`;
- `NOTICE`, `CITATION.cff`, SPDX headers, contributor DCO terms and the
  `licenses/` notices are included;
- third-party dependency/data licenses are verified and attributed;
- local `.venv-neural/`, logs, compressed run/export archives, sealed exam
  material, custodian/evaluator-private files, credentials and personal paths
  are excluded; pinned non-sealed checkpoints/journals required by the
  integrity-checked runtime are included as recorded in the release manifest;
- the immutable version history and provenance remain intact.

## Repository documentation

- [`docs/`](docs/) — architecture, experiments and references
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — contribution rules and DCO 1.1
- [`GOVERNANCE.md`](GOVERNANCE.md) — project governance
- [`SECURITY.md`](SECURITY.md) — vulnerability reporting
- [`CITATION.cff`](CITATION.cff) — citation metadata
- [`NOTICE`](NOTICE) — authorship and attributions
- [`licenses/`](licenses/) — upstream licence texts and third-party/data notices
- [`AGENTS.md`](AGENTS.md) — architectural invariants
- [`requirements.txt`](requirements.txt) — reproducible environment
- [`.gitignore`](.gitignore) — public/private boundary
- [`examples/`](examples/) — public contract demo and examples
- [`tests/`](tests/) — public reproducible tests
- [`reports/`](reports/) — publicly cleared reports

## Acknowledgments

- **Author and maintainer:** Drimbe Dragos Nicolae Petrisor, TRIL-Nexus /
  Project Wall-E. There are no other human contributors at the time of this
  release.
- **Development assistance:** ChatGPT for early discussions, ideation and
  review; AI coding assistants for implementation and debugging support. These
  tools are development aids and are not runtime components of TRIL-Nexus.
  Rights in generated or reused material depend on provenance, applicable
  service terms and law; this notice does not assert a categorical rule that
  AI tools never hold or affect rights.
- **Historical training note:** some historical experiments used external
  model supervision (including Qwen) during development/training. This is
  distinct from the current runtime, which uses local TRIL models and does not
  call external LLM inference services.
- **External references and upstream software:** Python, PyTorch, NumPy,
  NVIDIA/CUDA, the open-source research community, and the historical data
  resources whose licenses are preserved with their respective files.

## Support the Project

Financial support is entirely voluntary and helps cover research, computing resources, infrastructure, and storage costs.

Sponsorship does not grant exclusive access, preferential treatment, additional licensing rights, or control over the project's research direction.

TRIL-Nexus remains equally accessible to everyone, regardless of their financial contribution.

**Open research. Equal rights. Independent intelligence.**
