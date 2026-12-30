# NEXUS-146R1 owner run guide

**Fix for NEXUS-146 `StopIteration` in natural/conversational presentation
generation (relation control matched action branch).**

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R1\run.py --device cuda --out .\NEXUS-146R1\runs\language-v1
```

If the folder exists, use a fresh name such as `language-v2`. Outputs same as
NEXUS-146. `promotion = NONE`.
