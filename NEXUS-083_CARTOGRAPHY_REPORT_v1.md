# NEXUS-083 · Raportul cartografiei măsurate

**Verdict.** Blocajul confirmat este construirea unei reprezentări cognitive complete din engleză. HRL Frontier execută corect reprezentările native din acest studiu. Traducătorul pierde tipul cadrului și legarea argumentelor, inclusiv în cazuri pe care schema sa le poate exprima. Faza H rămâne în așteptare. Cartografia arată unde apar erori și ce semnal rămâne disponibil, iar corespondența utilizabilă între rolurile lingvistice și adresele native rămâne nedemonstrată.

## Rularea inspectată

Sursa rezultatelor este `NEXUS-083/runs/cartography-20261220T185522-1797792922815445800`, cu starea `MEASURED_CARTOGRAPHY`. Rularea CUDA a acoperit nouă checkpointuri și 216 cazuri sintetice, câte 72 în study, dev și exam. Au fost zero actualizări ale optimizatorului. Raportul a înregistrat ponderi înghețate și 161 de fișiere protejate fără modificări. Timpul a fost de 169,94 s, cu aproximativ 1.004 MiB vârf de memorie de proces, 195 MiB VRAM alocați și 111 MiB de activări salvate. Examinarea brută, intervențiile și retenția au moduri separate și nu au rapoarte în directorul NEXUS-083 pentru această livrare.

## Localizarea pierderii

| Etapă | Ce s-a măsurat | Ce susține rezultatul |
|---|---|---|
| Academy, tokeni și roluri | În axa de direcție, tokenii marcați ca sursă și destinație separă fiecare 2/2 contraste la ieșirea contextuală. În axa de cantitate, tokenul marcat separă 2/2 la embedding și 1/2 după contextualizare. | Identitatea lexicală rămâne accesibilă în unele poziții. Rolurile sunt furnizate evaluatorului de corpus, deci cifrele nu măsoară identificarea autonomă a rolului. |
| Academy, reprezentare globală | În exam, 2/24 triplete la embedding și 3/24 la media ieșirii contextuale. Media acelei ieșiri și vectorul pooled au același scor și aproape aceeași geometrie. Direcția, cantitatea, obiectivul de întrebare și ordinea secvențială au fiecare 0/2 global. | Semnalul local pentru unele roluri se diluează în media globală. Comparația dintre două medii nu izolează o degradare la operația de pooling. |
| Intrarea și encoderul traducătorului | Pentru progressive 640, sursa și destinația scad fiecare de la 2/2 în axa de direcție la Academy norm2 la 0/2 atât la intrarea fuzionată, cât și la encoder. Cantitatea scade de la 1/2 la 0/2 în aceeași comparație de rol. | Pierderea accesibilității în această metrică apare deja înaintea decodării. Corespondența este descriptivă și are două triplete pe axă. |
| Decodorul și pointerul | Progressive 640 începe cu tipul corect în 17/54 cazuri, produce cel puțin un cadru analizabil în 13/54 și are 0/54 cadre complete exacte. Sub prefixul corect, pointerul alege forma lexicală corectă în 91/282 poziții și poziția corectă în 52/114 cazuri cu apariție unică. | Eroarea atinge selecția tipului și legarea rolurilor. Prefixul corect ajută diagnosticul, iar legarea rămâne adesea greșită chiar în această condiție. Aparițiile repetate nu sunt rezolvate de metrica de poziție. |
| Contractul de transport 081 | 18/72 cazuri exam au reprezentare nativă, dar sunt în afara schemei 081 din experiment: câte șase pentru proprietăți, agregare peste entități și secvențe. | Aceste cazuri au o limită explicită de reprezentare. Scorurile de traducere exactă folosesc celelalte 54 de cazuri. |
| HRL Frontier cu referințe tipizate | 216/216 corecte: 150 planuri native și 66 cazuri cu cadre. Au fost observate 2.250 evaluări ale controlerului și 1.478 de pași de propagare. Diagnosticul R6 separat a reprodus 36/36 trasee relaționale. | Controlul pozitiv validează execuția contractelor din studiu. În inventar, cantitatea ajunge la VM ca premisă tipizată, deci scorul slab al sondei pe activările de rutare Frontier este compatibil cu execuția exactă. |

Un exemplu din `exam-direction-0-0`: enunțul „The position behind Ressa is occupied by Keva” are sursa **Keva** și ținta **Ressa**. Progressive 640 a produs `@edge The behind Keva @yes`, cu relația copiată și ambele argumente greșite. În `exam-quantity-0-0`, a copiat numărul corect, **94**, dar a omis tipul cadrului și a folosit cuvântul **against** într-un câmp de argument. Numărul prezent la ieșire nu a devenit o premisă executabilă.

În Frontier, direcția și a doua relație se separă fiecare 2/2 la encoderul de muchii și în starea de sosire, apoi 0/2 în logiturile controlerului. Acea ieșire servește alegerea pasului de control. Scăderea ei nu s-a tradus într-o eroare în execuția nativă observată.

## Checkpointurile traducătorului

