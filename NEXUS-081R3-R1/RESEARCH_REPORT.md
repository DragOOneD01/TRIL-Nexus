# NEXUS-081R3-R1 · Continuarea pereche

## Referința salvată la pasul 512

| Metrică pe dev | Martor | Decorrelated | Progressive |
|---|---:|---:|---:|
| Traducere directă | 16/24 | 16/24 | 14/24 |
| Traducere inversă | 16/24 | 13/24 | 14/24 |
| Atomic direct | 12/16 | 12/16 | 14/16 |
| Atomic invers | 12/16 | 9/16 | 14/16 |
| Discriminare structurală ancorată | 9/24 | 11/24 | 12/24 |
| Comportament nativ echivalent | 8/16 | 9/16 | 9/16 |
| Comunicare cognitivă completă | 2/8 | 2/8 | 0/8 |

Progressive a atins ambele praguri atomice. La pasul 512 a trecut la stadiul 3 și a salvat cozile și stările necesare pentru replay. Scorurile directe și inverse generale au rămas sub martor. Poarta R3 obișnuită de continuare, care cere un câștig direct față de martor și păstrarea scorului invers, rămâne în implementarea R3, verificată prin manifest. Continuarea de aici are autorizare explicită exclusiv pentru cercetare. R1 folosește o versiune distinctă de checkpoint și starea RESEARCH_ONLY.

## Comparația autorizată

Cele două brațe restaurează checkpointurile originale control-step-0512.pt și progressive-step-0512.pt. AdamW păstrează starea celor 384 de actualizări R3, iar CPU/CUDA și samplerul restaurează fluxurile aleatorii individuale. Martorul își păstrează eșantionarea originală. Progressive își păstrează programarea etapelor pe dev și replay-ul nativ de curriculum. Ambele folosesc seed 81091, 394.030 de parametri ai traducătorului, aceeași funcție obiectivă și același runtime nativ înghețat.

Rularea verifică mai întâi măsurătorile de restaurare de la 512, apoi avansează în blocuri pereche până la 640, 768, 896 și 1024. Fiecare braț primește cel mult 512 actualizări noi. Verificarea suplimentară la jumătatea unui bloc permite trecerea de stadiu conform regulii progressive existente. La o regresie de cel puțin două cazuri față de un rezultat dev anterior, pe o competență urmărită, perechea se oprește la ultimul pas comun. Perechea se oprește și după două evaluări comune consecutive în care niciun braț nu își îmbunătățește candidatul dev. Valorile nefinite și eșecul restaurării blochează experimentul. Valoarea unui singur caz trebuie interpretată în contextul setului dev mic.

Selecția preferă numărul de traduceri exacte în ambele direcții, cu departajare după discriminarea ancorată, comportamentul HRL, comunicarea completă și traducerea atomică. Un checkpoint cu regresie substanțială ori cu mai multe evaluri de angajament nesusținut decât la restaurare rămâne pentru diagnostic. Curbele compară aceiași pași. Candidații selectați individual pe dev pot proveni de la pași diferiți, lucru înregistrat în raport.

## Evaluarea finală

Modul final citește perechea selectată pe dev și rulează examenul istoric de 74 de cazuri și examenul sintetic R3 sigilat de 86 de cazuri. Rulează cele cinci condiții R6 și evaluează corecțiile, degradările și semnalele efective. Include retenția nativă aplicabilă, cu P6 documentat separat. Examenul uman independent este indisponibil. Niciunul dintre părinții selectați nu are un JSONL uman sigilat înainte de antrenament. Verdictul final rămâne de cercetare.

La livrare sunt disponibile codul, inventarul istoric și verificările de contract. Antrenamentul, checkpointurile de extensie, curbele noi, examenele și retenția sunt produse când proprietarul rulează comenzile. Nu există un rezultat de convergență sau de promovare măsurat pentru extensie.
