# TRIL-Nexus · Continuarea pereche NEXUS-081R3-R1

**Verdict. Progressive a depășit martorul pe unele competențe atomice și relaționale pe dev. Rezultatele disponibile nu arată un avantaj global. Examenele finale nu au produs scoruri.**

Rularea pereche research-continue-20261220T145108-1797778268168511800 a restaurat ambele modele la pasul 512. Ambele brațe au făcut câte 256 de actualizări și s-au oprit la pasul 768 din cauza regresiilor măsurate. Martorul a scăzut de la 12/16 la 9/16 în traducerea atomică directă. Progressive a scăzut de la 15/16 la 11/16 în aceeași metrică și de la 10/16 la 8/16 în echivalența comportamentului HRL față de pasul 640. Ponderile native și fișierele părinte verificate au rămas neschimbate.

## Comparația la același pas

| Pas | Braț | Direct | Invers | Atomic direct | Atomic invers | Discriminare structurală ancorată | Comportament HRL | Comunicare completă |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 512 | control | 16/24 | 16/24 | 12/16 | 12/16 | 9/24 | 8/16 | 2/8 |
| 512 | progressive | 14/24 | 14/24 | 14/16 | 14/16 | 12/24 | 9/16 | 0/8 |
| 640 | control | 13/24 | 18/24 | 11/16 | 16/16 | 8/24 | 8/16 | 2/8 |
| 640 | progressive | 15/24 | 14/24 | 15/16 | 14/16 | 13/24 | 10/16 | 0/8 |
| 768 | control | 11/24 | 21/24 | 9/16 | 15/16 | 10/24 | 8/16 | 2/8 |
| 768 | progressive | 11/24 | 15/24 | 11/16 | 13/16 | 10/24 | 8/16 | 0/8 |

La pasul 640, progressive conducea la traducere directă (15/24 față de 13/24), discriminare ancorată (13/24 față de 8/24) și comportament HRL (10/16 față de 8/16). La pasul 768, directul era egal la 11/24, iar martorul conducea la traducere inversă (21/24 față de 15/24). Progressive păstra un avantaj pe relații direcționale în traducerea directă (4/4 față de 2/4), cu 0/2 pe întrebări în ambele direcții și 0/8 în comunicarea completă, față de 2/2 și 2/8 pentru martor. Cadrele multiple au rămas la 0/4 direct în ambele brațe. Progressive a rămas în stadiul 3 și nu a avansat la stadiul de întrebări.

## Checkpointurile selectate pe dev

| Braț | Pas selectat | Direct | Invers | Atomic direct | Atomic invers | Discriminare structurală ancorată | Comportament HRL | Comunicare completă |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 512 | 16/24 | 16/24 | 12/16 | 12/16 | 9/24 | 8/16 | 2/8 |
| progressive | 640 | 15/24 | 14/24 | 15/16 | 14/16 | 13/24 | 10/16 | 0/8 |

Aceste două selecții provin de la pași diferiți. Pentru comparația experimentală la același buget se folosesc rezultatele pereche de mai sus.

## Examene finale și retenție

Ambele încercări final au revenit cu BLOCKED înainte de inferență. Prima a primit directorul versiunii NEXUS-081R3-R1. A doua a primit summary.json de la rădăcina aceleiași versiuni. Comanda cere summary.json din rularea research-continue. În folderele celor două încercări nu există predicții, note de examen sau raport de retenție. Nu există un verdict pe examenul istoric ori sintetic și nici o comparație cauzală a feedbackului R6. Examenul uman independent rămâne indisponibil.

Comanda cu raportul corect, pentru o rulare locală ulterioară

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3-R1\run.py --device cuda --mode final --research-report .\NEXUS-081R3-R1\runs\research-continue-20261220T145108-1797778268168511800\summary.json
```

Arhiva include sursa capturată la rulare, dependențele R3 din workspace, raportul perechii, curbele, diagnosticele, cele șase checkpointuri și rapoartele ambelor încercări blocate. Nu au fost pornite rulări suplimentare pentru acest raport.
