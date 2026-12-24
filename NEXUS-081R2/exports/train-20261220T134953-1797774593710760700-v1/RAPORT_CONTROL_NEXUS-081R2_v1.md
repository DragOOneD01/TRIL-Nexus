# TRIL-Nexus · Controlul NEXUS-081R2

**Decizie. Trecem la intervenții țintite.** Continuarea cu obiectivul R1 a produs progres real pe setul dev pe tot bugetul, iar traducerea atomică inversă a depășit pragul. Cinci dintre cele șase praguri de convergență evaluate au rămas sub țintă. Păstrăm pasul 512 ca referință pentru comparații.

Rularea train-20261220T134953-1797774593710760700 a restaurat la pasul 128 scorurile de 6/24 în ambele direcții și aceeași pierdere dev. A executat încă 384 de actualizări și s-a oprit la limita de buget, în 135,4 s. AdamW a fost reinițializat conform protocolului, deoarece checkpointul R1 conținea ponderi fără starea optimizatorului. Ponderile native și fișierele părinte au rămas neschimbate conform raportului rulării. Checkpointul selectat pe dev este control-step-0512.pt.

## Evoluția pe dev

| Pas cumulativ | Direct | Invers | Pierdere de antrenament | Pierdere dev | Discriminare semantică |
|---:|---:|---:|---:|---:|---:|
| 128 | 6/24 | 6/24 | — | 1.135 | 3/24 |
| 192 | 8/24 | 6/24 | 2.423 | 0.873 | 3/24 |
| 256 | 10/24 | 10/24 | 1.848 | 0.687 | 6/24 |
| 384 | 11/24 | 14/24 | 1.109 | 0.560 | 8/24 |
| 512 | 14/24 | 21/24 | 0.881 | 0.474 | 8/24 |

## Pragurile de convergență

| Metrică | Pasul 128 | Pasul 512 | Prag |
|---|---:|---:|---:|
| Traducere atomică directă | 6/16 | 12/16 (75.0%) | 85% |
| Traducere atomică inversă | 6/16 | 15/16 (93.8%) | 85% |
| Păstrarea entităților | 6/22 | 14/22 (63.6%) | 90% |
| Păstrarea cantităților | 10/12 | 9/12 (75.0%) | 95% |
| Discriminare semantică | 3/24 | 8/24 (33.3%) | 85% |
| Echivalență de comportament HRL | 6/16 | 8/16 (50.0%) | 85% |

Ciclurile au ajuns la 14/24 și 18/24. Comunicarea completă a reușit în 2/8, iar traducerile directe ale acelor două cazuri au fost exacte. În cohorta dev nu s-au observat angajamente nesusținute în testul implementat. Retenția și generalizarea pe examen independent rămân de măsurat.

## Ordinea intervențiilor

Începem cu hard-contrast, separat, din pasul 128 și la același buget de 384 de actualizări ca martorul. Discriminarea a rămas la 8/24 între pașii 384 și 512, iar traducerea directă a ratat ambele cazuri de clasificare pozitivă și ambele relații direcționale pozitive. Verificarea urmărește un câștig în traducerea directă și execuția HRL împreună cu scorul geometric.

Testul cu prefixul corect a găsit cantitatea potrivită la 12/12 și proprietarul la 14/14, în timp ce decodarea completă a păstrat cantitatea în 9/12 cazuri și entitățile în 14/22. În probă, numai 11/14 pointeri de proprietar au nimerit apariția așteptată, iar pointerul de clasă a rămas 2/6. Aceste rezultate separă accesul la token de legarea lui în cadrul complet. Brațul role-pointer rămâne comparația separată pentru erorile de rol și apariție.

Arhiva păstrează cele cinci checkpointuri ale controlului, curbele, gradientele, integritatea, sursele R2 și R1, auditul salvat și artefactele de bază R1. Modelul nativ înghețat se află în repo și este referit prin manifest. Raportul folosește exclusiv artefactele existente.

## Comanda intervenției propuse

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode train --arm hard-contrast --control-report .\NEXUS-081R2\runs\train-20261220T134953-1797774593710760700\summary.json
```
