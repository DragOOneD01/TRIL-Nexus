# NEXUS-131R2 owner run guide

**Semantic Information Preservation Audit** — checks whether parser,
representation and reverse/realizer preserve fine relation distinctions, not
just internal contract roundtrip.

## Checkpoints

- `NEXUS-115-parse` (step 512);
- `NEXUS-115-reverse` (step 512, the correct reverse-selected checkpoint);
- `NEXUS-116R1-composed` (step 256).

## Probes

Fresh contrastive pairs sharing the same Semantic Contract v2 frame while
varying fine relation: ownership vs keeping, ownership vs physical contact,
physical contact vs holding, keeping vs holding, containment vs storage,
containment vs housing, containment vs enclosure. In-contract controls are
included.

The explicit fine-relation ontology is used only for audit scoring; it is not
an inference synonym dictionary. A human audit CSV is written with empty
`human_label`/`human_notes` fields.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-131R2\run.py --device cuda --beam 8 --out .\NEXUS-131R2\runs\preservation-audit-v1
```

If the output folder exists, use a fresh name such as `preservation-audit-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `cases.json`,
`semantic-preservation-human-audit.csv` and `results.zip`. Promotion remains
`NONE`.
