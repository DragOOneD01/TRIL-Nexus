# NEXUS-142 — FAIL

Production promotion — none.
Progressive evidence differentiation with cumulative hypothesis revision and explicit pipeline-vs-HRL attribution control, on direct-frozen NEXUS-136R4.
Read-only model/checkpoint; isolated progressive journal; no training; no external LLM; no internet.
promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-142\run.py", line 417, in main
    emit('STAGE', stage=stage['id'], status=outcome['status'],
TypeError: log.<locals>.emit() got multiple values for argument 'stage'

```

## Scope and limits

- Evidence remains structured independent observations (initial state + action utterance + observed final quantity); unconstrained natural-conversation evidence extraction is NOT demonstrated.
- Available native action lexicon represents only quantity add/sub effects (`gets`/`receives`, `loses`/`eats`); illustrative buy/find/pay hypotheses are not represented and are not tested.
- Compatible hypotheses are retained as non-exclusive alternatives; effect class resolves only when all compatible hypotheses agree.
- Hypothesis enumeration and hypothesis-set updates are external Python capability code in both arms; the HRL contract planner schedules operations in the `hrl_planned` arm, and the frozen native model/VM executes and verifies. Native HRL hypothesis generation is NOT claimed.
- `maves` final contradictory evidence retracts the provisional add commitment; recency-only control shows the expected unsafe flip, while cumulative evidence refuses.
- No training, no external LLM, no internet; all checkpoints read-only; human semantic audit remains pending; `promotion` remains `NONE`.

