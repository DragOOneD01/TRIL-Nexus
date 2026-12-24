# NEXUS-096R1

Revision of NEXUS-096 fixing the candidate literal-validity feature: fixed
`@`-tags must not be treated as literal arguments. The root TRIL-Nexus
instructions apply.

- No translator weights are trained or modified; the hypothesis generator is
  the read-only NEXUS-095R1 arm-C checkpoint.
- No hardcoding, no phrase table, no external LLM, no 069 solver in inference.
- Reranker training uses study rows only; development calibrates threshold;
  sealed examination is read only in the cold child process.
- New outputs use fresh folders under `NEXUS-096R1/runs`; promotion stays `NONE`.
