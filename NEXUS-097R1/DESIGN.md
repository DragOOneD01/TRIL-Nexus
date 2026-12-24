# NEXUS-097R1 design notes

## Fixes from NEXUS-097

- **Template scope:** parser templates from user study rows + legacy replay
  only. Tril response/claim rows remain in reverse training but do not add
  forward template classes.
- **Corpus:** new paraphrase constructions for weak user families, using
  train-only keys/values/names and disjoint wording; claim sequences reduced to
  a controlled set.
- **Calibration:** learned reranker from NEXUS-096R1 trained on the new parser's
  study candidates and calibrated on development only, while raw parser metrics
  remain separately visible in `training.json` and `parser_selection`.

## Constraints

- No external LLM, no 069 solver, no phrase lookup, no hardcoded answers.
- Translator advisory; HRL/Frontier authority preserved.
- Sealed exam read only in cold child process; historical sources pinned.
- Promotion remains `NONE`.
