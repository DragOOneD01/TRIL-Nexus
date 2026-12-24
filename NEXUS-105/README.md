# NEXUS-105 owner run guide

NEXUS-105 is the first bounded implementation of the grounded language-faculty
architecture. It keeps the forward parser frozen and changes reverse
realization:

1. reverse model has the same 128x2 transducer size as NEXUS-100R1, initialized
   from its shared transducer and token embeddings (no transformer growth);
2. adds a learned **plan-context memory** (`plan_proj` + `plan_norm`) that
   aggregates the formal frame sequence into the encoder context vector instead
   of a zero context;
3. trains only reverse on a richer study-only response corpus with more
   multi-claim and contact+claim phrasings;
4. selects on reverse-development exact probes and reverse NLL; cold exam runs
   separately.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-105\run.py --mode all --device cuda --updates 4096 --seed 105031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-105\runs\plan-memory-v1
```

If the folder exists, use a fresh name such as `plan-memory-v2`.

## Inspect

- `NEXUS-105\runs\plan-memory-v1\prepared\seal.json`
- `NEXUS-105\runs\plan-memory-v1\baseline.json`
- `NEXUS-105\runs\plan-memory-v1\diagnostics.jsonl`
- `NEXUS-105\runs\plan-memory-v1\training.json`
- `NEXUS-105\runs\plan-memory-v1\summary.json`
- `NEXUS-105\runs\plan-memory-v1\cold-exam\summary.json`

Compare `reverse`, `multi_frame`, `composed`, `realized`, `meaning` and
`grounded` with NEXUS-100R1. Promotion remains `NONE`.
