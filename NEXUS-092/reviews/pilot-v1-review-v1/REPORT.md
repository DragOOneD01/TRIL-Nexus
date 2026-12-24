# NEXUS-092 — Rezultatele pilotului

**Verdictul examenului la rece este FAIL.** Brațul B, selectat pe dezvoltare, a depășit martorul A la tranziții și la legarea argumentelor, dar a rămas la 0/24 compoziții exacte cu două operații și 0/24 compoziții extinse. Supravegherea suplimentară din C nu a adus un câștig măsurabil la rece. Accesul Frontier și toate pragurile istorice de retenție au trecut.

## Examenul sintetic sigilat, 144 de cazuri

| Metrică | A, martor | B, progresiv | C, progresiv cu supraveghere |
|---|---:|---:|---:|
| Declarații exacte | 0/24 | 0/24 | 0/24 |
| Tranziții exacte | 6/24 | **10/24** | 9/24 |
| Argumente corecte în ambele operații, fără a evalua tipul operației | 0/24 | **8/24** | **8/24** |
| Compoziții exacte cu două operații | 0/24 | 0/24 | 0/24 |
| Compoziții extinse exacte | 0/24 | 0/24 | 0/24 |
| Obiective recuperate exact | 0/48 | 0/48 | 0/48 |
| Execuții Frontier exacte din propunerea tipizată | 6/144 | **10/144** | 9/144 |
| Cazuri exacte în traseul integrat | 5/144 | 5/144 | 5/144 |
| Cazuri câștigate / pierdute față de traseul istoric | 0 / 0 | 0 / 0 | 0 / 0 |

Comparația folosește selecțiile pe dezvoltare A la pasul 512, B și C la pasul 2048. La pasul 2048, A obținuse 24/72 interpretări exacte pe dezvoltare, iar B și C câte 36/72. B și C au avut același program și câte 111.001 tokeni-țintă, cu 26.368 poziții de legare supravegheate suplimentar în C. A a parcurs 87.106 tokeni-țintă. Diferența B–A combină ordinea progresivă cu expunerea la material recombinat și un volum diferit de tokeni.

## Unde s-a blocat

Auditul a verificat că reprezentările tipizate cerute se pot serializa, decoda și executa prin Frontier când ținta este corectă. La rece, B a identificat eticheta operației în 22/24 tranziții, dar a păstrat toate argumentele și tipul corect în numai 10/24. În cele 24 de compoziții cu două operații, B a decodat numai 16 din cele 48 de operații cerute. Nicio secvență completă din această familie nu a fost corectă nici cu prefixul corect furnizat. În familia extinsă, B a încheiat secvența prea devreme în 24/24 de cazuri.

Brațele progresive au intrat în nivelul 4 la pasul 385 și au rămas acolo până la final, fără să ajungă la nivelurile dedicate obiectivelor compuse și conversației. Pragurile de diagnostic au rămas neatinse. Examenul arată dificultăți de identificare a operației, legare a argumentelor și păstrare a întregii secvențe. Datele nu stabilesc o limită de capacitate a arhitecturii. Nu există examen independent redactat de oameni.

## Retenție și regresie lingvistică

Accesul Frontier a fost **11/11**. Atât traseul istoric, cât și cel integrat au trecut aceleași praguri de retenție: inventar 48/48, relații 32/32, conversație 28/28, transformări 43/43 și matematică 5/5. Probele suplimentare de conversație și incertitudine au trecut fiecare cu 32/32. Examenul a înregistrat zero apeluri la profesorul extern.

Pe vechiul examen NEXUS-091R4, B a urcat de la 81/126 la 101/126 interpretări exacte. Recuperarea obiectivului pe aceleași cazuri a scăzut de la 62/62 la 53/62. Retenția cognitivă a trecut, însă obiectivele lingvistice au regresat pe examenul istoric.

Surse locale: raportul și sumarul pilotului, sumarul și detaliile B din examenul la rece, programul progresiv, auditul fazei A și sumarul rece NEXUS-091R4. Analiza folosește exclusiv artefacte salvate.
