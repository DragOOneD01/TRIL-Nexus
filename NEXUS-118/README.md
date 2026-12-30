# NEXUS-118 owner run guide

Inference-only dynamic entity binding experiment addressing the fixed
entity-word masking weakness while preserving the NEXUS-115 open-predicate
shape/character-n-gram path.

The experiment evaluates three variants on the same frozen probes:

1. `original` — stock NEXUS-115 `encode_parse115` masking;
2. `closed_class_known_verbs` — diagnostic closed-class exclusion using
   template function words and `corpus109r1.VERBS`; useful to show the OOV
   predicate tradeoff;
3. `hybrid_structural` — dynamic open-class masking that protects the predicate
   token at its structural position (before the numeric quantity, or final
   non-function token for numeric-less `how many` questions).

No retraining, no optimizer step, no weight change, no external LLM and no
runtime lookup. Gold frames are used only for scoring.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-118\run.py --device cuda --out .\NEXUS-118\runs\dynamic-v1
```

If the output folder exists, use a fresh name such as `dynamic-v2`.

The run writes `summary.json`, `results.json`, `cases.json`, `diagnostics.jsonl`,
`REPORT.md`, `manifest.json` and `results.zip` in the fresh output folder.
Promotion remains `NONE`.
