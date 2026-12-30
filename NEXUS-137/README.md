# NEXUS-137 owner run guide

**Harder diagnostics on existing NEXUS-136R4 checkpoints.**

No training. Evaluates the 16 existing checkpoints (4 arms x 256/512/1024/2048)
on 24 harder probes:

- `unseen_owner_copy` — fresh owner tokens, seen concepts;
- `paraphrase_lexeme` — unseen action/expression wording;
- `multi_clause_context` — context clauses + query;
- `context_introduced_lexeme` — new word explicitly introduced in context;
- `insufficient_ambiguous` — expects justified abstention (current model has no
  abstention head; forced commitments reported separately).

Reports per arm/step objective exact, candidate recall, native execution,
answer correctness and abstention behavior.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-137\run.py --device cuda --out .\NEXUS-137\runs\harder-diagnostics-v1
```

If the output folder exists, use a fresh name such as
`harder-diagnostics-v2`.  `promotion` remains `NONE`.
