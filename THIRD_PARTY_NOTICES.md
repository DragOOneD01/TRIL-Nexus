# Third-Party Notices

TRIL-Nexus code and documentation authored by **Drimbe Dragos Nicolae
Petrisor** are licensed under **AGPL-3.0-only** (see [`LICENSE`](LICENSE)).
Copyright (c) 2026 Drimbe Dragos Nicolae Petrisor. That license applies only to
project-authored material; third-party software, libraries, data resources,
model outputs and tools remain under their own licenses and must retain their
own notices.

Supporting upstream licence texts and notices are collected in
[`licenses/`](licenses/). This file is an attribution summary, not legal advice;
verify the exact upstream terms for the versions you distribute.

## Core runtime environment (verified locally)

The current NEXUS-115 / NEXUS-116 experiments were verified locally on Windows
with Python 3.10.2, PyTorch 2.7.1+cu118, CUDA 11.8 wheel and NumPy 2.2.6.

| Component | Verified version | Upstream reference | Upstream licence / note |
|---|---:|---|---|
| Python | 3.10.2 | <https://www.python.org/> | PSF License 2.0; interpreter/runtime |
| PyTorch | 2.7.1+cu118 | <https://pytorch.org/> <https://github.com/pytorch/pytorch> | BSD-3-Clause; wheel includes third-party notices |
| NumPy | 2.2.6 | <https://numpy.org/> <https://github.com/numpy/numpy> | BSD-3-Clause |
| NVIDIA CUDA / cuBLAS / cuDNN components in the PyTorch wheel | cu118 wheel | <https://developer.nvidia.com/cuda-toolkit> | NVIDIA licence terms; do not redistribute outside those terms |

`requirements.txt` records `torch==2.7.1+cu118` with the CUDA 11.8 wheel index
and `numpy==2.2.6`. Another GPU/driver may require a different compatible
PyTorch wheel; licence obligations remain those of the chosen wheel and its
bundled components.

## Historical and optional local environment packages

The owner's `.venv-neural` environment also contained packages used by
historical research or optional tooling. They are **not all required** by the
current compact language experiments and should not be presented as core
dependencies unless a specific version actually imports them.

| Package family observed locally | Upstream reference | Typical licence / note |
|---|---|---|
| transformers, tokenizers, safetensors, accelerate, huggingface_hub | <https://huggingface.co/docs> | Apache-2.0; historical/optional tooling, not a runtime LLM dependency of the current TRIL translator |
| sentencepiece | <https://github.com/google/sentencepiece> | Apache-2.0; optional tokenization |
| spaCy, thinc, spacy_legacy, spacy_loggers, en_core_web_sm | <https://spacy.io/> <https://spacy.io/models/en#en_core_web_sm> | MIT; historical/optional NLP tooling |
| PyYAML, requests, tqdm, regex | <https://pyyaml.org/> <https://requests.readthedocs.io/> <https://tqdm.github.io/> <https://github.com/mrabarnett/mrab-regex> | MIT / Apache-2.0 / MPL-2.0 AND MIT / Apache-2.0; verify exact installed metadata |
| sympy, mpmath | <https://www.sympy.org/> <https://mpmath.org/> | BSD-3-Clause; historical/optional math tooling |
| pydantic, rich, click, typer, wasabi, weasel, confection, srsly, smart_open, cloudpathlib, catalogue, cymem, blis, cffi, pycparser, murmurhash-family packages | respective upstream projects | MIT / BSD-3-Clause families; verify installed distributions |
| tiktoken | <https://github.com/openai/tiktoken> | MIT; historical/optional tooling |
| certifi, urllib3, charset_normalizer, idna, h11, anyio, filelock, fsspec, jinja2, markupsafe, colorama | respective upstream projects | MPL-2.0 / MIT / BSD-3-Clause / Unlicense / PSF-family; transitive optional stack |

For any additional package copied into a public release, include its name,
version, upstream URL, licence identifier and required notice text.

## Optional historical pretrained model references

The historical root modules reference third-party pretrained models. Their
weights are **not bundled** in this repository. See
[`licenses/HuggingFace_Models_NOTICE.md`](licenses/HuggingFace_Models_NOTICE.md).

