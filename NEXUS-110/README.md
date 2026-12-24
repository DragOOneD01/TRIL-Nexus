# NEXUS-110 owner run guide

NEXUS-110 tests explicit factorial-compositionality fixes after NEXUS-109R1
plateaued at 149/160 on development with 0/10 novel-combination exam parse.

Main changes:

- balanced study: 15 templates x 24 rows = 360 rows, including 168 matched positive/negative counterfactual pairs for all paired study structures;
- entity masking in the parse encoder: owner/item/quantity words (known study words and unseen words) become one generic placeholder, forcing factors to rely on function words/verbs;
- factor-specific attention pooling and four factor heads;
- supervised contrastive loss per factor and paired invariance loss for intent/relation/structure across positive/negative pairs;
- checkpoint selection ranks novel parse, overall parse, worst factor, arguments, then later step; realization is not used as a tie-breaker;
- flat joint-combo baseline receives the same data and entity masking.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-110\run.py --mode all --device cuda --updates 1024 --seed 110031 --out .\NEXUS-110\runs\compositional-v1
```

If the output folder exists, use a fresh name such as `compositional-v2`.
The exam runs in a separate child process and the sealed exam is untouched by training.

Status: **IMPLEMENTED_NOT_RUN**.
