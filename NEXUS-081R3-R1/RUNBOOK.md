# NEXUS-081R3-R1

Rulează din rădăcina TRIL-Nexus, în același mediu CUDA ca părinții R3. Comanda unică de antrenament continuă ambele brațe în pereche. Fiecare oprire semantică este comună. Pragul, motivul opririi, candidații selectați și ultimul pas comparabil sunt în summary.json.

## Continuarea pereche

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3-R1\run.py --device cuda --mode research-continue
```

## Examenele finale, cele cinci condiții R6 și retenția

Indică summary.json din rădăcina rulării research-continue. Scriptul verifică proveniența și selectarea pe dev a ambilor candidați. Examinarea scrie subdirectoare separate pentru historical, synthetic și native-retention.

```powershell
$r=(Read-Host 'Calea summary.json a rulării pereche NEXUS-081R3-R1').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3-R1\run.py --device cuda --mode final --research-report $r
```

Fiecare rulare creează un folder imuabil nou sub NEXUS-081R3-R1/runs. Arhiva report.zip conține artefactele acelei rulări și sursa. Pentru comparația cu același buget, folosește comparative_learning_curves.json și ultimul pas comun. Rezultatele examenelor pentru checkpointuri selectate individual pot reflecta pași diferiți.