- `microsoft/deberta-v3-small` — <https://huggingface.co/microsoft/deberta-v3-small>
- `cross-encoder/nli-deberta-v3-small` — <https://huggingface.co/cross-encoder/nli-deberta-v3-small>
- `deepset/tinyroberta-squad2` — <https://huggingface.co/deepset/tinyroberta-squad2>
- `google/flan-t5-base` — <https://huggingface.co/google/flan-t5-base>
- `en_core_web_sm` — <https://spacy.io/models/en#en_core_web_sm>

Verify each model card and upstream licence before downloading or
redistributing weights; do not relicense model weights under AGPL-3.0-only.

## Historical external teacher (Qwen / Ollama)

Some historical experiments used a local Ollama server and Qwen 3.5 4B family
models as an **offline teacher**; see `NEXUS-091*`, `nexus024.py` and
[`licenses/Qwen_Ollama_NOTICE.md`](licenses/Qwen_Ollama_NOTICE.md).
Qwen/Ollama weights and binaries are not bundled; model tags/digests, provider
terms and cached outputs remain subject to upstream terms. Current TRIL runtime
inference does not call Qwen, Ollama or remote inference services.

## Optional external web/search providers

- `nexus045_safe_search.py`, `nexus046_public_web.py`, `nexus031*` and
  historical NEXUS-040–055 modules call public web/reference endpoints. These
  are optional historical integrations, not mandatory dependencies.
- **Brave Search:** `nexus047_brave_search.py` and callers reference the Brave
  Web Search API endpoint. No Brave API key is stored in this repository; the
  code reads `BRAVE_API_KEY` from the environment and fails closed when unset.
  See [`licenses/Brave_Search_NOTICE.md`](licenses/Brave_Search_NOTICE.md).
  Brave names, services and APIs remain subject to Brave's own terms.

## Data and historical resources

- **WordNet 3.0** — Princeton University; historical Academy/lexical research
  and downloader in `nexus013da.py`. The upstream licence text is included in
  [`licenses/WordNet-3.0.txt`](licenses/WordNet-3.0.txt). Any WordNet data or
  derived artefact included in the public snapshot must preserve the Princeton
  copyright notice, licence and disclaimer; the name Princeton University may
  not be used in advertising or publicity without permission.
- **Project Gutenberg texts** — `NEXUS-083R2-ACADEMY/local-corpus-v1/raw/pg*.txt`
  are recorded in `NEXUS-083R2-ACADEMY/CORPUS_MANIFEST.json` as public domain in
  the USA under Project Gutenberg catalogue terms. See
  [`licenses/Project_Gutenberg_NOTICE.md`](licenses/Project_Gutenberg_NOTICE.md)
  for titles, source URLs and attribution/permission links. Public-domain status
  can differ by jurisdiction.
- **Universal Dependencies English PUD** —
  `NEXUS-083R2-ACADEMY/local-corpus-v1/raw/en_pud-ud-test.conllu` is CC BY-SA
  3.0. See [`licenses/UD_English-PUD_NOTICE.md`](licenses/UD_English-PUD_NOTICE.md)
  and the included legal code [`licenses/CC-BY-SA-3.0.txt`](licenses/CC-BY-SA-3.0.txt).
  Attribution and share-alike obligations apply; the raw file and derived
  curriculum files are not relicensed as AGPL-3.0-only.
- **Archived Coq source snapshot** — NEXUS-077 provenance references
  `coq/coq` tag `V8.18.0`, `theories/Init/Nat.v`; see
  [`licenses/Coq_Source_NOTICE.md`](licenses/Coq_Source_NOTICE.md). Preserve the
  upstream Coq/Rocq licence and provenance when distributing archived bytes.
- **TRIL-Nexus artefacts** — project-authored curricula, synthetic language
  corpora, probes, reports, checkpoints, journals and run directories are
  versioned research artefacts. Sealed exam material, custodian records,
  evaluator-private files, credentials and personal filesystem paths remain
  excluded from the public snapshot as described in the release manifest and
  `.gitignore`.

## Source-file notices

New project source files should carry `SPDX-License-Identifier: AGPL-3.0-only`.
Historical files remain read-only with their original provenance.

## No legal advice

This notice is provided for provenance and attribution hygiene. It is not legal
advice. Confirm licences directly from upstream distributions and, where
appropriate, obtain legal review before a public release or commercial use.
