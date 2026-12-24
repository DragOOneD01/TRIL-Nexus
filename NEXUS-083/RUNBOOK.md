# Rulare locală NEXUS-083

Comenzile se execută din rădăcina TRIL-Nexus, în PowerShell. Fiecare comandă creează un director unic în NEXUS-083/runs. Toate folosesc checkpointurile istorice înghețate.

## Cartografie

Comparația completă a celor nouă checkpointuri.

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083\run.py --device cuda --mode cartography --checkpoint all
```

Comparația redusă pentru prima rulare folosește 081R1, 081R2 control, 081R3 progressive și 081R3-R1 progressive.

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083\run.py --device cuda --mode cartography
```

## Intervenții

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083\run.py --device cuda --mode interventions --checkpoint 081R3-R1-progressive
```

## Examinare brută sigilată

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083\run.py --device cuda --mode raw --checkpoint 081R3-R1-progressive
```

## Retenție istorică

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083\run.py --device cuda --mode retention
```

Fiecare rulare produce summary.json și report.zip. Cartografia mai produce tensori de activare și două hărți SVG. Modul raw folosește setul sintetic sigilat. Examenul uman independent rămâne indisponibil. Arhiva de implementare include sursele și inventarul dependențelor, iar checkpointurile istorice sunt necesare în locațiile din parent_manifest.json.
