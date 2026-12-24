# NEXUS-096

Diagnostic experiment: separate parse confidence, HRL/Frontier formal
verification features and response realization confidence, then train a small
learned candidate reranker on study candidates. The root TRIL-Nexus instructions
apply.

- No translator weights are trained or modified; the hypothesis generator is
  the read-only NEXUS-095R1 arm-C checkpoint.
- No hardcoding, no phrase-to-answer table, no external LLM, no 069 solver in
  the evaluated inference path.
- The translator remains advisory and never vetoes `request_access`, Frontier,
  evidence or native execution.
- Reranker training uses study rows only; development is used only for threshold
  calibration; the sealed examination is read only in the cold child process.
- New outputs use fresh folders under `NEXUS-096/runs`; promotion remains `NONE`.
