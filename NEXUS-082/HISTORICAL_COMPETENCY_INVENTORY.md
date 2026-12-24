# Inventarul competențelor istorice

Părintele cognitiv este 015IR3, rularea 1797421359369708400, combinat cu 021R1, rularea 1797440035396950500. 078 Engine restaurează acest runtime și 012R6. Manifestul fixează sursele, rapoartele și checkpointurile efectiv selectate. A se vedea parent_manifest.json.

| Sistem | Reprezentare și comportament demonstrat | Utilizare în faza A |
|---|---|---|
| 005R6 | Secvență de muchii și distribuție recurentă de simboluri | Priorul de clasare măsoară primul hop verificat și masa dată țintei după recurența de la hopul doi. |
| 005R7/006 | Graf, origine și țintă → distanță, pași și oprire | Frontier evaluează vecinii unei propuneri și contractele 021R1. |
| 007/008/009 | Triplete tipizate și operații orientate → propuneri, scoruri și urmă corectată | Verifică execuția fiecărei ipoteze pe grafuri publice. 009 repară traseul nativ; respingerea unei ipoteze întregi rezultă din observații. |
| 010 | Chei bipolare, jurnale și Index cu identificatori exacți | Păstrează evidența cumpărată și programul susținut. Un proces nou trebuie să refacă predicțiile numai din jurnal și probe. |
| 012R6 | Lumi candidate, fișe și semnale certificate | Actualizează posteriorul, alege fișa informativă și cere consens pentru a reține programul. |
| 015G/H/IR3 | AST, definiții, proceduri importate și execuții matematice. R4 a documentat 310/312 în referința integrată, cu P6 nerezolvat. | Păstrăm runtime-ul integrat și replay-ul original. Faza A relațională nu exercită direct achiziția de teoreme. |
| 019R1 | Activări native ale perechilor ordonate și teste de transfer | Reprezentarea legăturii propuse contribuie la ordonarea atomilor verificați. |
| 021R1 | Contracte disponibile sub un obiectiv și distanțe Frontier, 32/32 în testul istoric | Alege între observare, recompoziție și reținere când contractele sunt disponibile. |
| 028 și R9 | Interfață lingvistică bidirecțională, pointer și decodor contextual | Competență istorică pentru cercetare ulterioară. Faza A funcționează pe contracte și grafuri native, fără dependență de parser. |
| 054/R1 | Combinare de fragmente cu scorer NLI și listă de idei | Auditat ca referință istorică. Samplerul procedural nu intră în învățare. |
| 078–080 | Achiziție cu observații tipizate, adresare în scop, compoziție și recuperare | Refolosim loaderul integrat și jurnalul; reluăm suitele de retenție dedicate. |
| 081–081R4 | Traducere și probe de recuperare | Păstrăm fișierele și rezultatele negative. În R4, integrat a avut 11/40 față de 7/40 pe controlat și 2/32 față de 4/32 pe erori naturale. R6 nu a schimbat rezultatul final în acea comparație. |

Competențele sunt inventariate după intrările și ieșirile lor. Importul unui checkpoint nu îi dovedește contribuția. Faza A cere o comparație cu aceeași arhitectură și fără politica Alien, iar retenția cere executarea suitelor originale.
