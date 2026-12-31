# NEXUS-156AR1

Syntax-fix release for NEXUS-156A. Root TRIL-Nexus instructions apply;
NEXUS-156A and all earlier versions/runs/checkpoints read-only.

- 156A failed at import with `SyntaxError: unmatched ')'` in copied
  `synthesis156a.py` selfcheck: the sexpr string literal was missing its inner
  closing `)` and the call had an extra closing `)` at old line 356.
- R1 fixes that line to `'(+ q0 q1)')`, updates version/folder provenance
  assertions to `NEXUS-156AR1`, and requires a fresh output folder. Synthesis/
  justification/raw-regression logic is unchanged from 156A.
- Arm A (`native-only`): synthesizes slot programs directly from fresh public
  structured evidence graphs (152B schema) with transparent native
  backtracking, then frozen 152B J1-J8 justification + native execution;
  gap/conflict active abstention with `evidence_need`.
- Arm B (`hybrid explicit tools`): same synthesis + optional explicit `cvc5`
  equivalence check and `stitch_core` abstraction discovery on separate library
  corpus; external tools attributed (cvc5 BSD-3-Clause, stitch-core MIT), never
  hidden runtime solvers; missing dependencies reported incomplete.
- Raw-language regression: frozen 152C extractor + native synthesis + J1-J8 on
  observed SVAMP/exposed-50/salted split; separate from spec-given synthesis.
- No training/weights updates; no SVAMP challenge/GSM8K training; official
  GSM8K test sealed; no external LLM; no raw third-party text in artifacts;
  `--license-ack` required; honest `protocol_gates_all_true` separate from
  `capability_result` (`PARTIAL`/`FAIL`); `promotion = NONE`. New outputs under
  `NEXUS-156AR1/runs`.
