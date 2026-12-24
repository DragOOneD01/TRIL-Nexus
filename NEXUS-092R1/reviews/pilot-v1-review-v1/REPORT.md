# NEXUS-092R1 — Analiza pilotului

**Verdictul este PARTIAL.** B a fost selecția pe dezvoltare, dar la rece a egalat A pe toate pragurile noului examen. C a recuperat integral obiectivele vechi și a îmbunătățit ușor obiectivele noi. Accesul Frontier și retenția cognitivă au trecut. Niciun braț nu a câștigat cazuri prin traseul integrat față de interfața istorică.

| Metrică | Părinte 092 B pe examenul nou | A | B | C |
|---|---:|---:|---:|---:|
| Declarații exacte | 16/24 | 16/24 | 16/24 | 16/24 |
| Tranziții exacte | 16/24 | 16/24 | 16/24 | 16/24 |
| Argumentele ambelor operații | 16/24 | 16/24 | 16/24 | 16/24 |
| Compoziții exacte cu două operații | 16/24 | 16/24 | 16/24 | 16/24 |
| Compoziții extinse exacte | 0/24 | 0/24 | 0/24 | 0/24 |
| Obiective legate exact pe examenul nou | 4/48 | 16/48 | 16/48 | 17/48 |
| Interpretări exacte pe examenul istoric 091R4 | 101/126 | 96/126 | 97/126 | 110/126 |
| Obiective exacte pe examenul istoric 091R4 | 53/62 | 48/62 | 49/62 | 62/62 |

Valoarea 16/24 la două operații depășește pragul R1 de 12/24, dar părintele avea deja 16/24 pe aceeași partiție. Generalizarea nou demonstrată se vede la obiective, de la 4/48 la 16–17/48, și a apărut și în martorul A. Toate brațele ajung la 64/144 interpretări exacte și execuții exacte în diagnosticul tipizat. Traseul integrat rămâne la 21/144, exact cât interfața istorică, cu zero cazuri câștigate și zero pierdute.

## Comparația brațelor și a expunerii

După 4096 de actualizări, fiecare braț a parcurs 8.192 de exemple și 195.657 de tokeni-țintă. A a parcurs 202.282 de tokeni-sursă, iar B și C câte 207.585. B și C au parcurs aceleași exemple, în aceeași ordine. În C au fost supravegheate suplimentar 38.774 de poziții ale argumentelor pe durata antrenamentului complet.

Examenul a folosit checkpointurile alese pe dezvoltare, A la 2048, B la 4096 și C la 512. La checkpointurile examinate, expunerea cumulativă era 98.311, 195.657 și 24.689 tokeni-țintă. Rezultatul istoric al lui C este un semnal favorabil supravegherii în protocolul cu selecție pe dezvoltare. El nu măsoară un efect izolat la același pas de antrenament. C a trecut pragurile istorice de 101/126 și 60/62. A și B au rămas sub ele.

## Blocajul rămas

- Toate brațele au avut 0/24 interpretări exacte pentru factorul de gramatică nouă și 0/24 pentru variația combinată. Diagnosticul declarațiilor pe părintele 092 a separat acești factori. Formulările de posesie familiare au obținut 24/24 atât cu vocabular familiar, cât și cu vocabular nevăzut. Formularea cu stoc a obținut 0/24 în ambele condiții, deși cantitățile au fost copiate corect în toate cazurile.
- La compozițiile extinse, toate brațele au încheiat secvența prea devreme în 24/24 de cazuri. Furnizarea prefixului corect a lăsat acuratețea secvenței întregi la 0/24. Niciun braț nu a interpretat integral vreunul dintre cele 24 de enunțuri cu premise și obiectiv.
- B a redeschis toate cele 24 de jurnale din proba conversațională, însă numai patru sesiuni aveau deja starea anterioară corectă. Niciuna nu a furnizat un răspuns complet corect după redeschidere. Obiectivele recunoscute de traducător când contextul complet era disponibil ca text nu echivalează cu rezolvarea aceleiași sarcini din jurnal.

## Retenție Frontier

Accesul Frontier a trecut **11/11** pentru selecția B. Atât traseul istoric, cât și cel integrat au trecut inventar 48/48, relații 32/32, conversație 28/28, transformări 43/43 și matematică 5/5. Probele suplimentare de conversație și incertitudine au trecut fiecare cu 32/32. Examenul înregistrează zero apeluri la profesor și nu include o evaluare umană independentă.

Analiza folosește exclusiv sumarul și fișierele salvate în pilot, inclusiv examenul la rece, diagnosticul factorial, istoricul alocărilor și verificările de retenție. Nu a fost pornită nicio rulare suplimentară.
