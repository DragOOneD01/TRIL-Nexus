# NEXUS-167R3 owner run guide

## De ce există

167R2 a continuat la Stage W/P/C deși Stage L nu a atins pragul de masterizare
(`0.2539 < 0.40`). Asta a încălcat regula „competenta se dobândește înainte de
trecerea la următoarea”. **167R3 repar prioritatea: doar Stage L — litere și
compoziție ortografică.**

## Ce testează

- **Fără W/P/C**: versiunea nu conține/rulează etapele următoare; indiferent de
  rezultat, `downstream_stages_executed=False`.
- **Prag neschimbat**: mastery rămâne `0.40`.
- **Evaluare stabilă**: maschează fiecare poziție de caracter din fiecare cuvânt
  held-out, una câte una; calculează acuratețea pe toate pozițiile, SE și CI 95%
  bootstrap; raportează separat first/middle/last/single.
- **Baseline transparente**: unigram de caractere + predictor bigram contextual
  din cuvinte reale de train — ca să vedem dacă 25% e problemă de model sau
  obiectivul/metrica e ambiguu.
- **Trei brațe**:
  - `masked_bgru64` — obiectivul/arhitectura veche, dar cu evaluare stabilă;
  - `masked_bgru128` — test de capacitate;
  - `full_recon_bgru64` — obiectiv alternativ: corupție + reconstrucție la toate
    pozițiile.
- **Rollback păstrat, dar corect statistic**: se dă rollback la `best_state` +
  LR halving doar când scăderea depășește `max(0.02, 2*SE)`; se numără separat
  câte evaluări ar fi declanșat vechea regulă ±0.01 (audit).
- **Baseline-uri / verificare**: cuvinte reale din splitul train ASDiv/MAWPS,
  `--license-ack`, fără text brut în artefacte, fără LLM/Colab/cloud, fără
  SVAMP/GSM8K training, test oficial GSM8K neatins, integritate/lineage/core/
  access 11/11/retention; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3\run.py --device cuda --license-ack --out .\NEXUS-167R3\runs\stage-l-diagnostic-v1
```

Dacă folderul există, folosește `stage-l-diagnostic-v2`. După rulare trimite
`NEXUS-167R3\runs\stage-l-diagnostic-v1\REPORT.md`.
