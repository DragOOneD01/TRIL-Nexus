# NEXUS-167R3R1 owner run guide

**Fix selfcheck pentru NEXUS-167R3.** R3 rămâne intact; se corectează doar
așteptarea de shape din selfcheck (`[8,5]` în loc de `[8]`), fără nicio schimbare
de antrenament/evaluare.

## Ce rulează

Exclusiv **Stage L — litere/ortografie**, fără W/P/C:
- evaluare stabilă pe toate pozițiile fiecărui cuvânt held-out (o mască pe rând)
  + bootstrap SE/CI 95%;
- baseline unigram + bigram contextual;
- brațe `masked_bgru64`, `masked_bgru128`, `full_recon_bgru64`;
- rollback păstrat cu toleranță statistică `max(0.02, 2*SE)` + audit pentru
  vechea regulă ±0.01;
- prag mastery `0.40` neschimbat; fără progresie downstream;
- `--license-ack`, fără text brut, fără LLM/Colab, fără antrenament SVAMP/GSM8K,
  test GSM8K sigilat, integritate/lineage/core/access/retention; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3R1\run.py --device cuda --license-ack --out .\NEXUS-167R3R1\runs\stage-l-diagnostic-r1-v1
```

Dacă folderul există, folosește `stage-l-diagnostic-r1-v2`. După rulare trimite
`NEXUS-167R3R1\runs\stage-l-diagnostic-r1-v1\REPORT.md`.
