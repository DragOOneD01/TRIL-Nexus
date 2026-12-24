# NEXUS-104

Generation-time verification over the frozen NEXUS-100R1 model. The root
TRIL-Nexus instructions apply.

- No transformer is enlarged or retrained: base is NEXUS-100R1 (dim 128, 2
  layers, SHA `9d183fee...`), read-only.
- Adds bounded reverse beam search and a parser round-trip critic: candidate
  verbalizations are verified against the exact requested frame sequence and
  the lowest reverse-NLL verified text is selected; fallback is the original
  greedy realization.
- Tests the historical 028R7 principle that language decoding should be guided
  by verification rather than only checked after generation.
- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Translator remains advisory; HRL/Frontier authority and `request_access` are
  preserved. Promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-104/runs`.
