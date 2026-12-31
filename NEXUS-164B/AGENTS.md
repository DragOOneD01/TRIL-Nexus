# NEXUS-164B

164B Semantic Competency Acquisition: train a fresh token-level semantic
evidence extractor from real ASDiv/MAWPS teacher-language questions with
equation-derived silver relational evidence graphs; evaluate predicted graphs
through 157A native synthesis + 152B J1-J8 + 151/VM. Root TRIL-Nexus
instructions apply; earlier versions/runs/checkpoints read-only.

- Silver labels derived from curriculum equations only for supervision (no
  evaluator gold/answer at runtime): ROLES USED/DISTRACTOR per quantity, REL
  <op> <args...> <vK> relations with direction/operands/results, GOAL target;
  schema in read-only NEXUS-157A evidence157a.py.
- Fresh extractor trained from scratch on real train split (salt=NEXUS-158A)
  with 155A hybrid tokenizer train-only vocab, classical seq2seq recipe,
  dev early stop/best restore; read-only extractor157a.py.
- Runtime: predicted evidence graph -> 157A strict gap-guard synthesis -> 152B
  J1-J8 justification -> native 151/VM execution; dev-only precision
  calibration; evaluations dev/sealed/exposed-50/SVAMP observed regression;
  extraction schema/roles/relations/goal/exact metrics separate from end-to-end.
- Full training logs in REPORT/summary; no training on SVAMP/GSM8K; official
  GSM8K test sealed; no external LLM/Colab; `--license-ack`; honest protocol
  gates vs capability (`PARTIAL`/`FAIL`); `promotion = NONE`. Outputs under
  `NEXUS-164B/runs`.
