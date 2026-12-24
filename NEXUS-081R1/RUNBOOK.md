# NEXUS-081R1 pe PowerShell

Rulează din directorul TRIL-Nexus. Pentru incidentul de la pasul 72, rulează direct pilotul R1. Checkpointul 081 de la pasul 64 stochează ponderile fără starea optimizatorului, așa că R1 pornește din nou cu același seed. Poți păstra rezultatul reevaluării R3 deja obținut cu 081. Pilotul implicit salvează la pașii 1, 64 și 128, dacă ajunge la buget. Poți folosi CPU pentru diagnostic înlocuind argumentul cuda. Fiecare comandă se execută pe o singură linie.

## Cartografie și probe native

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode cartography
```

## Reevaluare R3, pașii 1 și 192

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode r3-final
```

## Pilot bidirecțional, 128 de actualizări

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode train --arm bidirectional --updates 128
```

## Examen generat și restaurare într-un proces nou pentru cel mai recent pilot bidirecțional

```powershell
$r = Get-ChildItem .\NEXUS-081R1\runs\train-*\summary.json -File | Sort-Object LastWriteTime -Descending | ForEach-Object { Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json } | Where-Object { $_.arm -eq 'bidirectional' -and $_.status -eq 'CANDIDATE_PRODUCED' -and $_.selected } | Select-Object -First 1; if ($r) { .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode exam --checkpoint $r.selected } else { throw 'Nu există un checkpoint bidirecțional 081 selectat.' }
```

## Examen cu enunțuri independente, când ai un fișier JSONL

```powershell
$pt = (Read-Host 'Calea checkpointului 081 selectat').Trim('"'); $exam = (Read-Host 'Calea fișierului independent JSONL').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode exam --checkpoint $pt --independent $exam
```

## Antrenarea unui control la același buget și cu același seed

```powershell
$arm = Read-Host 'Alege forward, reverse, no-contrast, no-ground sau no-reconstruction'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode train --arm $arm --updates 128
```

## Examen comparativ cu cele mai recente checkpointuri selectate din brațele disponibile

```powershell
$a = Get-ChildItem .\NEXUS-081R1\runs\train-*\summary.json -File | Sort-Object LastWriteTime -Descending | ForEach-Object { Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json } | Where-Object { $_.selected -and $_.status -eq 'CANDIDATE_PRODUCED' } | Group-Object arm | ForEach-Object { '--checkpoint'; $_.Group[0].selected }; if ($a) { .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode exam @a } else { throw 'Rulează mai întâi brațele de antrenament 081.' }
```

## Retenție istorică

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R1\run.py --device cuda --mode retention
```

## Examen independent

Fișierul JSONL trebuie să conțină câte un obiect pe linie, fără titluri Markdown. Include text, paraphrase, distractor, graph și opțional public, result și family. Păstrează acest fișier în afara antrenamentului. Alege enunțuri și contraste proprii după ce ai selectat checkpointul pe dev. Următoarea linie ilustrează schema și face parte numai din documentație.

```json
{"family":"count","text":"Can you tell me how many seals Iona owns?","paraphrase":"What is Iona's seal count?","distractor":"How many seals does Ula own?","graph":[["@count","Iona","seals"]],"public":[["@stock","Iona","seals",17,true]],"result":[["@value","Iona","seals",17]]}
```

Recordurile disponibile

| Marker | Argumente, în ordine |
|---|---|
| @stock | proprietar, obiect, cantitate întreagă 0–255, polaritate booleană |
| @edge | sursă, relație before/above/behind, destinație, polaritate |
| @identity | entitate, clasă, polaritate |
| @count | proprietar, obiect |
| @value | proprietar, obiect, cantitate confirmată |
| @unknown | fără argumente |

Pentru examenul comparativ, păstrează același buget pe brațe. Argumentul checkpoint se poate repeta pentru a compara brațele în aceeași rulare. Începe cu pilotul. Dacă validarea arată că scade doar pierderea de antrenament, consultă raportul și nu extinde bugetul automat. Examenul istoric cu 24 de probleme ca test al lui 081 rămâne amânat până la demonstrarea conservării și la acoperirea operațiilor necesare. Reevaluarea R3 folosește setul sigilat R3 și nu deschide această etapă.

Fiecare rulare scrie summary.json și report.zip într-un folder nou sub NEXUS-081R1/runs. Arhiva include sursa și artefactele acelei rulări, inclusiv checkpointurile noi dacă există. Modelele istorice sunt referite prin manifest și dependențele repo-ului local. În rezultate, HYPOTHESIS indică o propunere lingvistică, EXECUTED o execuție condiționată de premise, iar MEASURED semnalează existența observațiilor. Rubricile ablației păstrează separat corecțiile și degradările. Verifică și exemplele cu enunțuri de ieșire în afara gramaticii de notare.
