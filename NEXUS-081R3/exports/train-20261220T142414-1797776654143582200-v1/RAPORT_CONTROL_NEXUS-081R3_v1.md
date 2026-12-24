# TRIL-Nexus · Martorul NEXUS-081R3

**Decizie. Brațele decorrelated și progressive pot începe.** Martorul potrivit a încheiat toate cele 384 de actualizări suplimentare, până la pasul cumulativ 512. A reprodus scorurile și pierderea dev ale checkpointului R1 la restaurarea pasului 128. Pasul 512 a fost selectat pe dev și rămâne comparatorul martorului. Celelalte două brațe pornesc din checkpointul R1 de la pasul 128, cu același seed 81091 și buget de 384 de actualizări.

Rularea train-20261220T142414-1797776654143582200 a durat 145,6 s și a folosit aproximativ 1,11 GB RAM și 243 MB CUDA alocați la vârf. A păstrat 394.030 de parametri ai traducătorului. Ponderile native și fișierele părinte verificate au rămas neschimbate. Martorul a avut 141, 107, 69 și 67 de expuneri pe cele patru niveluri semantice.

## Evoluția pe setul dev

| Pas | Direct | Invers | Discriminare structurală ancorată | Cosinus global | Pierdere dev |
|---:|---:|---:|---:|---:|---:|
| 128 | 6/24 | 6/24 | 4/24 | 3/24 | 1.135 |
| 192 | 8/24 | 6/24 | 6/24 | 3/24 | 0.865 |
| 256 | 10/24 | 11/24 | 6/24 | 6/24 | 0.632 |
| 384 | 12/24 | 14/24 | 8/24 | 8/24 | 0.581 |
| 512 | 16/24 | 16/24 | 9/24 | 8/24 | 0.491 |

## Pragurile la pasul 512

| Metrică | Rezultat | Prag |
|---|---:|---:|
| Traducere atomică directă | 12/16 (75.0%) | 85% |
| Traducere atomică inversă | 12/16 (75.0%) | 85% |
| Păstrarea entităților | 14/22 (63.6%) | 90% |
| Păstrarea cantităților | 10/12 (83.3%) | 95% |
| Discriminare structurală ancorată | 9/24 (37.5%) | 85% |
| Echivalență de comportament HRL | 8/16 (50.0%) | 85% |

Comunicarea completă, măsurată prin ciclul cu rezultat nativ, a fost 2/8, iar cele două cazuri au avut și traducerea directă exactă. Controlul a rămas la 0/24 angajamente nesusținute în testul dev implementat. Relațiile direcționale pozitive și clasificarea pozitivă au rămas fiecare la 0/2 în traducere directă. Ambele familii cu cadre multiple au rămas la 0/2 în ambele direcții.

După prima abatere a decodării libere, la 27/32 poziții de pointer a fost corectă alegerea în clasa pointerilor cu prefix corect, față de 14/32 poziții cu valoare corectă în decodarea liberă. Diferența motivează comparația autoregresivă în B și C. Cauza la nivel de encoder sau decodor rămâne de stabilit.

Controlul R2 avea 14/24 direct, 21/24 invers și 8/24 cosinus global. R3 are alt corpus semantic comun, care include familii cu cantități repetate, deci această diferență este o referință istorică. Efectul decorrelării se măsoară între martorul R3 și B. C adaugă ordonarea progresivă și replay, cu expunerea efectivă consemnată în raport.

## Condiții pentru următoarea comparație

Rularea martorului are examenul sintetic sigilat. Nu conține un sigiliu de examen uman. Comparația comună de examen folosește cohortele istorică și sintetică. Dacă se dorește o comparație umană potrivită, aceasta cere candidați antrenați după sigilarea aceluiași fișier uman. Retenția comportamentală și promovarea rămân în așteptare.

Arhiva păstrează sursa exactă a rulării, manifestele, checkpointul de pornire, toate cele cinci checkpointuri ale martorului, curbele, gradientele, urmele dev și auditul curriculumului. Nu s-au pornit antrenamente sau evaluări suplimentare pentru acest raport.

Comandă pentru cele două brațe, de rulat local

```powershell
foreach ($a in 'decorrelated','progressive') { .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode train --arm $a; if ($LASTEXITCODE -ne 0) { break } }
```
