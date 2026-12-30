# NEXUS-133 — FAIL

Production promotion — none.
Inference-only transfer diagnostic on frozen NEXUS-132 contract-v3 checkpoints.
No training; no optimizer updates; no checkpoint modification; no external LLM; no HRL substitution.
Gold frames are scoring-only; human semantic labels remain pending.
Teacher calls — 0; training updates — 0; promotion — `NONE`.

## Error

```text
Traceback (most recent call last):
  File "F:\Project Wall-E\components\TRIL-Nexus\NEXUS-133\run.py", line 242, in main
    emit('CASES', dict(count=len(cases), pairs=len(pairs),
TypeError: log.<locals>.emit() takes 1 positional argument but 2 were given

```

## Transfer categories

The frozen NEXUS-132 model was not retrained.  In-domain controls check retention; the other categories test transfer boundaries.  Ambiguity and multi-relation probes are out-of-contract and are reported separately.

## HRL Frontier note

- NEXUS-133 does **not** invoke HRL Frontier: this is a language-component transfer diagnostic.
- Frontier integration is deliberately deferred to NEXUS-134 so the transfer variable is not confounded with Frontier selection/recovery.
- See `HRL_NEXT.md` for the proposed Frontier handoff protocol and acceptance tests.

## Scope and limits

- Frozen NEXUS-132 contract-v3 checkpoints; synthetic domain; not general language.
- In-domain controls test retention; unseen lexemes, paraphrases, ambiguity and multi-relation are transfer/boundary probes.
- No loss/gradient evidence; no promotion; human semantic labels pending.

