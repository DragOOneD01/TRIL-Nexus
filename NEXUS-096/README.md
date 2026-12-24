# NEXUS-096 owner run guide

NEXUS-096 tests the next healthy experiment: instead of conflating parser,
grounding and realization confidence into one NLL score, it:

1. uses the read-only **NEXUS-095R1 arm-C modular parser** as hypothesis generator;
2. generates top-4 learned parser candidates per utterance;
3. computes separate features:
   - **parse**: parse NLL, template log-prob, slot log-prob, template/slot margin,
     template rank, structure/literal validity;
   - **formal verification**: isolated `Contact094.grounded` response,
     agenda authorization, evidence count, `@missing`/`@clarify` signals;
   - **realization**: response realization and greedy roundtrip, reverse NLL;
4. trains a small learned reranker on **study only**;
5. calibrates a zero-false-positive threshold on **development only**;
6. evaluates the same sealed examination in a cold child process.

No translator weights are changed. No hardcoding or phrase table is added.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-096\run.py --mode all --device cuda --base-fit .\NEXUS-095R1\runs\arm-comparison-v1\arm-C --out .\NEXUS-096\runs\rerank-v1
```

If `rerank-v1` exists, use a fresh name such as `rerank-v2`.

## Inspect

- `NEXUS-096\runs\rerank-v1\diagnostics.jsonl`
- `NEXUS-096\runs\rerank-v1\baseline.json`
- `NEXUS-096\runs\rerank-v1\calibration-0001.json`
- `NEXUS-096\runs\rerank-v1\training.json`
- `NEXUS-096\runs\rerank-v1\summary.json`
- `NEXUS-096\runs\rerank-v1\cold-exam\summary.json`
- `NEXUS-096\runs\rerank-v1\cold-exam\independent-exam-native.json`
- `NEXUS-096\runs\rerank-v1\cold-exam\independent-exam-integrated.json`

Compare against `NEXUS-095R1/runs/arm-comparison-v1/arm-C/summary.json`:
the question is whether separated parse/grounding/realization features and the
learned reranker improve commitment/grounding over the C baseline without
introducing semantic false positives or hardcoding.

Promotion remains `NONE`.
