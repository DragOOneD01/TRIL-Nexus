# NEXUS-137

Harder read-only diagnostics for existing NEXUS-136R4 checkpoints. Root
TRIL-Nexus instructions apply; NEXUS-120..136R4 and all earlier artifacts remain
read-only.

- Inference-only: no training, optimizer updates, checkpoint modification or
  selection.
- Evaluates all 16 existing NEXUS-136R4 checkpoints: 4 arms x steps
  256/512/1024/2048.
- Harder probe categories:
  - unseen owner tokens with seen concepts/templates;
  - unseen action/expression wording;
  - multi-clause context + query;
  - in-context introduced lexeme (word explicitly defined before reuse, not
    zero-shot guessing);
  - ambiguous/insufficient inputs where justified abstention is expected.
- Correct expected objectives/answers and worlds are evaluator-only.
- Existing HRL/Frontier access regressions and native retention are checked
  read-only; `core.unchanged()` required.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-137/runs`.
