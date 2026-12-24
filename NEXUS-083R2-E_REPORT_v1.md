# NEXUS-083R2-E · Rezultatele alinierii native

**Verdict de cercetare: rezultat parțial.** Poarta 2 a fost trecută cu rolurile furnizate de evaluator. În acel regim, adresele locale singure au obținut aceleași rezultate native ca activările contextuale Academy. Din text brut, legarea autonomă rămâne sub pragurile cerute, în special pe construcții noi. Faza F ca execuție autonomă rămâne în așteptare.

## Ce s-a rulat

Fitul `study-v1` a folosit cele 512 cazuri study și 26 de perechi de adrese native, cu ajustare afină și zero pași de optimizator. Dev are 128 de cazuri, iar examenul sigilat are 256. Ambele trasee de predicție s-au încheiat pentru fiecare partiție. Evaluările complete sunt cele din `NEXUS-083R2-E-R1/runs/dev-score-v1` și `exam-score-v1`. Evaluarea inițială salvată pentru examen a fost blocată de o coliziune de import; este păstrată în arhivă. R1 a reutilizat fitul și predicțiile existente.

Fitul și cele două evaluări indică integritate istorică neschimbată. Am verificat amprenta checkpointului de aliniere și amprentele fișierelor de predicții, trasee și activări ale celor 20 de brațe salvate pe dev și examen. Nu am pornit alte rulări.

## E1 · Cu rolurile furnizate

| Braț | Comportament nativ dev | Comportament nativ examen | Contraste, aceeași formulare, examen |
|---|---:|---:|---:|
| Referință nativă exactă, cu obiectiv și acoperire etalon | 128/128 | 256/256 | — |
| Academy contextual + adrese | 122/128 | 244/256 | 116/128 |
| Lexical ordonat + adrese | 122/128 | 244/256 | 116/128 |
| Doar adrese | 122/128 | 244/256 | 116/128 |
| Contextual fără adrese | 57/128 | 113/256 | 8/128 |
| Pooled global | 58/128 | 116/256 | 0/128 |
| Corespondențe amestecate | 55/128 | 107/256 | 2/128 |
| Proiecție aleatoare | 58/128 | 116/256 | 0/128 |
| Injecție dezactivată | 58/128 | 116/256 | 0/128 |

Un contrast primește credit când ambele variante au rezultate native corecte și distincte. Brațul contextual cu roluri furnizate a obținut 95,3% comportament și 90,6% contraste, peste pragul de 85% în ambele măsuri. Avantajul față de proiecția aleatoare a fost de 50,0 puncte procentuale și față de corespondențele amestecate de 53,5 puncte. Toate criteriile Porții 2 au trecut.

Adresele locale și pozițiile rolurilor furnizate explică performanța observată fără un câștig măsurabil de la vectorii contextuali. Rolurile și aparițiile sunt furnizate în acest braț, iar predicția limitei de hopuri și a acoperirii rămâne în readout. Din 256 de cazuri, pozițiile muchiilor și ale obiectivului au fost corecte în toate, limita în 212 și acoperirea în 233. Cele 12 răspunsuri native greșite ale brațului contextual cu roluri furnizate au fost afirmații de inaccesibilitate pe hărți incomplete unde etalonul cerea abținere.

## E2 · Din text brut

| Indicator | Contextual | Lexical ordonat |
|---|---:|---:|
| Dev, interpretare semantică exactă | 0/128 | 0/128 |
| Examen, candidat complet corect prezent | 119/256 | 121/256 |
| Examen, interpretare selectată exactă | 119/256 | 121/256 |
| Examen, apariții exacte incluzând limita de hopuri | 130/256 | 121/256 |
| Examen, comportament nativ corect | 179/256 | 187/256 |
| Examen, ambele rezultate native corecte și distincte în același tipar | 58/128 | 60/128 |
| Examen, ambele interpretări corecte la parafrazare | 54/128 | 59/128 |
| Examen, ambele interpretări corecte după schimbarea ordinii propozițiilor | 52/128 | 58/128 |
| Examen, inaccesibilitate afirmată fără suport, dintre cazurile care cer abținere | 12/16 | 0/16 |

În examen, semantica exactă a fost **113/128 contextual și 121/128 lexical** pentru construcțiile întâlnite în study. Pe construcțiile ținute deoparte a coborât la **6/128 contextual și 0/128 lexical**. Pentru contextual, pozițiile muchiilor au fost corecte în 150/256 și pozițiile obiectivului în 137/256. O comparație a selecțiilor deja salvate cu ordinea dată doar de scorul local arată că 007 și semnalul din slotul R7 au schimbat șase selecții contextuale și 19 lexicale la examen, cu zero recuperări sau regresii complete de interpretare. Aceasta este o verificare a selecției din urme. Alternativele nu au fost reexecutate nativ.

În brațul contextual, toate cele 119 interpretări semantice exacte au avut un rezultat nativ corect. Celelalte 60 rezultate native corecte au venit din interpretări greșite care au produs același răspuns. Un scor de comportament de 179/256 supraestimează astfel înțelegerea completă. 081 nu a emis nicio muchie comparabilă în dev sau examen; contractul său de transport nu are interogarea de accesibilitate folosită aici.

## E3 · Geometria sloturilor

În test, cosinusul median între vectorul injectat și slotul nativ a fost 0,99837 pentru contextual cu roluri furnizate și 0,99878 pentru controlul cu adrese. Cu rolurile furnizate, ambele au acoperit toate cele 448 de muchii și 128/128 contraste în aceeași formulare. Fără marcaje, contextualul are cosinus median 0,99791 pe 308 muchii care puteau fi comparate, cu toate muchiile prezente în 179/256 cazuri. Diagnosticul deplasărilor în aceeași formulare a acoperit 79/128 perechi contextuale, cu cinci perechi excluse din cauza schimbării mapării adreselor. Cosinusurile se aplică subsetului cu muchii identificate și nu certifică obiectivul, acoperirea ori interpretarea întregii întrebări.

## Decizie și arhivă

Păstrăm injecția în slotul Frontier ca interfață cauzală validată cu roluri furnizate. Blocajul următor este generarea candidaților din formulări necunoscute, cu păstrarea aparițiilor, a obiectivului și a incertitudinii. Datele susțin o investigație țintită a acestor componente înainte de faza F sau de un pilot neliniar. Rezultatele nu stabilesc un avantaj contextual autonom peste martorul lexical și nu extind verdictul la întrebări umane independente ori la retenția istorică completă.

Arhiva păstrează sursa, manifestele, checkpointul de aliniere, predicțiile, măsurătorile și rapoartele rulărilor disponibile. Directorul `custodian_results/` include etalonul nativ post-evaluare, cu informație de răspuns. Păstrați-l în afara intrării unui candidat. Referințele și pozițiile private din faza D rămân în depozitul evaluatorului.
