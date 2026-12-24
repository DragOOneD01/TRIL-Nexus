# NEXUS-080-C — analiza examenului local

## Verdict

**PARTIAL.** Rularea `1797713020518966100` este ultimul raport salvat. A terminat examenul generat și a procesat fișierul cu 24 de întrebări în engleză. Rularea anterioară care a primit un substituent de cale s-a oprit înainte de examen și nu intră în calcule. Această analiză folosește exclusiv artefactele salvate. Nu s-a pornit nicio evaluare suplimentară.

## Ce a reușit

| Probă | Rezultat | Interpretare |
|---|---:|---|
| Achiziție relațională | 12/12 și 12 înregistrări persistate | 4/4 la fiecare dintre precedență, legarea argumentelor și condiționalitate. Alegere între două contracte structurale publice pe domeniu, pe baza consecințelor observate. |
| După restart, cu memorie | 68/92 stări finale corecte, 24 abțineri | 73,9% pe setul complet. Pragurile pentru execuție și aplicare după restart nu au fost atinse. |
| Înainte de achiziție și după restart cu memorie goală | 0/92 în fiecare control, toate abțineri | Câștigul din cohortă depinde de memoria dobândită. |
| Context, acțiuni și entități noi, cu același indiciu lexical | 68/68 în subgrupul compatibil cu două ocurențe | Succes de transfer în domeniul restrâns. Nu este numitorul examenului complet. |
| Ipoteze contrazise în brațul complet | 6/6 recuperate | 012R6 a folosit observațiile pentru revizuire. Brațul cu prior perturbat a recuperat separat 6/6. |
| Observația decisivă retrasă | 12/12 abțineri, zero decizii nesusținute | Nu s-au angajat relații când consecințele nu discriminau ipotezele. |

Pe familii, rezultatul complet după restart este 20/28 la precedență, 24/32 la legarea argumentelor și 24/32 la condiționalitate. Printre subgrupele reușite se numără 12/12 entități noi, 12/12 alte acțiuni, 12/12 schimbări ale ordinii în care acțiunile sunt menționate, 12/12 formulări noi cu același termen și 12/12 ocurențe repetate. Probele sunt generate și grupate în jurul acelorași expresii și contexte. Nu oferă o estimare de performanță pentru engleză în general.

## Unde a eșuat

1. **Indiciu relațional nou:** 0/12. Toate cazurile `unknown_paraphrase` folosesc variante lexicale artificiale neînvățate. Sistemul s-a abținut în toate. Acest control arată limita de transfer lexical a pilotului; nu este un examen de sinonime naturale.
2. **Trei operații:** 0/12, toate abțineri. În 12/12 dintre aceste cazuri, sistemul a recuperat totuși relația corectă. Eșecul apare la aplicare: contractul curent cere exact două ocurențe. Scorul de recuperare a relației, 80/92, diferă astfel de scorul de execuție, 68/92.
3. **Întrebări în engleză, 24/24 nerezolvate:** 0/24 răspunsuri verificate. Toate traseele s-au oprit la legarea semantică înaintea unei execuții matematice verificate. Motivele sunt 15 premise cu cantități neacoperite, 4 proprietăți sau modificatori nelegați, 2 consecințe condiționale nesuportate și câte un caz de modificator nelegat, cantitate neacoperită în întrebare și reprezentare numerică nesuportată. Aceste întrebări au fost redactate de asistent pentru evaluare și au fost date interfeței istorice 075R3. Codul `human_probe` consemnează `acquisition_used=false`. Rezultatul nu măsoară integrarea jurnalului 080-C în acel traseu și nici calitatea VM-ului pe expresii deja legate.
4. **R6:** 12 perechi, zero câștiguri și zero pierderi în rezultatul semantic. Reinjectarea a modificat 89/89 stări de intrare comparabile și 0/89 simboluri alese. Brațele cu feedback și fără reinjectare au ales corect în 12/12 fiecare. În acest experiment, datele susțin rolul observațiilor, al revizuirii 012R6 și al persistenței. Nu arată un câștig cauzal al reinjectării R6.
5. **Memorie perturbată:** 16/92 stări finale coincid cu ținta, deși 0/92 au relația corectă; 52 de ieșiri sunt greșite și 24 sunt abțineri. Cele 16 coincidențe provin din subgrupele cu formulare nouă sau acțiuni repetate. Rezultatul impune gradarea separată a relației, a argumentelor, a pașilor și a stării finale. Controlul a perturbat propunerea reamintită fără să rescrie jurnalul.

