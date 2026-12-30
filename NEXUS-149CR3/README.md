# NEXUS-149CR3 owner run guide

Fix pentru 149CR2: modelul prezicea bine dar decodarea batch continua să
genereze tokenuri **după EOS** pentru programele scurte (add/sub/mul/div/units),
de aceea apăreau ieșiri ca `add 10 2 2` sau `sub 51 12 2` în loc de `add 10 2` /
`sub 51 12`. Același bug corupea și `dev_exact` folosit la early stop.

R3 repară generarea (rândurile terminate rămân pe EOS) și decodarea (trunchiere
la primul EOS), păstrează curriculumul independent și protocolul de evaluare,
și adaugă graficul evoluției antrenamentului (`training-curve.csv` +
`training-curve.svg`, doar din logurile dev, fără date de examen/GSM8K).

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR3\run.py --device cuda --out .\NEXUS-149CR3\runs\train-v1
```

Dacă folderul există, folosește `train-v2`. Fără fiting pe GSM8K/test;
`promotion = NONE`. După rulare trimite `NEXUS-149CR3\runs\train-v1\REPORT.md`
și `training-curve.svg`/`.csv`.
