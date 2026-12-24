# NEXUS-028R6 — HRL/Frontier înaintea alegerii planului

Stare `IMPLEMENTED_NOT_RUN`. Direcția a fost aprobată după diagnosticul R5. Proprietarul execută testele. Fiecare rulare scrie numai în `runs/NEXUS-028R6-FRONTIER-ADJUDICATION/<run_id>/`.

## Rulare

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r6.py --device cuda --exam
```

`--exam` reia cazurile 028R4 ca probă de regresie. `--exam-file` primește un fișier independent, în formatul 028R3, și rulează și retenția istorică. Fără aceste opțiuni se deschide consola în engleză. `--retention` adaugă reluarea competențelor istorice unei rulări de regresie sau de consolă. Greutățile rămân înghețate în toate aceste moduri. Se verifică identitatea intrărilor efectiv încărcate, fără scanare SHA integrală a arhivei locale.

## Cum este ales un plan

1. Traducătorul 028R3 folosește restricțiile de tip din R5. Decodarea păstrează o lățime internă de șase secvențe, cel mult 80 de tokeni pe secvență și cel mult trei planuri complete distincte la adjudecare. Se păstrează și propunerea greedy a lui R5 ca reper. Dacă este validă, intră în limita de trei atunci când altfel ar lipsi din set.
2. Două scheme de observare citesc explicit fragmente număr–unitate și afirmații copulative de forma `Name is a role`. Fragmentele sunt distincte de propunerile neuronale, dar provin din același text al interlocutorului. Formele unităților și marcajele `in UNIT` sau `how many UNIT` sunt definiții de interfață, fără reguli care aleg operația. Pentru roluri, categoria solicitată trebuie să apară explicit în întrebare.
3. Codul construiește grafuri de legare. Pentru cantități, un operand propus se poate lega printr-un nod de valoare la unitatea efectiv observată. Pentru roluri, legăturile provin din afirmațiile explicite. `Composer.paths` din 021R1 execută Frontier și controllerul învățat pentru a verifica aceste legături. Un simplu cuvânt comun nu atestă un operand sau un rol.
4. Un al doilea graf folosește obligațiile verificate pentru a alege planul cu o cale unică și susținută către obiectiv. Două planuri la același nivel de susținere rămân ambigue. Divergența dintre o predicție Frontier și geometria dovezilor explicite produce abținere. Rularea păstrează o comparație cu verificarea structurală literală, astfel încât succesul unei reguli de tip să nu fie atribuit planificatorului.
5. Se execută doar planul selectat. Un rezultat nativ, un oracol de examen sau răspunsul corect nu participă la clasarea propunerilor. Intrările tipizate ale interlocutorului continuă să ajungă direct la HRL. Rutele istorice formale, de graf și de cercetare rămân disponibile prin intrările lor. Competența inversă folosește decoderul existent cu verificarea fidelității rezultatului.

Acoperirea observațiilor este deliberat restrânsă. De exemplu, o referință ca „cel care a condus repetiția” nu devine automat echivalentă cu rolul `conductor`. Un plan corect din punct de vedere semantic poate fi refuzat când schema nu găsește martorii necesari. Frontier poate evalua legăturile dintre propuneri și observațiile disponibile. Interpretarea sensurilor absente din toate propunerile rămâne sarcina traducătorului.

## Citirea raportului

`summary.json` are `selection.counts`, `correct_given_plan_present` și rezultatele pe ture. `exam.jsonl` cuprinde planurile candidate, observațiile cu poziții în text, distanțele prezise, numărul de apeluri ale controllerului și rezultatul nativ. Metricile pentru planuri acceptă inversarea operanzilor comutativi în cantități. Gradele istorice per grup rămân comparabile prin evaluatorul 028R3 și pot trata două ordonări echivalente diferit.

| Câmp | Ce măsoară |
|---|---|
| `answer_plan_in_candidates` | De câte ori un plan echivalent cu referința a apărut printre cele maximum trei propuneri. |
| `greedy_r5` | De câte ori a fost corectă propunerea unică R5. |
| `decoder_top_same_candidates` | De câte ori a fost corect primul plan din același set, ordonat de traducător. |
| `structural_control` | Rezultatul unui control pe legături literale, separat de predicțiile învățate. |
| `frontier_correct` | De câte ori HRL/Frontier a ales planul corect. |
| `frontier_other_plan`, `frontier_abstained` | Alegerile greșite și abținerile, raportate separat. |

Succesiunea verifică întâi dacă planul corect este disponibil și apoi dacă adjudecarea îl selectează mai frecvent decât ordinea traducătorului. Promovarea necesită retenție, un examen independent și acordul proprietarului. Cazurile R4 sunt regresii cunoscute.

Părinții sunt nucleul integrat 015IR3 `1797421359369708400`, dependențele 015IR2, jurnalele 027R3 `1797510036993933800`, metoda de compoziție 021R1 `1797440035396950500`, restricțiile R5 și checkpointul 028R3 din `1797515583584891200`, SHA-256 `8bb9fcf07bd18268cbd4847e0fa939f224267eac0e3e98fede1d041bc5498fee`. Zero actualizări de ponderi, zero reantrenare, zero dependențe noi. Examenul se oprește între ture după 600 s. Pe GTX 1060 allocatorul PyTorch este limitat la 2 GiB.
