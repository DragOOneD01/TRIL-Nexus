# NEXUS-102 owner run guide

NEXUS-102 targets the two unresolved issues from NEXUS-100R1: the base parser
covers the gold reading in the top-k set much more often than it commits it
(80.6% oracle@8 vs 69.4% top-1 on exam), but the sealed exam had 7 semantic
false positives and only 17 grounded cases. It freezes the NEXUS-100R1 parser
and trains only a small listwise reranker over its top-k candidates.

## Features

Candidate features include: parse/template/topic log-probabilities, slot
margins, candidate ranks, forward/reverse support, support/parse gaps, number of
distinct candidates, topic majority agreement, greedy agreement, base-threshold
conflict count, and isolated HRL/Frontier grounding plus response-realization
checks (agenda, grounded positive/missing, response frame count, roundtrip,
reverse NLL, evidence count).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-102\run.py --mode all --device cuda --seed 102031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-102\runs\rerank-v1
```

If the folder exists, use a fresh name such as `rerank-v2`.

## Inspect

- `NEXUS-102\runs\rerank-v1\calibration-0001.json`
- `NEXUS-102\runs\rerank-v1\diagnostics.jsonl`
- `NEXUS-102\runs\rerank-v1\training.json`
- `NEXUS-102\runs\rerank-v1\summary.json`
- `NEXUS-102\runs\rerank-v1\cold-exam\summary.json`

Compare committed/grounded, semantic false positives, ambiguous false
positives, realization and retention with NEXUS-100R1. Promotion remains `NONE`.
