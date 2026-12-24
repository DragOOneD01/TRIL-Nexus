# NEXUS-095

Matched translator-arm experiment: **A** repaired 081/R9 pointer translator,
**B** compact seq2seq trained from scratch, **C** learned modular parser with a
seq2seq reverse realization head. The root TRIL-Nexus instructions apply.

- The frozen 090R3/093/094 cognitive runtime, HRL/Frontier, dialogue, memory and
  historical artifacts remain read-only. Only the new translator arm parameters
  learn.
- The translator is advisory and is never allowed to veto `request_access`,
  independent evidence, native execution or the original utterance.
- No external LLM, runtime teacher, hardcoded phrase-to-answer table or
  test-specific condition is used. The only schema constraint is that literal
  arguments are copied from the source surface; C's parser templates are derived
  from training targets at training time.
- Options D (formal-first replacement) and E (associative lookup) are excluded.
- New outputs use fresh folders under `NEXUS-095/runs`; promotion remains `NONE`.
