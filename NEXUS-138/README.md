# NEXUS-138 owner run guide

**Larger harder confirmation test.**

48 probes in 6 categories on the 16 existing NEXUS-136R4 checkpoints:
- `unseen_owner_copy` (8);
- `paraphrase_lexeme` (10);
- `multi_clause_context` (8);
- `context_introduced_lexeme` (8);
- `unseen_quantity_pointer` (4);
- `insufficient_ambiguous` (including negation; 6).

No training; no checkpoint changes. Reuses NEXUS-137 runner read-only.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-138\run.py --device cuda --out .\NEXUS-138\runs\harder-confirmation-v1
```

If the output folder exists, use a fresh name.  `promotion` remains `NONE`.
