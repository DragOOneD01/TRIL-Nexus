# NEXUS-130

Pair-invariance causal repair experiment with frozen NEXUS-115 source and
fresh NEXUS-130 checkpoints. Root TRIL-Nexus instructions apply; NEXUS-120..129
and all earlier artifacts remain read-only.

- No historical source/checkpoint modified; no external teacher/LLM.
- Five arms from the same frozen NEXUS-115 source:
  - A `bug_original`: random parse batch + original buggy adjacent-row invariance;
  - B `no_invariance`: same random batch as A, invariance weight 0;
  - C `correct_pairs`: paired batch + correct positive/negative partner invariance;
  - D `deranged_pairs`: same paired batch as C, deliberately mismatched partners;
  - E `paired_no_invariance`: same paired batch as C/D, invariance weight 0.
- Fresh prepared development/exam split excludes NEXUS-115/NEXUS-116/NEXUS-116R1
  prepared surfaces; study is reused read-only.
- No historical bug is patched in place; only fresh NEXUS-130 checkpoints are
  trained. Cold exam runs in a separate child process on the fresh exam.
- Promotion remains `NONE`.
