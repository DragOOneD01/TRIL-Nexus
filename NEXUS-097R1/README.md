# NEXUS-097R1 owner run guide

NEXUS-097R1 fixes the two mistakes identified in NEXUS-097:

1. Parser forward templates are built **only from user-facing study rows and
   legacy replay**, not from `tril` response/claim-sequence rows. This stops the
   template classifier from inflating from ~85 to ~296 classes.
2. The corpus adds **new syntactic paraphrases** for user families (assertion,
   correction, factual questions, identity, skills, limits, turn, composed) and
   keeps claim-sequence expansion controlled, rather than only recombining
   slots over the same templates.

It also restores the learned candidate reranker from NEXUS-096R1 for
calibration, trained on the new study and calibrated on development only.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-097R1\run.py --mode all --device cuda --updates 4096 --seed 971031 --out .\NEXUS-097R1\runs\corpus-parser-v1
```

If the folder exists, use a fresh name such as `corpus-parser-v2`.

## Inspect

- `NEXUS-097R1\runs\corpus-parser-v1\prepared\seal.json`
- `NEXUS-097R1\runs\corpus-parser-v1\diagnostics.jsonl`
- `NEXUS-097R1\runs\corpus-parser-v1\training.json`
- `NEXUS-097R1\runs\corpus-parser-v1\calibration-rerank.json`
- `NEXUS-097R1\runs\corpus-parser-v1\summary.json`
- `NEXUS-097R1\runs\corpus-parser-v1\cold-exam\summary.json`

Compare raw dev/exam and grounded metrics with NEXUS-095R1 arm-C and
NEXUS-096R1. Promotion remains `NONE`.