## Retenție și resurse

Ultima rulare a fost în modul `independent`, care nu relansează retenția istorică. Rularea locală separată `1797712449838765300` în modul `full` a relansat-o. Aceasta a reprodus 078 la 12/12 achiziții și 12/12 aplicări cu cheie după restart, 079 la 16/16 pe fiecare dintre cohortele sale de adresare și controale, și 080-A la 64/64 compoziții și 24/24 recuperări. În 080-A/B s-au reprodus 021R1 la 32/32, predicțiile istorice 015IR3 la 640/640 și matematica la 310/312, cu zero rezultate anterior corecte pierdute. P6 a rămas nerezolvat. Cele două rulări 080-C folosesc aceeași cohortă relațională deterministă și nu sunt replici independente.

Ultimul examen a durat 128,3 secunde. Vârful procesului principal a fost aproximativ 992 MiB RAM. Alocarea CUDA raportată a fost 207 MiB în procesul de achiziție și 200 MiB în procesul de reîncărcare. Integritatea a trecut pentru sursele înregistrate și checkpointurile protejate. Au fost raportate 39.654.660 de parametri existenți, zero cu gradient activ, zero parametri noi și zero actualizări.

## Direcția următoare propusă

**Începe cu o probă de legare verificabilă a premisei în reprezentarea nativă, apoi adresează transferul lexical și extinderea la trei ocurențe separat.** Primul prag este ca un enunț brut să producă entități, atribute, cantități, operații și relații de ordine cu proveniență înainte de a apela 021R1 și 015G. Compară aceeași problemă în două treceri: premise tipizate furnizate pentru controlul competenței cognitive și enunț brut pentru testul de achiziție. Pentru acceptare brută, ascunde reprezentarea etalon și punctează succesul numai când legarea, traseul verificat și consecința sunt toate corecte.

Reutilizează 010 pentru memorie, 012R6 pentru observații discriminante, 007/008/009 pentru legare și verificare și 021R1 pentru selectarea contractelor. Un caz inițial cu două entități și două operații este suficient pentru a izola locul unde se pierde sensul în traseul uman. După aceea, schimbă separat expresia relațională fără să schimbi sensul și testează trei ocurențe fără să schimbi indiciul lexical. O extensie neuronală locală și înghețarea nucleului au sens abia după ce aceste controale arată că lipsa de generalizare se află în reprezentare și nu în interfața de compoziție.

La curățarea unui caz negativ, cere o observație nouă ori verifică relația contextuală înainte de execuție. Nu folosi un răspuns corect accidental ca dovadă că sensul a fost recuperat. Nicio nouă implementare de achiziție și nicio evaluare nu au fost lansate pentru analiza de față.

## Cum se citește arhiva

- `sources/` conține codul versiunii, lansatorul și modulele istorice direct relevante, cu structura proiectului păstrată. Arhiva este un dosar de analiză, nu o distribuție autonomă cu checkpointuri.
- `results/1797713020518966100/` conține ultimul raport, urmele de achiziție, răspunsurile sigilate, proba de restart și cheile evaluatorului. Folosește `grader_only.json` numai pentru analiză după evaluare.
- `results/1797712449838765300/` conține rezultatul complet anterior și logurile de retenție. `results/1797712364620954900/` conține rezultatul pilotului.
- `exam/exam_080c_v1.jsonl` este setul folosit în ultimul examen. `MANIFEST_SHA256.json` verifică bytes din arhivă.
