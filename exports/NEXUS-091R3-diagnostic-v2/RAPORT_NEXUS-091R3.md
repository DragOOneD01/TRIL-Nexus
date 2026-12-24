# NEXUS-091R3 — Raport de achiziție lingvistică independentă

**Verdict PARTIAL.** Au existat actualizări reale, rezultate persistente pe vocabular sintetic nevăzut și retenție completă. Traductorul antrenat nu a atins pragurile de semantică individuală și compoziție. Nu a fost promovat. Rularea nu a apelat Qwen.

## Corpusul recuperat

Cele 2.048 de propuneri R2 și diagnosticele lor au fost verificate față de artefactele sigilate. R2 admisese 967 și selectase 675. R3 a separat fidelitatea englezei de înțelegerea studentului și a validat țintele direct prin operațiile tipizate Frontier, cu rezultat și stare comparate cu lumea sursă.

| Clasificare independentă | Număr |
| --- | ---: |
| VERIFIED_SOURCE | 802 |
| VERIFIED_PARAPHRASE | 1.212 |
| UNVERIFIED_PARAPHRASE | 28 |
| INVALID | 6 |

Brațul B a păstrat toate cele 675 de lecții, cu 391 de enunțuri sursă și 284 de reformulări. Brațul C a validat și folosit 2.014 lecții. Dintre ele, 1.047 fuseseră respinse în R2. Pentru 163 de reformulări cu sens verificat, modelul de copiere existent a primit enunțul sursă, iar textul profesorului a rămas în proveniență. Cele șase cazuri invalide au schimbat o apariție a identității unui participant. Reformulările neconfirmate au rămas în carantină. Nu s-au importat răspunsuri numerice de la profesor.

## Optimizare măsurată

B și C au pornit din același checkpoint inițial cu SHA-256 a9262b53dadfeb57e39fa0eb22e85da0602f7e543025770ac3d67efc3221a5e2. Fiecare a efectuat 128 de actualizări CUDA, cu acumulare pe două exemple per actualizare. Gradientul nenul a ajuns la encoder, decoder, ieșirea lexicală și mecanismul de copiere. În fiecare braț s-au schimbat 396.679 din 397.255 de valori listate ca antrenabile. Media pierderii pe primele și ultimele 16 actualizări a trecut de la 3,059 la 0,232 în B și de la 3,094 la 0,535 în C. Ambele checkpointuri au fost selectate la pasul 96 pe baza dezvoltării.

| Braț | Studiu, interpretare și execuție exacte | Studiu, reformulare exactă | Dezvoltare, interpretare și execuție exacte | Dezvoltare, reformulare exactă |
| --- | ---: | ---: | ---: | ---: |
| Inițial, comun | 0/20 | 0/20 | 0/24 | 0/24 |
| B, 675 de lecții | 13/20 | 13/20 | 10/24 | 10/24 |
| C, 2.014 lecții | 13/20 | 9/20 | 10/24 | 6/24 |

Prima rulare B a salvat toate cele 128 de actualizări și checkpointurile, apoi s-a blocat la raportarea memoriei Windows. Metricile au fost reconstruite din checkpointuri și comparate cu logul inițial. B nu a fost reantrenat. Valorile de memorie și timpul de fit pentru B au rămas indisponibile. Pentru C, operația de fit și evaluările intermediare au durat 69,4 secunde, cu vârf Torch de 244.738.560 octeți alocați pe CUDA și 1.059.028.992 octeți în setul de lucru al procesului.

## Examen la rece

Procesul Python 16812 a reîncărcat ambele checkpointuri după selecție. Examenul sintetic folosește vocabular separat și 256 de enunțuri fără suprapunere literală cu sursele sau ieșirile profesorului. Nu există un examen independent cu enunțuri redactate de oameni pentru această rulare.

| Măsură | Prag | A, interfața istorică | B | C |
| --- | ---: | ---: | ---: | ---: |
| Enunțuri simple, sens și execuție exacte | 90% | 106/128 | 63/128 | 63/128 |
| Compoziții, sens și execuție exacte | 80% | 118/128 | 0/128 | 0/128 |
| Conversații complete pe traseul integrat | 80% | 32/32 | 32/32 | 32/32 |
| Ambiguitate și informație insuficientă | 90% | 32/32 | 32/32 | 32/32 |
| Reformularea în engleză a enunțurilor simple | diagnostic | — | 63/128 | 42/128 |

B și C au obținut fiecare 43/43 la declarații, 20/42 la întrebări și 0/43 la tranziții. În toate cele 128 de compoziții, ambele modele au emis doar prima declarație. Execuția nativă a produs un număr egal cu răspunsul de referință în aceste cazuri, însă identificarea semantică a rămas 0/128. În toate cele 43 de tranziții, modelul a emis operația inițializării în locul schimbării. Acesta este un blocaj de interpretare și acoperire a secvenței, nu de calcul numeric.

Conversațiile complete și abținerile au rămas la nivelul interfeței istorice. În conversațiile simple, 64/64 realizări numerice propuse de B și 12/64 propuse de C au fost verificate de traseul nativ. Pentru restul, interfața a păstrat răspunsul nativ. Traseul păstrat a răspuns 20 la cazul de depozit deja validat. Formularea de depozit cu greșeală și replica cu mere și „cheeries” au rămas nerezolvate în probele istorice rulate separat.

Accesul Frontier a rămas 11/11. Retenția separată a nucleului și retenția cu B consultativ au obținut fiecare 48/48 inventar, 32/32 relații, 28/28 conversație, 43/43 transformări și 5/5 matematică. Retenția relațiilor măsoară competența existentă. Corpusul de inventar nu a antrenat relații noi.

## Decizie

Supervizarea independentă a deschis optimizarea și a păstrat îmbunătățirea pe declarații și o parte dintre întrebări după restart. La același buget, corpusul recuperat a egalat B la interpretare și a rămas sub el la reformulare. Datele nu susțin încă extinderea volumului cu aceeași metodă. Următorul diagnostic justificat este predicția tipului de operație și acoperirea tuturor premiselor și obiectivului pe aceleași date, înainte de o nouă campanie de generare.

Checkpointul B selectat rămâne experimentul consultativ disponibil. SHA-256 17b6dd71241ced312ef7eb300b09d96b586492803815dee7a32a61a55ea55877. SHA-256 al checkpointului C selectat 6e39bd69dbab00b02d688808531eeddfd2b7ce72efb626ef1317e4e23451e28a.
