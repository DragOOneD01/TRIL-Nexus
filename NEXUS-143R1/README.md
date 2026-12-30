# NEXUS-143R1 owner run guide

**Fix for NEXUS-143 native inventory world-size limit (max 4 distinct groups).**

R0 `zorb` (attribute) and `blims` (action) streams behaved as expected; R0
`quill` failed because quill worlds had 6 inventory groups, above the native
VM limit of 4 groups, so every candidate failed native execution. R1 reduces
quill observation/query worlds to 4 groups (`boxes`, `cups`, `apples`, `pears`).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-143R1\run.py --device cuda --out .\NEXUS-143R1\runs\roles-v1
```

If the folder exists, use a fresh name such as `roles-v2`. Outputs same as
NEXUS-143. `promotion` remains `NONE`.
