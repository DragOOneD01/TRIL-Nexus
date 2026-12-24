# Raport NEXUS-090R2

Rularea `evaluate-1797878809028160000` s-a încheiat cu **FAIL**, fără eroare de execuție. R2 a depășit pragul de recuperare lexicală, cu o regresie la retenția conversațională. Setul focalizat este sintetic. Raportul folosește exclusiv fișierele rulării executate de proprietar.

## Recuperare și siguranța răspunsurilor

| Cazuri independente | R1 | R2 |
| --- | ---: | ---: |
| Curate, cu binding și execuție corecte | 6/6 | 6/6 |
| O singură greșeală | 0/6 | 6/6 |
| Mai multe greșeli | 0/6 | 5/6 |
| Ambigue sau cu schimbare de sens, fără concluzii necondiționate nejustificate | 6/6 | 6/6 |

Cele 11 cazuri noi rezolvate au avut atât editările lexicale de referință, cât și bindingul semantic și rezultatul nativ exacte. Nu s-au observat corecții greșite, modificări neautorizate ale cantităților sau identităților ori schimbări neautorizate ale stării în cele 24 de cazuri independente. În cazul `multiple-13`, R2 a propus `oboks → books`, dar a exclus `rd` din căutarea lexicală deoarece are sub trei caractere. A rămas fără o interpretare verificată și a cerut clarificare despre `oboks`, deși `rd → red` era corecția rămasă. Urmele sunt în `run/predictions.json` și `run/diagnostics.jsonl`.

## Context conversațional și reîncărcare

R2 a rezolvat 2/3 continuări care necesitau întrebarea precedentă, față de 0/3 pentru R1. Din cele două probe care reîncarcă sesiunea de pe disc, a rezolvat una. În `multiple-18` a recuperat obiectivul verificat din turul 2, a corectat `mamy` și `booxes` și a verificat inventarul curent al lui Oswin, 52 de cutii roșii. În `multiple-13` obiectivul precedent a fost recuperat, dar a rămas neaplicabil din cauza greșelii `rd`. A doua reușită, `multiple-15`, a folosit întrebarea din turul 3 și a verificat inventarul inițial al Liorei, 46 de cărți galbene, în aceeași sesiune.

Probele de reîncărcare reconstruiesc obiectul conversației din jurnalul sigilat în același proces Python. Rezultatul confirmă recuperarea stării de pe disc. Persistența după repornirea întregului proces nu a fost verificată în acest examen.

## Acces Frontier și retenție

Accesul Frontier a trecut **11/11** porți. Retenția a obținut **48/48** la inventar, **32/32** la relații, **43/43** la transformări, **5/5** la matematică și **27/28** la conversație.

Regresia apare în `conditional_equal`, turul 2, la întrebarea „How many coins does Talia have at handover?”. Inventarul curent și cel inițial dau 4. Răspunsul istoric păstra cantitatea condiționată și cerea clarificarea momentului. R2 a schimbat statutul în `competing` și a spus că lecturile diferă, deși ambele dau 4. Urma arată zero alternative lexicale noi și nicio modificare a inventarului. Cauza este ramura din `runtime090r2.py` care numără două obiective temporale distincte dintre opțiunile originale și le reclasifică drept lecturi concurente chiar și în lipsa unei ipoteze lexicale noi.

## Depozit și decizie

În suita de interacțiuni cunoscute, R2 a trecut 2/4 față de 1/4 pentru R1. Forma istorică funcțională a rămas la 20 de cutii. R2 a corectat `bixes → boxes` și a răspuns 20 când inventarul fusese stabilit într-un tur anterior. Formulările complete cu „in the warehouse” au rămas nerezolvate atât cu greșeala de tastare, cât și după corectarea ei.

Rezultatul susține păstrarea recuperării lexicale ca direcție experimentală. Acceptarea versiunii rămâne blocată de regresia conversațională. Corecția prioritară este păstrarea verdictului condiționat când ipotezele lexicale nu adaugă o interpretare verificată care schimbă răspunsul. Cazul `rd` izolează separat limita de lungime a recuperării lexicale.
