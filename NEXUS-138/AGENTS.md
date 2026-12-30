# NEXUS-138

Larger harder confirmation diagnostic on existing NEXUS-136R4 checkpoints.
Root TRIL-Nexus instructions apply; NEXUS-120..137 and all earlier artifacts
remain read-only.

- Inference-only; no training, selection or checkpoint modification.
- Evaluates all 16 NEXUS-136R4 checkpoints (4 arms x 256/512/1024/2048) on 48
  probes in 6 categories:
  - unseen owner copy across current/initial/add/sub;
  - unseen paraphrase wording across actions;
  - multi-clause context with one/two events + query;
  - in-context introduced lexemes (explicit context definition);
  - unseen numeric quantity pointer;
  - ambiguous/insufficient/negation probes where justified abstention is
    expected (no abstention head currently).
- Reuses NEXUS-137 runner/report code read-only via a shim; new probes in
  `probes138.py`.
- Correct objectives/answers/worlds are evaluator-only; `promotion` remains
  `NONE`.
- New outputs use fresh folders under `NEXUS-138/runs`.
