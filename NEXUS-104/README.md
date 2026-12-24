# NEXUS-104 owner run guide

NEXUS-104 tests generation-time verification without growing the transformer:
the frozen NEXUS-100R1 realizer is decoded with bounded reverse beam search
(width 8), and a parser round-trip critic keeps only texts that reconstruct the
exact requested frame sequence. Among verified candidates the lowest reverse NLL
wins; if none verify, the original greedy realization is returned unchanged.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-104\run.py --mode all --device cuda --seed 104031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-104\runs\guided-v1
```

No training loop is needed; the checkpoint is a pinned reference to the frozen
100R1 base plus generation mode. If the folder exists use a fresh name.

## Inspect

- `NEXUS-104\runs\guided-v1\baseline.json` (base vs guided dev/reverse metrics)
- `NEXUS-104\runs\guided-v1\training.json`
- `NEXUS-104\runs\guided-v1\summary.json`
- `NEXUS-104\runs\guided-v1\cold-exam\summary.json`

Compare `reverse`, `multi_frame`, `composed`, `realized`, `meaning` and
`grounded` with NEXUS-100R1/103. Promotion remains `NONE`.
