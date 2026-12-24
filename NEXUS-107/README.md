# NEXUS-107 owner run guide

NEXUS-107 tests the factorized semantic translator hypothesis from the ChatGPT
discussion:

- `intent` (statement / ask_count / ask_owner);
- `relation` (possession / containment);
- `structure` (surface-structural class);
- explicit copy/binding for `owner`, `item`, `quantity` via role pointers;
- domain weights remain 128x2; arguments with unseen vocabulary in dev/exam are
  copied from the source, not stored in latent factors.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-107\run.py --mode all --device cuda --updates 2048 --seed 107031 --out .\NEXUS-107\runs\factorized-v1
```

If the folder exists, use a fresh name such as `factorized-v2`.

## Inspect

- `NEXUS-107\runs\factorized-v1\prepared\seal.json`
- `NEXUS-107\runs\factorized-v1\diagnostics.jsonl`
- `NEXUS-107\runs\factorized-v1\training.json`
- `NEXUS-107\runs\factorized-v1\summary.json`
- `NEXUS-107\runs\factorized-v1\cold-exam\summary.json`

Key metrics on held-out dev/exam: `parse_exact`, per-factor accuracy (`intent`,
`relation`, `structure`), `arguments` binding, and `realize_semantic` roundtrip.
Promotion remains `NONE`.
