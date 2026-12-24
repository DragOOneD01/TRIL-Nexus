# Baseline 081R3-R1

Ultima rulare completă pentru partea istorică este final-20261220T150016-1797778816902932300. Ea a scris scorurile pentru 74 de cazuri istorice și toate predicțiile pentru 86 de cazuri sintetice. Scorarea sintetică s-a blocat când cadrele încărcate din JSON au intrat ca liste într-un dicționar cu chei tipizate. R4 adaptează aceste cadre în tuple numai la granița execuției și poate calcula referințele native fără a reface niciuna dintre predicțiile arhivate.

| Cohortă și metrică, brațul cu feedback verificat | Control 512 | Progressive 640 |
|---|---:|---:|
| Istoric, direct | 7/74 | 21/74 |
| Istoric, invers | 52/74 | 36/74 |
| Istoric, atomic R1 direct | 4/36 | 15/36 |
| Istoric, atomic R1 invers | 30/36 | 36/36 |
| Istoric, păstrarea entităților | 7/67 | 24/67 |
| Istoric, păstrarea cantității | 19/37 | 26/37 |
| Istoric, conservare direct–invers | 6/74 | 15/74 |
| Istoric, conservare invers–direct | 43/74 | 36/74 |
| Istoric, comportament HRL | 10/48 | 24/48 |
| Istoric, comunicare completă | 0/6 | 0/6 |
| Sintetic, direct | 0/86 | 0/86 |
| Sintetic, invers | 62/86 | 41/86 |
| Sintetic, conservare direct–invers | 0/86 | 0/86 |
| Sintetic, conservare invers–direct | 44/86 | 41/86 |
| Sintetic, comunicare completă | 0/6 | 0/6 |

R4 a notat predicțiile salvate în baseline-saved-20261220T151457-1797779697001926400. Această notare confirmă rezultatele de mai sus. Referințele native ale sinteticului și retenția rămân de calculat local. În istoricul nativ deja disponibil, progressive conduce la traducere directă și execuție condiționată. Martorul conduce la realizare inversă globală. Nu există un câștig în comunicarea închisă. Scorul invers atomic folosește propriul subset.

Pe istoricul cu feedback verificat, directul direcțional și negativ direcțional totalizează 3/12 și 6/12. Cadrele multiple au 0/12 la ambele modele. Întrebările au 0/6 la ambele. Sinteticul are 0 în fiecare dintre aceste grupe pentru traducerea directă. Examenul uman independent este indisponibil. Pragurile și selecția istorică rămân intacte.
