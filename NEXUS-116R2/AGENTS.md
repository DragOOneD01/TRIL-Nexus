# NEXUS-116R2

Evaluation-only audit of the frozen NEXUS-116R1 checkpoint. Root TRIL-Nexus instructions apply.

- Zero neural updates; NEXUS-116R1 artifacts remain read-only.
- Strict metric (`frame mismatch <= 1`) is preserved unchanged as the primary gate.
- An authored schema oracle is added only as an evaluation-only test oracle for this synthetic corpus, validated by a 20-case semantic contrast suite.
- All 8 novel candidates and all 49 seen rows rejected by the strict metric are emitted for human audit (`human-audit.json` / `.csv`); human labels remain pending and are never fabricated.
- No external LLM; no runtime lookup; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-116R2/runs`.
