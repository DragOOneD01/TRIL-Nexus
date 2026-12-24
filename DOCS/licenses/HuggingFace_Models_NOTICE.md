# Historical Optional Hugging Face / spaCy Model References

The historical root modules reference third-party pretrained models. **Their
weights are not bundled in this repository**; the code downloads or loads them
only when those optional historical modules are run. The current compact
NEXUS-115/NEXUS-116 translator path does not require these pretrained models.

| Model / package | Referenced in | Upstream reference | Handling |
|---|---|---|---|
| `microsoft/deberta-v3-small` | `nexus028r14_model.py`, historical NEXUS-028R14/034 | <https://huggingface.co/microsoft/deberta-v3-small> | Verify upstream model-card licence before downloading/redistributing; code docstring notes MIT |
| `cross-encoder/nli-deberta-v3-small` | `nexus035_nli_bridge.py` | <https://huggingface.co/cross-encoder/nli-deberta-v3-small> | Optional historical NLI model; verify model-card licence |
| `deepset/tinyroberta-squad2` | `nexus036_unified.py` | <https://huggingface.co/deepset/tinyroberta-squad2> | Optional historical QA model; verify model-card licence |
| `google/flan-t5-base` | `nexus037_hybrid.py` | <https://huggingface.co/google/flan-t5-base> | Optional historical seq2seq model; Apache-2.0 per upstream model card; verify |
| `en_core_web_sm` (spaCy model) | `nexus028r13_model.py`, historical parser/Academy modules | <https://spacy.io/models/en#en_core_web_sm> | Optional historical NLP package; MIT per upstream; not bundled in repo |

## Rules

- No model weights are relicensed by TRIL-Nexus. Any download or redistribution
  must follow the respective upstream model card, licence and acceptable-use
  terms.
- Optional historical modules are documented as historical/optional in
  `../THIRD_PARTY_NOTICES.md` and `../docs/REFERENCES.md`.
- The public demo `examples/public_contract_demo.py` and the current NEXUS-115 /
  NEXUS-116 compact path do not require these downloads.
