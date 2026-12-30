# NEXUS-147CR1 owner run guide

Fix pentru `SyntaxError` din `NEXUS-147C/gate_validity147c.py` (ultima linie a
lui `return dict(...)` avea `}` în loc de `)`). Nicio logică/metrică nu s-a
schimbat.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147CR1\run.py --out .\NEXUS-147CR1\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. Fără GPU, rețea sau antrenament.
După rulare trimite `NEXUS-147CR1\runs\audit-v1\REPORT.md` și `GATE_VALIDITY.md`.
