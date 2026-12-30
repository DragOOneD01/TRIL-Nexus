# NEXUS-141 owner run guide

**Semantic induction from observed consequences — no explicit definitions.**

## Experiment

Observation episodes for new action words:
- `daxes` (quantity-increasing evidence): Aster 5 red apples + daxes 3 -> 8;
  Mira 7 blue boxes + daxes 2 -> 9.
- `blorps` (quantity-decreasing evidence): Aster 9 red pens + blorps 2 -> 7;
  Mira 10 green bags + blorps 3 -> 7.
- Inconsistent controls: `zaps` (5 + 3 != 9) and `plinks` (one observation
  suggests increase, another decrease) -> expected no commitment.

How induction works:
1. candidates = frozen model's known transitive action surfaces
   (`gets`, `receives`, `loses`, `eats`) — bounded hypothesis space;
2. substitute candidate into the action utterance;
3. parse with frozen `direct-frozen` model;
4. execute candidate objective natively on the initial world;
5. keep candidates whose native final quantity matches every observed final
   quantity.

Induced result is effect-only (`add`/`sub`) and explicitly does not claim full
lexical verb meaning (e.g. `gets`/`receives` remain indistinguishable).

Held-out queries include:
- `john daxes 6 green cups` with `how many green cups does john have now?`
  (exact ChatGPT wording) and `have left?` (canonical template), expected 10;
- `blorps` decrease queries, initial-state query and unseen combinations.

No training, no LLM, no internet, no checkpoint changes. `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-141\run.py --device cuda --out .\NEXUS-141\runs\induction-v1
```

If the folder exists, use a fresh name such as `induction-v2`.

Outputs: `INVENTORY_STEP_A.md`, `inventory.json`, `induction.json`,
`induced-journal.json`, `query-results.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
