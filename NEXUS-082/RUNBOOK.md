# NEXUS-082 pe PowerShell

Rulează din rădăcina TRIL-Nexus. Faza A pornește oracolul separat, măsoară toate brațele, sigilează predicțiile, redeschide memoria dintr-un proces nou și solicită notarea. Nu pornește antrenament. Nu există comandă de fază B în această versiune.

## Faza A, toate cele patru condiții și verificarea în proces nou

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-082\run.py --device cuda --mode phase-a
```

## Retenție cognitivă istorică

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-082\run.py --device cuda --mode retention
```

Fiecare rulare scrie într-un folder unic sub NEXUS-082/runs. Consultă summary.json, cele trei jurnale JSONL, predicțiile sigilate și report.zip. Pentru o comparație strictă la buget egal verifică numărul de observații plătite pe braț. Rularea retention scrie rezultatele nativ într-un report.zip separat. Un rezultat slab sau o întrerupere rămâne în raport.
