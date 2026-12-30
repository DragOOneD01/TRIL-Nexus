# NEXUS-129 owner run guide

**Fresh in-contract language generalization + causal mask audit** for frozen
NEXUS-118 dynamic binding.

## What it evaluates

Two frozen checkpoints independently:

- `NEXUS-115` parse step `512`;
- `NEXUS-116R1` composed step `256`.

Variants:

- `original` — NEXUS-115 entity-word mask;
- `closed_class_known_verbs` — function/known-verb exclusion;
- `hybrid_structural` — structural mask preserving predicate shape;
- `hybrid_mask_predicate_too` — causal ablation masking predicate too;
- `raw_no_mask` — no normalization.

## Fresh probes

- fresh seen-lexicon combinations;
- fresh unseen entities/constraints/combinations;
- fresh OOV predicate stems;
- fresh unseen inflection forms (`keep/keeps`, `store/stores`, `house/houses`);
- 8 contrastive pairs inside Semantic Contract v2: owner, item, polarity,
  quantity, relation, constraint type, constraint color, role/intent.

All probes stay within contract v2; gold is scoring-only. No training and no
checkpoint modification.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-129\run.py --device cuda --out .\NEXUS-129\runs\fresh-audit-v1
```

If the output folder exists, use a fresh name such as `fresh-audit-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `cases.json` and `results.zip`.
Promotion remains `NONE`.