Numitorul pentru cadre exacte este 54 pe partiție. Coloana pointer folosește prefixul corect la fiecare pas și măsoară potrivirea formei lexicale în 282 de poziții exam. Nicio coloană nu măsoară răspunsul final la întrebarea umană.

| Checkpoint | Pas | Study | Dev | Exam | Pointer exam |
|---|---:|---:|---:|---:|---:|
| 081R1 bidirectional | 128 | 4/54 | 2/54 | 0/54 | 90/282 |
| 081R2 control | 512 | 4/54 | 2/54 | 1/54 | 114/282 |
| 081R2 hard-contrast | 512 | 4/54 | 2/54 | 1/54 | 111/282 |
| 081R2 role-pointer | 512 | 4/54 | 2/54 | 0/54 | 102/282 |
| 081R3 control | 512 | 4/54 | 2/54 | 0/54 | 91/282 |
| 081R3 decorrelated | 512 | 4/54 | 2/54 | 0/54 | 88/282 |
| 081R3 progressive | 512 | 6/54 | 2/54 | 0/54 | 79/282 |
| 081R3-R1 control | 512 | 4/54 | 2/54 | 0/54 | 91/282 |
| 081R3-R1 progressive | 640 | 8/54 | 2/54 | 0/54 | 91/282 |

Singurul caz exam cu un cadru exact la vreun checkpoint este același exemplu de polaritate, `exam-negation-1-0`. La progressive 640, semnalul geometric de polaritate este 2/2 la encoder și 1/2 în logiturile de vocabular ale decodării libere. Păstrarea unui semnal geometric și emiterea unui cadru complet au rezultate diferite.

## Cât de sigură este localizarea

- **Forma enunțului influențează puternic tripletele.** Pe cele 24 de triplete exam, contrastul are suprapunere lexicală mai mare cu ancora decât parafraza în 23/24, măsurată prin similaritatea Jaccard între mulțimi de cuvinte normalizate. Pe study și dev rezultatul este 22/24 în fiecare. Cu doi itemi pe axă, scorurile de geometrie arată sensibilitatea metricii la schimbarea formulării, fără să distingă complet efectul formulării de efectul semantic.
- **Sonda cantității testează extrapolare.** Cele șase valori study sunt între 14 și 19, iar cele șase valori exam sunt între 94 și 99. La Academy pooled eroarea absolută medie este 79,78, față de 80,00 pentru media study. La encoderul progressive 640 este 79,85. Măsurarea arată transfer numeric slab în acest protocol. Copierea exactă a numărului în unele ieșiri explică de ce un rezultat slab la această sondă nu implică dispariția tokenului numeric.
- **Proiecția R6 reproduce un singur semnal istoric.** Rangul efectiv zero în raportul ei rezultă din folosirea aceluiași semnal salvat pe toate cazurile. Această măsurare nu evaluează selectarea sau revizuirea live prin Soft Feedback.
- **Geometria între spații are acoperire diferită.** Pe 72 cazuri exam, CKA între Academy pooled și starea de sosire Frontier este 0,301. În perechile cu roluri furnizate din corpus, Academy–Frontier are CKA 0,126 pentru sursă și 0,211 pentru destinație, cu RSA de −0,064 și −0,001, pe 12 cazuri. Encoderul progressive 640–Frontier are CKA 0,027 și 0,038 pentru aceleași roluri. Ancorele Frontier folosesc sloturi locale. Media embeddingului 019R1 are rang efectiv zero pe aceste 12 referințe, astfel că CKA zero pe această medie indică o reprezentare agregată degenerată pentru comparație. CKA între cantitățile marcate extern în Academy și encoderul progressive 640 este 0,779 pe 58 de cazuri. Această potrivire locală nu măsoară reconstrucția relației sau utilizarea de către HRL.

## Decizia pentru faza H

**Amânată.** Datele susțin o degradare a legării rolurilor înainte de și în decodor, o limită a schemei de transport și execuție nativă solidă cu premise corecte. Lipsește o corespondență între spații care să păstreze rolurile și sensul sub schimbări de formulare și care să aibă efect măsurabil asupra execuției. Dovezile necesare pentru redeschiderea fazei H sunt o comparație cu formulări echilibrate și controale de rol/apariție, urmată de intervențiile deja pregătite asupra activărilor și de măsurarea efectului asupra comportamentului nativ. În această livrare au fost analizate doar fișierele salvate. Nu s-au rulat modele, intervenții, examene sau suite de retenție.

## Fișiere din arhivă

- `results/summary.json` și `results/integrity.json` păstrează starea și integritatea originală.
- `results/layer_metrics.json`, `results/cross_space_geometry.json` și `results/role_and_occurrence_geometry.json` conțin măsurătorile. Cele două fișiere SVG și tensorii originali sunt în același director.
- `results/native_reference.json` și fișierele `*-decoding.json` conțin trasarea nativă, predicțiile libere și diagnosticul de prefix.
- `source/` păstrează sursa studiului, cazurile sigilate, documentația și sursele istorice inventariate. Checkpointurile istorice rămân la căile din manifest.
