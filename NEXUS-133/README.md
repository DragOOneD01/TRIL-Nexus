# NEXUS-133 owner run guide

**Transfer probes for frozen NEXUS-132 Semantic Contract v3.**

## What it tests

The NEXUS-132 model passed its own contract-v3 exam. NEXUS-133 asks what
happens when the frozen model meets fresh inputs beyond that training surface:

- `in_domain_control` — canonical v3 templates/verbs with fresh entities,
  constraints and quantities (retention control);
- `held_out_combination` — fresh `(@ask_owner, @enclosure, @which_entity,
  @negative)` rows;
- `unseen_lexeme_same_relation` — unseen predicate verbs for the same eight
  relations (evaluation-only lexical rubric);
- `unseen_lexeme_contrast_pair` — pairs of unseen verbs for different
  relations with the same roles/quantity;
- `paraphrase_benign_*` and `paraphrase_hard_*` — canonical verbs with altered
  surface wording/order;
- `ambiguity_out_of_contract` — ambiguous fine-relation inputs;
- `multi_relation_unsupported` — two relations in one utterance.

It evaluates the frozen checkpoints with structural, entity-mask and
raw-no-mask parser variants, greedy/beam realization, lexeme preservation and
exact-text preservation. Ambiguity and multi-relation probes are reported as
out-of-contract forced commitments, not hidden in the exactness score.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-133\run.py --device cuda --beam 16 --out .\NEXUS-133\runs\transfer-v1
```

If the output folder exists, use a fresh name such as `transfer-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`, `cases.json`,
`diagnostics.jsonl`, `manifest.json`, `semantic-preservation-human-audit.csv`
and `results.zip`.

No training. No checkpoint changes. No external LLM. No HRL Frontier call.
`promotion` remains `NONE`; human labels remain pending.
