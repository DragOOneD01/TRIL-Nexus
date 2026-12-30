# NEXUS-149CR1 owner run guide

Fix pentru eroarea 149C din `release.run_architecture`:
`CUBLAS_WORKSPACE_CONFIG` trebuie setat înainte de inițializarea torch/CUDA.
R1 îl setează la începutul procesului și reutilizează 149C read-only.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR1\run.py --device cuda --out .\NEXUS-149CR1\runs\train-v1
```

Dacă folderul există, folosește `train-v2`. Fără fiting pe GSM8K/test;
`promotion = NONE`. După rulare trimite `NEXUS-149CR1\runs\train-v1\REPORT.md`.
