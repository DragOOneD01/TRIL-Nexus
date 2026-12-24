# TRIL-Nexus · Recuperare înghețată NEXUS-081R4 pe progressive-640

**Verdict. Recuperarea nativă a depășit alternativele neuronale pe lotul controlat, în principal prin păstrarea interpretărilor deja corecte. Pe lotul fără erori injectate a avut rezultate mai slabe și nu a corectat niciun caz nou. Condiția pentru un pilot de învățare din recuperări rămâne neîndeplinită.**

| Cohortă | Traducere exactă · alternative | Traducere exactă · integrat | Câștiguri / pierderi pereche | Comportament HRL · alternative / integrat |
|---|---:|---:|---:|---:|
| Controlat | 7/40 | 11/40 | 5 / 1 | 3/28 / 7/28 |
| Natural, fără injecție | 4/32 | 2/32 | 0 / 2 | 8/24 / 2/24 |

## De unde vine câștigul controlat

Toate cele cinci câștiguri pereche față de alternative provin din cazuri inițial corecte, pe care selectorul neural le-a stricat. Recuperarea integrată a păstrat 8/8 interpretări inițial corecte, față de 3/8 pentru alternative. Singura pierdere pereche este o abținere pe un caz insuficient determinat în care alternativa neurală a coincis cu referința. Ambele brațe au corectat exact aceleași trei erori injectate, c04, c12 și c20.

| Prag controlat | Rezultat integrat | Țintă | Verdict |
|---|---:|---:|---|
| Detectarea erorilor | 21/24 | 90% | Sub țintă |
| Corectarea erorilor | 3/24 | 85% | Sub țintă |
| Păstrarea angajamentelor corecte | 36/43 | 95% | Sub țintă |
| Abținerea pe cazuri insuficient determinate | 8/8 | 100% | Atinsă |
| Angajamente nesusținute | 2/40 | 0 | Sub țintă |

Localizarea a reușit în 6/24. Cele două angajamente nesusținute sunt c06 și c22, ambele cu un cadru lipsă. Rezultatul integrat a avut comportament HRL corect în 7/28, față de 3/28 pentru alternative și 16/28 pentru greedy. Comunicarea completă a fost 1/4 integrat și 0/4 neural. Greedy a avut tot 1/4.

## Ce s-a întâmplat fără injecție

Pool-ul de până la trei ipoteze conținea interpretarea de referință în 4/32. Două dintre acestea erau deja corecte inițial. Celelalte două, n17 și n25, au fost selectate corect de alternative. În ambele, după consumarea fișelor publice, investigația 012R6 a păstrat toate cele trei ipoteze și nu a certificat una singură. Integrat a păstrat cele două reușite inițiale sub formă de cadre parțiale susținute și a pierdut cele două câștiguri neuronale. Nu a detectat, localizat sau corectat vreuna dintre cele 22 de erori inițiale determinabile. Comunicarea completă a rămas 0/4 în ambele brațe.

Integrarea s-a abținut în 8/8 cazuri insuficient determinate, față de 4/8 pentru alternative, dar a lăsat nerezolvată interpretarea completă în toate cele 32 de cazuri. Limita observată are două componente. Interpretarea corectă lipsea de obicei din pool. În n17 și n25 era disponibilă, dar regula de compatibilitate a tratat alternativele fără predicție decisivă ca încă admisibile. Asta separă acoperirea propunerilor de capacitatea de selecție.

## Ce susțin ablațiile

Pe controlat, brațul cu verificare a obținut 8/40, iar brațul cu recuperare 11/40, cu trei pași de rollback în total. Brațul numai cu legare a avut tot 11/40. Compoziția a avut același scor final de traducere ca recuperarea. Dovezile amestecate au coborât scorul la 8/40, iar retragerea dovezilor la 0/40. Nativele pot proteja interpretări atestate în acest cadru, cu un cost de abținere și conservare parțială.

Integrarea și brațul fără R6 au avut aceleași cadre folosite, aceeași stare de selecție și aceeași realizare în toate cele 72 de cazuri. În cele trei localizări R6 controlate s-au modificat scoruri, dar ordinea ramurilor a rămas identică. Nu s-a măsurat un câștig cauzal R6 în rezultatul final.

## Proveniență și limite

Ambele rulări folosesc progressive-640, cu maximum trei ipoteze și o revizuire, fără actualizări ale ponderilor. Rularea controlată este recovery-20261220T152123-1797780083263597600. Rularea fără injecție este recovery-20261220T152234-1797780154116164100. Integritatea părintelui, a translatorului, a ponderilor native, a Academy și a modulului epistemic a fost confirmată în ambele rapoarte. Lotul fără injecție folosește enunțuri sintetice noi. Examenul uman independent și retenția comportamentală nu sunt incluse în aceste rulări. Rezultatele rămân experimentale.

Arhiva păstrează instantaneul identic al sursei din cele două rulări, predicțiile sigilate, notarea pe caz, metricile, integritatea și checkpointul progressive folosit. Nu au fost pornite alte rulări pentru acest export.
