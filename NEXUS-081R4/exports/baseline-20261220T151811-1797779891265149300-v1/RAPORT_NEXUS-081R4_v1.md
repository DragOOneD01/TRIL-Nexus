# TRIL-Nexus · Verificarea rezultatelor NEXUS-081R4

**Verdict. Avantajul recuperării native față de alternativele neuronale rămâne nemăsurat.** În workspace sunt trei rapoarte R4, toate cu modurile baseline sau baseline-saved. Ultima rulare a refăcut referințele native pe GPU și a notat predicțiile arhivate ale celor două checkpointuri. Nu există un raport recovery sau restoration și nici fișierele recovery_grades.json sau sealed_recovery_predictions.json. Compararea condițiilor de feedback vechi din baseline nu măsoară ablația R4 integrated față de alternatives.

## Ultima rulare disponibilă

Rularea baseline-20261220T151811-1797779891265149300 a terminat cu MEASURED_SAVED_PREDICTIONS. Ponderile native, Academy, componenta epistemică și fișierele părinte au rămas neschimbate conform raportului. Mai jos sunt scorurile raportate pentru condiția verified din baseline.

| Cohortă | Checkpoint | Direct | Invers | Comportament HRL raportat | Comunicare completă | Corecții |
|---|---|---:|---:|---:|---:|---:|
| historical | control-512 | 7/74 | 52/74 | 10/48 | 0/6 | 0/74 |
| historical | progressive-640 | 21/74 | 36/74 | 18/48 | 0/6 | 0/74 |
| synthetic | control-512 | 0/86 | 62/86 | 9/60 | 0/6 | 0/86 |
| synthetic | progressive-640 | 0/86 | 41/86 | 9/60 | 0/6 | 0/86 |

În toate condițiile de feedback ale baseline-ului, toate numerele de corecții și degradări au rămas zero. Aceste rezultate descriu translatorul istoric și feedbackul lui. Loturile de recuperare R4, cu erori controlate și cu decodare naturală, rămân fără rapoarte în workspace.

## Neconcordanță la compararea execuției arhivate

Pentru progressive-640 pe istoricul cu feedback verificat, raportul original avea 24/48 la comportament HRL, iar recalcularea R4 a raportat 18/48. Am verificat cele șase cazuri care au schimbat verdictul. Toate conțin grafuri relaționale, iar efectele salvate din rularea originală sunt egale cu referințele istorice salvate când sunt comparate în aceeași reprezentare JSON. Recalcularea compară grafuri arhivate ca liste cu grafuri native construite ca tuple. Cele șase diferențe nu dovedesc o regresie. Scorurile HRL raportate prin această redare trebuie interpretate cu această limitare, inclusiv în cohorta sintetică. Nicio rulare sau sursă istorică nu a fost modificată.

## Acoperirea arhivei

Arhiva păstrează sursa, manifestele, cele trei rulări R4 disponibile și referințele istorice folosite pentru verificarea diferențelor. Nu s-au pornit antrenamente, inferențe sau examene pentru acest export.

Comandă pentru testul de recuperare pe progresiv, dacă va fi rulat local separat

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device cuda --mode recovery --arm progressive --cohort natural
```
