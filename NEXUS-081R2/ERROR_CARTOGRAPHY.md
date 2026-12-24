# Cartografia erorilor 081R1

Baza este examenul istoric exam-20261220T133339-1797773619849358000. Am analizat 370 de urme salvate, câte 74 pentru fiecare dintre cele cinci condiții de feedback. Cifrele din tabel sunt pentru feedbackul verificat.

| Prima abatere în traducerea directă | Cazuri |
|---|---:|
| Marker semantic sau relațional | 43 |
| Pointer de obiect | 15 |
| Terminare prematură | 3 |
| Legarea apariției | 1 |
| Total eșecuri directe localizate | 62 |

În 47 de cazuri secvența rezultată avea cadre invalide, iar în 55 ieșirea avea mai puține cadre valide decât referința. Aceste etichete se pot suprapune. În sens invers, 43 de ieșiri nu au fost interpretate de evaluatorul controlat și 13 au avut alt sens. În brațul verificat, niciunul dintre cele 33 de eșecuri de echivalență nativă nu a avut traducerea directă exactă. Această observație localizează eroarea înainte de execuție pentru cazurile respective.

Cele 12 traduceri directe exacte provin din familiile entitate, cantitate, obiect și negație pentru posesie, câte 3/6. Clasificarea pozitivă sau negativă, relațiile direcționale și secvențele cu mai multe cadre au obținut fiecare 0/6. Raportul JSON păstrează prima abatere pe caz, metricile după construcție, lungime și familie, plus detaliile reverse și HRL. O aliniere pozițională devine ambiguă după un marker eronat. Termenul „prima abatere” descrie decizia observată la ieșire. Localizarea într-un strat neuronal cere probele de activare și de pointer cu prefix verificat.

Raport derivat din rezultate salvate în runs/audit-20261220T134439-1797774279680869200/error_cartography.json.
