# Historical Qwen / Ollama Offline Teacher Notice

Several historical experiments used a local Ollama server as an **offline
teacher** for curriculum paraphrase generation or qualification:

- `nexus024.py` references local Ollama at `http://127.0.0.1:11434` and Qwen
  tags.
- `NEXUS-091`, `NEXUS-091R1`, `NEXUS-091R2` and `NEXUS-091R3` document a
  historical Qwen 3.5 4B local teacher (`qwen3.5:4b-q4_K_M` /
  `qwen3.5:4b` family) with admission controlled by native execution rather
  than teacher answers.
- Cached/generated teacher material exists in `NEXUS-091R2/teacher-cache/` and
  in historical run directories; `NEXUS-091R2/r1-blind-review.json` and
  `NEXUS-091R2/r1-review-audit.json` are historical review artefacts.

## Public-release statement

- **No external LLM is a runtime component of the current TRIL-Nexus compact
  language experiments.** Current runtime inference uses local TRIL models and
  does not call Qwen, Ollama or remote inference services as translator,
  reasoner, teacher or answer generator.
- Qwen model weights and Ollama runtime binaries are **not included** in this
  repository. Anyone reproducing the historical offline teacher stage must
  obtain the model and runtime separately and comply with their upstream
  licences, model terms and service terms.
- Cached/generated teacher outputs are included only as historical provenance
  where present; their provenance is not a claim of ownership over the
  underlying model, weights or service. Review upstream Qwen and Ollama terms
  before any separate redistribution or commercial use.
- Historical external supervision is documented separately from runtime claims
  in `../NOTICE` and `../THIRD_PARTY_NOTICES.md`.
