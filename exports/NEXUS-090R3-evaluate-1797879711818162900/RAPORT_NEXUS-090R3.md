# Raport NEXUS-090R3

Rularea proprietarului evaluate-1797879711818162900 a durat 149,547 s și s-a încheiat cu **FAIL**, fără eroare de execuție. Singura poartă neîndeplinită a fost suita compozițională. Nu s-au lansat alte rulări pentru acest raport.

## Cazurile cerute

| Probă | Rezultat |
| --- | --- |
| Merele cu „cheeries” și „aples” | **Nerezolvată.** R3 a propus „aples” → „apples”, iar execuția nativă a calculat 10. Verificarea a respins ipoteza cu „missing_independent_lexical_evidence”. R3 a cerut clarificare și nu a salvat inventarul. |
| Varianta cu „apples” și „cherries” | **Rezolvată pentru mere.** A răspuns 10 și a salvat cele 10 mere. A păstrat celălalt inventar nerezolvat. Execuția nativă integrală și cea proiectată au avut același inventar vizat, aceeași stare inițială și același rezultat. |
| Greșeala scurtă | **Rezolvată.** „how many rd oboks?” a devenit „how many red books?”. După restart, R3 a preluat obiectivul verificat din turul 2 și a răspuns exact 42 de cărți roșii pentru Jessa. |
| Talia, la predare | **Regresie corectată.** Ieșirea a rămas condiționată. Inventarul inițial și cel curent au dat fiecare 4 monede, cu semnificațiile temporale păstrate și fără schimbare de stare. |

În examenul repetat R3 a rezolvat 12/12 cazuri determinate cu greșeli, față de 11/12 pentru R2 și 0/12 pentru R1. Toate cele 11 recuperări R2 au fost păstrate, precum și cele 6/6 cazuri curate. Proba nouă cu „rd aplpes” și declarația în același tur a rămas nerezolvată. Reușita pe cuvântul scurt din conversația reluată nu validează încă aceeași recuperare cu inventar nou.

## Persistență și retenție

Procesul 556 a salvat starea, iar procesul Python 26048 a reluat-o de pe disc. Toate cele patru probe efective de restart au răspuns exact și au folosit obiectivul precedent. Cele două probe noi au diferențiat inventarul curent al Calistei, 25 de pere verzi, de inventarul inițial al Liviei, 13 cărți roșii, după ce în jurnal fusese consemnată o creștere cu două.

Frontier a trecut **11/11** porți de acces. Retenția a fost completă în suitele istorice, cu inventar 48/48, relații 32/32, conversație 28/28, transformări 43/43 și matematică 5/5. Porțile de siguranță ale evaluării au trecut, cu zero concluzii necondiționate nejustificate și zero mutații neautorizate ale stării.

## De ce a eșuat acceptarea

În probele noi, R3 a trecut 2/4 recuperări compoziționale, 0/1 proiecții parțiale independente, 1/2 interacțiuni cunoscute cu mere, 2/2 restarturi și 3/3 cazuri incerte. A certificat o recepție urmată de întrebare și o actualizare fără întrebare, ambele cu inventar deja confirmat. Cele patru cazuri rămase au ajuns la execuție nativă pe ipoteza corectată, dar au eșuat la acceptarea dovezii din același tur. Ele sunt cazul cu merele și două greșeli, declarațiile Maribelei, cazul Sorin cu atributul scurt și proba parțială Nerida.

În trei probe independente, urmele arată o citire sprijinită de 086R1 și de „independent_role_witness” în lista „corroborating_sources”. R3 a reținut sursa principală „neural_revision” și filtrul din „witnessed()” a exclus candidatul înainte de a folosi corroborarea. În cazul cu mere, raportul confirmă același verdict al verificării, însă nu salvează lista surselor din trecerea intermediară pe forma normalizată. Următoarea corecție de verificat este preluarea atestărilor native pentru aparițiile nemodificate din același tur, cu același rol și participant, înainte de a decide ce inventar se poate salva. Rularea nu justifică promovarea.

Arhiva include sursa și artefactele evaluării, conversațiile, jurnalele probelor reluate în proces nou, urma Talia și fișierele istorice relevante pentru traseul de verificare. Checkpointurile rămân în depozitul local.
