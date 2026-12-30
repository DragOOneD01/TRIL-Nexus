# NEXUS-149FR1 owner run guide

Fix pentru 149F (`PARTIAL_OR_FAILED`): modelul char-level era sub-antrenat pe
șabloanele lexicale cu **cuvinte-număr** (add/sub/mul: 0/7 pe lexical dev) și
pragul de încredere a rămas **0.0**, deci garda de încredere nu filtra nimic
(1 false accept pe GSM8K diagnostic).

R1:
- curriculum lexical independent extins: **700 train / 70 dev / 28 probe noi**
  (seed-uri noi, hash-urile lexicale 149F excluse);
- antrenament char-level **1500 pași**, evaluare dev la 100;
- calibrare reparată: `threshold = min(0.80, percentila 5 a încrederii pe
  candidații dev verificați-corecți)`, altfel `0.80` — doar pe dev;
- raport separat pentru lexical dev + gate `confidence_threshold_active`;
- restul identic: părinte frozen 149E, verificare semantică, retenție,
  GSM8K diagnostic neschimbat, probe must-abstain, fără fiting pe benchmark.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149FR1\run.py --device cuda --out .\NEXUS-149FR1\runs\lexical-v1
```

Dacă folderul există, folosește `lexical-v2`. `promotion = NONE`. După rulare
trimite `NEXUS-149FR1\runs\lexical-v1\REPORT.md`.
