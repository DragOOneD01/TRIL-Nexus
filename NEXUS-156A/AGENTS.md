# NEXUS-156A

Hybrid symbolic synthesis pilot following the René-style direction with two
explicit arms. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints read-only.

- Arm A (`native-only`): synthesizes slot programs directly from fresh public
  structured evidence graphs (152B schema: quantities/relations/goal) with
  transparent native backtracking, then frozen 152B J1-J8 justification +
  native execution/verification. No external solver; gap/conflict cases must
  abstain actively with `evidence_need`. No gold in runtime.
- Arm B (`hybrid explicit tools`): same native synthesis + optional explicit
  `cvc5` formal equivalence check of candidate term vs evidence relation
  definition, and `stitch_core` abstraction discovery/compression on a separate
  library-curriculum corpus (disjoint from eval/gaps, no eval leakage). External
  tools are attributed (cvc5 BSD-3-Clause, stitch-core MIT), never hidden
  runtime solvers; if dependencies are missing arm B is reported incomplete.
- Raw-language regression: frozen 152C evidence extractor + native synthesis +
  152B justification on observed SVAMP, exposed-50 and salted-split regression;
  explicitly separates spec-given synthesis from raw-language grounding.
- No training/weights updates; no SVAMP challenge/GSM8K training; official
  GSM8K test sealed; exposed-50 not trained; no external LLM; no raw third-party
  text in artifacts; `--license-ack` required; `promotion = NONE`.
- Honest reporting: `protocol_gates_all_true` separate from
  `capability_result` (`PARTIAL`/`FAIL`); `provenance_status` only VERIFIED if
  all protocol gates including external-arm availability pass. Outputs under
  `NEXUS-156A/runs`.
