# NEXUS-158AR1 owner run guide

Fix pentru eroarea de la pornirea 158A: selfcheck-ul de calibrare folosea ca
fixture de fallback un rând corect la încredere 0.9, deci la `min_precision
0.99` exista prag valid și fallback-ul nu era testat. R1 folosește un fixture
cu toate rândurile greșite; logica de calibrare rămâne neschimbată. Restul
protocolului 158A este identic.

## Ce face

- audit read-only distribuție: curriculum nostru sintetic 151 vs ASDiv/MAWPS
  real vs SVAMP observat (OOV, lungimi, cantități, operații, semnături,
  cuvinte distinctive); SVAMP doar audit/regresie, nu antrenament;
- split salted nou `NEXUS-158A`; tokenizer hibrid cuvânt/caracter doar din
  train (`min_freq=1`, `<num>`); model direct slot-program nou de la zero cu
  rețetă clasică; runtime pre-René 151 (extracție transparentă, verificare
  sloturi, planner pas-cu-pas, abținere activă);
- calibrare dev-only pe precizie (implicit >=0.85, altfel abținere totală);
- sealed nou + exposed-50 + SVAMP observat; **toate logurile de antrenament în
  `REPORT.md` și `summary.json`**; gate-uri integritate/lineage/core/access/
  retenție; `capability_result = PARTIAL/FAIL`; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-158AR1\run.py --device cuda --license-ack --out .\NEXUS-158AR1\runs\real-teacher-v1
```

Dacă folderul există, folosește `real-teacher-v2`. Opțional `--steps 9000`
sau `--min-precision 0.90`. După rulare trimite
`NEXUS-158AR1\runs\real-teacher-v1\REPORT.md`.
