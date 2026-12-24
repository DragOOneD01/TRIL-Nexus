# Third-Party Licences and Notices

TRIL-Nexus project-authored source code and documentation is licensed under
**AGPL-3.0-only** (see the root [`LICENSE`](../LICENSE)). That licence does not
replace, relicense or override the licences of third-party software, data,
model outputs or external resources.

This directory contains the upstream licence texts and practical notices for
resources that are included in or referenced by the public repository.

## Files in this directory

| File | Scope |
|---|---|
| [`WordNet-3.0.txt`](WordNet-3.0.txt) | Princeton WordNet 3.0 licence and disclaimer |
| [`CC-BY-SA-3.0.txt`](CC-BY-SA-3.0.txt) | Creative Commons Attribution-ShareAlike 3.0 Unported legal code |
| [`UD_English-PUD_NOTICE.md`](UD_English-PUD_NOTICE.md) | Universal Dependencies English PUD attribution and share-alike notice |
| [`Project_Gutenberg_NOTICE.md`](Project_Gutenberg_NOTICE.md) | Project Gutenberg source texts used by the historical Academy corpus |
| [`Qwen_Ollama_NOTICE.md`](Qwen_Ollama_NOTICE.md) | Historical offline Qwen/Ollama teacher provenance and exclusions |
| [`HuggingFace_Models_NOTICE.md`](HuggingFace_Models_NOTICE.md) | Historical optional pretrained-model references |
| [`Brave_Search_NOTICE.md`](Brave_Search_NOTICE.md) | Optional Brave Search provider code and API-key policy |
| [`Coq_Source_NOTICE.md`](Coq_Source_NOTICE.md) | Archived formal source snapshot reference from historical NEXUS-077 |

## General rules

- The public snapshot preserves upstream notices and does not relicense
  third-party material as AGPL-3.0-only.
- Third-party software packages (Python, PyTorch, NumPy, CUDA/NVIDIA components,
  optional Hugging Face libraries and utilities, spaCy and models) remain under
  their own upstream licences; see [`../THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).
- Any downstream redistribution of data derived from WordNet, Project Gutenberg
  or UD English PUD must preserve the respective notices and comply with the
  applicable terms, including attribution and share-alike where required.
- This directory is provenance documentation, not legal advice.
