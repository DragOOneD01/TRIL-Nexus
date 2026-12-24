# NEXUS-098 owner run guide

NEXUS-098 isolates **expression**: the forward parser is frozen to the best
existing arm-C checkpoint, and a separate reverse-only seq2seq realizer is
trained from scratch on frame-sequence -> English pairs. A hybrid wrapper uses
the fixed parser for understanding and the new realizer for response
realization, so the cold exam can measure whether TRIL's formal knowledge can
be expressed better in English without changing the parser or the cognitive
core.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-098\run.py --mode all --device cuda --updates 4096 --seed 980031 --base-fit .\NEXUS-095R1\runs\arm-comparison-v1\arm-C --out .\NEXUS-098\runs\reverse-v1
```

If the folder exists, use a fresh name such as `reverse-v2`.

## Inspect

- `NEXUS-098\runs\reverse-v1\prepared\seal.json`
- `NEXUS-098\runs\reverse-v1\baseline.json`
- `NEXUS-098\runs\reverse-v1\diagnostics.jsonl`
- `NEXUS-098\runs\reverse-v1\training.json`
- `NEXUS-098\runs\reverse-v1\summary.json`
- `NEXUS-098\runs\reverse-v1\cold-exam\summary.json`

Compare with NEXUS-095R1 arm-C and NEXUS-096R1: raw forward is expected to stay
at the frozen parser level; the question is whether reverse development,
`realized`, `multi_frame`, `unseen_argument` and `grounded` improve.
Promotion remains `NONE`.
