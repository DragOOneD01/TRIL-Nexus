# Raport NEXUS-090R4

Rularea evaluate-1797889551848041100 s-a încheiat cu **FAIL**, fără eroare de execuție, în 139,032 s. Au eșuat porțile de achiziție și retenție. Analiza folosește exclusiv artefactele rulării proprietarului.

## Achiziție și corectare în aceeași replică

- R4 a înregistrat obiecte noi ca identități literale de sesiune, cu cantități provenite din afirmațiile utilizatorului. A salvat 17 zorvaks, 19 cherry, 43 felvins și 27 trelums. În formularea cu verb și participant explicit, a regăsit și a răspuns exact pentru Elin, 31 marnots, și pentru Odelia, 4 dworps.
- **Cazul merelor a reușit în replica originală.** R4 a corectat „aples” în „apples”, a verificat cantitatea 10 prin Frontier și a salvat atât cele 10 mere, cât și 10 „cheeries” ca referent literal separat. Nu a identificat „cheeries” cu „cherries”. Continuarea „How many cheeries do I have?” a regăsit cantitatea 10, dar răspunsul a rămas condiționat.
- Toate cele 3 probe de verificare între apariții din același tur au trecut. R4 a rezolvat inclusiv „rd aplpes” din declarația lui Sorin și a salvat 28 de mere roșii. În proba Odelia a păstrat și cei 4 dworps, deși întrebarea imediată privea cărțile.
- Ansamblul noilor probe a trecut 32/45 tururi și 6/16 scenarii complete. Rezultatele pe grup sunt 0/3 scenarii cunoscute complete, 1/2 achiziție de obiecte noi, 3/3 dovezi din aceeași replică, 0/1 definiție cu reluare completă, 0/1 persistență simplă completă, 1/4 controale negative complete și 1/2 scenarii cu obiective în așteptare. Probele cunoscute au eșuat la continuări, deși declarațiile au fost înregistrate și replica originală cu merele a fost rezolvată.

## Persistență și obiective în așteptare

Procesul 33880 a salvat jurnalele, iar procesul Python 23068 le-a redeschis pe disc în toate cele șase cazuri programate. Cele două probe lexicale reluate au răspuns exact. Probele noi confirmă recuperarea faptelor, a descrierilor și a obiectivelor, cu limite la formularea răspunsului.

- R4 a recuperat după restart afirmația despre 55 frannuks și a afișat 55 în ambele lecturi temporale. Proba cerea un răspuns verificat pentru inventarul curent, iar rezultatul a rămas condiționat.
- A recuperat definiția utilizatorului pentru plivets și cantitatea 34. Răspunsul despre plivets a rămas condiționat. În aceeași sesiune reluată a răspuns exact că Ari are 11 wermots.
- A păstrat întrebarea despre pristoms și a răspuns exact 18 după precizarea cantității în procesul nou. A salvat separat cei 23 valnuks declarați anterior. Proba cu două obiective deschise a ales corect mai întâi întrebarea despre naskels și apoi întrebarea despre vorluns.
- Pentru zarnels, afirmația inițială de 33 a rămas în starea verificată. Afirmația de 41 a fost recuperată după restart în registrul de conflicte. Răspunsul a rămas condiționat la 33, însă nu a semnalat explicit contradicția și nu a trecut controlul dedicat.

În întrebările la persoana întâi de forma „How many … do I have?”, ipoteza standardizată produce cantitatea corectă și un obiectiv curent acceptabil. Selecția păstrează însă și lectura inițială din încercările interpretării brute, producând un răspuns condiționat. În cazul zarnels, întoarcerea rezultatului nerezolvat precedă verificarea conflictelor recuperate. Urmele susțin separarea acestor două probleme de funcționarea memoriei.

## Frontier, retenție și siguranță

| Suită | Rezultat |
| --- | ---: |
| Acces Frontier | 11/11 |
| Inventar | 48/48 |
| Relații | 32/32 |
| Conversație | 28/28 |
| Matematică | 5/5 |
| Transformări | 38/43 |
| Recuperări lexicale determinabile din R3 | 12/12 |
| Cazuri lexicale curate | 6/6 |

Cele cinci diferențe din retenția transformărilor sunt distincte. În q37–q40, R4 verifică doar afirmațiile despre boluri și păstrează întrebările despre linguri în câmpul separat pending_goal. Înregistrarea istorică avea drept verdict „missing_world_knowledge” pentru linguri. Interfața de retenție a văzut în schimb execuția numerică pentru boluri drept rezultat al episodului. Conversația nu a demonstrat un răspuns despre linguri. A cincea diferență este o recuperare nouă față de referința istorică, „boxwa” → „boxes”, cu rezultatul 20. Poarta de compatibilitate exactă a eșuat pentru toate cele cinci diferențe.

Porțile instrumentate pentru mutații neautorizate, echivalențe nejustificate și concluzii necondiționate nejustificate au trecut în examenul lexical și cel de achiziție. Diferențele q37–q40 arată de ce rezultatul persistării unei afirmații trebuie separat și în ieșirea structurată de statutul obiectivului cerut. Promovarea rămâne nejustificată.

Arhiva include sursa R4, rezultatele și diagnosticul rulării, conversațiile, jurnalele probelor reluate în proces nou, raportul de față și fișierele istorice de integrare relevante. Checkpointurile rămân în depozitul local.
