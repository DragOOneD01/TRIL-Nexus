# NEXUS-167R3R2 owner run guide

**Fix pentru selecția predicției la poziția mascată** în Stage L. R3/R3R1 rămân
intacte; R3R2 corectează doar `stable_accuracy` / `legacy_single_mask_accuracy`
(`gather` la poziția mascată) și le conectează în modulele folosite de
`train_arm`.

## Ce rulează

Exclusiv **Stage L — litere/ortografie**, fără W/P/C:
- evaluare stabilă toate pozițiile + bootstrap SE/CI 95%;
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
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3R2\run.py --device cuda --license-ack --out .\NEXUS-167R3R2\runs\stage-l-diagnostic-r2-v1
```

Dacă folderul există, folosește `stage-l-diagnostic-r2-v2`. După rulare trimite
`NEXUS-167R3R2\runs\stage-l-diagnostic-r2-v1\REPORT.md`.
