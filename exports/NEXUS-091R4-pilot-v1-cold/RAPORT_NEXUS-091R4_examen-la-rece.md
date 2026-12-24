# Raport NEXUS-091R4 — examen la rece

Rularea proprietarului pilot-v1-cold a reîncărcat checkpointurile selectate pe dezvoltare într-un proces Python nou, cu PID 7780. A terminat în 391 de secunde, cu verdict **PARTIAL** și zero apeluri la profesor. Setul sintetic rezervat a păstrat 126 din 128 de cazuri după auditul expunerii. Nu exista un examen independent cu enunțuri scrise de oameni.

| Măsură neurală | R3 înainte | A | B | C | Prag |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tranziții exacte | 0/32 | 16/32 | **19/32** | 16/32 | 70% |
| Compoziții exacte | 0/32 | 0/32 | 0/32 | 0/32 | 50% |
| Obiective complete recuperate | 14/62 | 62/62 | 62/62 | 62/62 | 90% |
| Declarații exacte | 32/32 | 32/32 | 32/32 | 32/32 | 95% |

Brațul B a generalizat cel mai bine la tranziții, cu 59,4%. Toate brațele au identificat 16/16 adăugări. B a identificat suplimentar 3/16 scăderi. A și C au tratat toate scăderile drept adăugări, iar B a confundat 13. Avantajul B este de trei cazuri într-un singur seed. Pragul de tranziții rămâne neîndeplinit în fiecare braț.

Toate brațele au produs secvențe complete ca lungime, fără oprire prematură. În toate cele 32 de probleme compuse, fiecare a folosit add în locul celei de-a doua operații init. Obiectivele au fost păstrate, inclusiv în compoziții, dar reprezentarea și starea finală au rămas greșite în toate aceste compoziții. Exactitatea cu prefix corect a fost la fel ca în decodarea autonomă, 78/126 la A, 81/126 la B și 78/126 la C. Reformularea a rămas la 62/126 pentru toate brațele.

## Trasee de execuție și retenție

Interfața istorică a rezolvat exact 108/126 de cazuri. Traseul integrat cu fiecare checkpoint a păstrat aceleași 108 reușite. Frontier a reconsiderat celelalte 18 cazuri în fiecare braț. Traseul integrat nu a obținut nicio reușită suplimentară la interpretare exactă. Execuția nativă izolată a rulat toate cele 126 de propuneri în fiecare braț, dar doar 46/62 de obiective au avut atât obiectivul corect, cât și cantitatea finală corectă. Execuția unei propuneri nu echivalează cu corectitudinea semantică.

Accesul Frontier a trecut **11/11**. Nucleul istoric și traseul integrat cu A, brațul ales pe dezvoltare, au trecut fiecare 48/48 la inventar, 32/32 la relații, 28/28 la conversație, 43/43 la transformări și 5/5 la matematică. Probele istorice de context și de gestionare a incertitudinii au trecut fiecare 32/32. Retenția integrată completă a fost măsurată cu A. B și C au rulat pe aceleași căi separate ale examenului. Rezultatul mai bun al lui B în examen nu schimbă selecția stabilită înainte de examen.

Declarațiile și obiectivele au trecut pragurile diagnostice. Tranzițiile și compoziția au rămas sub prag. Examenul pune blocajul rămas la identificarea operației, inclusiv după eliminarea terminării premature. Raportul, sursa, configurațiile, diagnosticul, rezultatele pe caz și checkpointurile sunt păstrate în arhivă. Analiza și arhivarea au folosit numai fișierele existente.
