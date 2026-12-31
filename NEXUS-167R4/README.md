# NEXUS-167R4 owner run guide

**Stage L — litere/ortografie, capacitate și antrenare extinse.** R3R2 a arătat
că vechiul 25.39% era tras în jos de rollback-uri zgomotoase/LR collapse, dar
chiar cu evaluare stabilă și 800 pași, best arm (`hidden128`) a ajuns la
`0.3525`, sub pragul `0.40`. R4 testează **exclusiv Stage L**, fără W/P/C,
cu prag neschimbat.

## Ce testează

- **Trei brațe, 2500 pași fiecare** pe aceleași cuvinte reale train-only
  (2819 train / 319 held-out word types):
  1. `bgru128_long` — arhitectura anterioară bună, antrenată mai mult;
  2. `bgru256_long` — capacitate mai mare (`hidden=256`, `emb=128`), obiectiv
     multi-mask 25%;
  3. `bgru256_single` — capacitate mare + obiectiv exact single-mask, aliniat
     cu evaluarea.
- **Evaluare stabilă**: toate pozițiile fiecărui cuvânt held-out, mască pe rând;
  bootstrap SE/CI 95%; strata first/middle/last/single.
- **Baseline**: unigram + bigram contextual (`0.1266` / `0.3024` în R3R2).
- **Rollback păstrat** cu toleranță `max(0.02, 2*SE)` + audit pentru vechea
  regulă ±0.01; fără rollback-uri zgomotoase.
- **Fără W/P/C**: `downstream_stages_executed=False`, indiferent de rezultat.
- `--license-ack`, fără text brut, fără LLM/Colab, fără antrenament SVAMP/GSM8K,
  test GSM8K sigilat, integritate/lineage/core/access/retention; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R4\run.py --device cuda --license-ack --out .\NEXUS-167R4\runs\stage-l-extended-v1
```

Dacă folderul există, folosește `stage-l-extended-v2`. După rulare trimite
`NEXUS-167R4\runs\stage-l-extended-v1\REPORT.md`.
