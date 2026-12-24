NEXUS-026R1 — TRIL după educația matematică

Extrage nexus026r1.py lângă nexus026.py în directorul TRIL-Nexus existent.
Păstrează fișierele originale, inclusiv runs, referințele și sursele istorice.

Comandă PowerShell din directorul TRIL-Nexus
& .\.venv-neural\Scripts\python.exe .\nexus026r1.py --device cuda

Comanda include verificarea inițială. Pentru verificare fără antrenament adaugă --preflight-only.
În cazul unei erori de memorie GPU poți folosi --batch 1. Se schimbă numărul de exemple pe actualizare.
Dacă ai mutat proiectul, referințele absolute din rapoartele istorice pot opri verificarea.

Punct de plecare
Se verifică amprentele rapoartelor originale 015IR2 și 015IR3, memoria globală și sursele 015IR3 și 026.
Se apelează direct nexus015ir3.ready. Acest încărcător reconstituie starea compusă din rețeaua HLR,
Frontier, controller, verificator, mecanismele de investigație, memoria formală și notații.
Se restaurează jurnalul global 015IR3. NEXUS-007/replay este o componentă internă încărcată de 015IR3.
Nu se lansează nexus026.main și nu se încarcă greutățile NEXUS-005R6 sau candidatul 026.
Referințele la codul 005R6 din funcțiile 026 sunt operații de calcul reutilizate pe HLR-ul activ.
Nicio înlocuire automată în lipsa fișierelor. Execuția este locală, fără servicii externe.

Protocol
1. Înainte de antrenament se execută retenția istorică 015IR3, inclusiv 312 probe de matematică,
   640 de predicții istorice, DR2, procedurile 015D–F, probe de recuperare și reutilizarea jurnalului.
   Cele două abțineri matematice istorice sunt raportate separat de pierderea unui răspuns corect.
   Nu se repetă descărcarea surselor. Jurnalul original se consultă cu buget de achiziție zero.
2. Candidatul ocupă locul nucleului activ în același sistem. Numai primele două blocuri HLR
   primesc gradient. Celelalte componente și memoriile rămân fixe. Aceeași lecție ca în 026,
   cu 768 actualizări, batch 2, lr 0.0001, validare la fiecare 128, seed 230023.
   Funcțiile 026 primesc propozițiile, întrebarea și numărul de pași. Muchiile structurate sunt
   folosite la replay separat. Nu există dicționar de răspunsuri sau reguli pentru întrebările de examen.
   Selecția folosește doar validarea. Pierderile de traseu nativ, stres, binding sau matematică
   pe probele de dezvoltare exclud o etapă. Se păstrează starea inițială dacă nu există progres sigur.
3. Se compară starea inițială și selecția pe examenul 026 și pe 64 de perechi suplimentare de lumi.
   Perechile noi au alte probleme, dar aceeași familie de formulări. Nu dovedesc generalizare liberă.
   Se măsoară dependența de text prin eliminarea faptelor și a întrebării în două probe separate.
   În proba de aplicare, destinația prezisă alege o valoare dintr-un inventar numeric public.
   VM execută double sau square din memoria matematică existentă. Operația este furnizată explicit.
   Pentru fiecare pereche se păstrează aceeași operație și același inventar. Este necesar și traseul exact.
4. Se reface evaluarea sistemului pe candidatul selectat, după golirea memoriei temporare a selectorului.
   BOUNDED_PASS cere progres, minimum 90% trasee și perechi complete pe ambele examene, dependență de
   text, aplicare corectă pe traseele reușite, retenție și integritatea originalelor. Nu se face promovare.
   FAIL_OR_PARTIAL semnalează criterii neîndeplinite. Dacă best_step este zero, selecția este părintele.
   BASELINE_MISMATCH oprește lecția. ERROR sau INTEGRITY_FAILURE necesită examinarea raportului.

Raportul este în runs\NEXUS-026R1-TRIL-POST-MATH_report_*.zip, inclusiv în caz de eroare gestionată.
Dacă selecția a schimbat efectiv greutățile, candidate_unpromoted.pt este salvat numai în directorul
noii rulări. Acesta conține componenta modificată și proveniența. Trebuie folosit cu restul stării TRIL.
Nu este un model autonom. Arhiva raportului exclude greutățile.

Verificări la pregătire
S-a testat pe CPU codul lecției, inclusiv gradientul, cu instanța mică HLR cu greutăți aleatorii.
S-au citit jurnalele istorice și s-au reprodus rezultatele celor 312 cazuri cu VM și selector logic
de control, separat de scriptul livrat. S-a testat detectarea unei pierderi simulate de retenție.
Greutățile reale și mediul CUDA al proiectului sunt necesare pentru evaluarea neuronală completă.
