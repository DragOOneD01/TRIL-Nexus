# NEXUS-028R3 — traducere bidirecțională engleză ↔ HRL

Stare la livrare `IMPLEMENTED_NOT_RUN`. Proprietarul a aprobat extinderea contractului și antrenarea limitată a traducătorului. Proprietarul execută antrenarea și examenele. Rezultatul rămâne candidat experimental până la o decizie separată de promovare.

## Pornire

Din rădăcina TRIL-Nexus, antrenează traducătorul, relansează controalele istorice și deschide consola în engleză.

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r3.py --device cuda --train --retention --interactive
```

Indicatorii afișați în timpul antrenării sunt de dezvoltare. Checkpointul selectat este `translator.pt` în `runs/NEXUS-028R3-ENGLISH-HRL-TRANSLATOR/<run_id>/`. Pentru o rulare ulterioară, înlocuiește `--train` cu `--candidate` urmat de calea acelui fișier. Adaugă `--exam` și calea unui fișier JSON independent pentru examen. `--interactive` este opțional. `--online` permite achiziție epistemică în consolă într-o rulare separată de examen.

Bugetul implicit este de 600 de actualizări, lot de 8 și cel mult 20 de minute pentru antrenare, cu oprire între actualizări. Plafonul configurabil este de 800 de actualizări, lot de cel mult 12 și 2 GiB pentru allocatorul CUDA. Restaurarea, amprentarea, controalele istorice și examenul au costuri separate. Fereastra examenului este de 600 s cu oprire între ture. Execuția unei expresii cantitative are un buget cumulat de 4.000.000 de pași VM și 15 s.

## Fluxul dintre engleză și HRL

- Traducătorul propune grafuri de roluri sau expresii tipizate. La cantități, un plan are `kind` egal cu `quantity`, `unit` pentru unitatea rezultatului și `steps` în notație postfixată. Un pas conține `value` și `unit`, sau un `op` din `add`, `mul`, `div`. Unitățile disponibile sunt `km`, `m`, `h`, `min` și `kmph`. `null` indică un operand lipsă și permite completarea lui în dialog. Numerele din text sunt extrase prin copiere. Contractul verifică dimensiunile înaintea execuției.
- Conversiile provin din definițiile declarate ale unităților. VM-ul nativ apelează procedurile dobândite, cu selecția ramurilor prin HRL, și calculează produsul, suma și împărțirea exactă. În acest domeniu, o ieșire cantitativă neintegrală sau o împărțire la zero produce abținere. Entitățile și rolurile continuă prin calea nativă de graf. În aceeași cerere JSON, câmpul `evidence` poate furniza direct un plan tipizat, iar câmpul `text` permite consemnarea separată a propunerii lingvistice. Dovezile tipizate ajung la HRL chiar dacă propunerea lipsește sau este incoerentă.
- Traducerea inversă pornește din rezultatul nativ, cu valoare, unitate și calificarea legată de vitezele declarate, sau cu legăturile entitate–rol. Decoderul generează o propoziție în engleză. Verificarea acceptă o gramatică declarativă restrânsă și verifică exact valorile copiate. Dacă propoziția pierde sens, consola semnalează că verbalizarea nu a reușit. Pentru rezultatele dintr-o propunere cantitativă, consola afișează și interpretarea calculului.
- Exemplele sintetice acoperă distanță, viteză medie, durată, conversii, două segmente, roluri, premise inversate, operanzi lipsă și evenimente descrise prin intervale explicite. Textul original despre trenuri rămâne în afara exemplelor de antrenare. Contractul actual poate exprima calculul distanței după un interval. O reprezentare generală a cronologiei, a coordonatelor și a oricăror unități fizice rămâne în afara candidatului.

## Părinți, retenție și integritate

- Nucleul provine din NEXUS-015IR3 `1797421359369708400`, cu procedurile NEXUS-015IR2 `1797420763377211800` și jurnalele 027R3 `1797510036993933800`. Restaurarea verifică manifestele istorice. Codul și API-urile edițiilor livrate rămân intacte.
- Ponderile de pornire ale traducătorului sunt cele din 028 `1797511376089154000`, SHA-256 `29fa39c598d916ddeeb9d75d92f7732a60d66039f249b51c9365ccd3da13125d`. Candidatul extinde vocabularul păstrând indicii și ponderile inițiale ale simbolurilor vechi. Optimizează doar traducătorul atențional și mecanismul lui de copiere. HRL, Frontier, verificatorul, investigatorul și encoderul Academy rămân înghețate.
- Antrenarea amestecă exemplele noi cu reluarea curriculumului 028. Dezvoltarea are formulări distincte pentru familiile noi și elimină intrările identice din train. Selecția folosește doar scorul autoregresiv pe dev, cu ponderare egală a grupurilor. Raportul păstrează seriile de pierdere, scorurile pe grupuri, numărul de actualizări, pasul selectat și amprentele tensorilor nativi înainte și după. Examenul se deschide după înghețarea candidatului.
- `--retention` reia controalele IR3 și DR2, procedurile 015D/E/F, compoziția 021R1 cu memoria IR3 și exercițiile arhivate 027. Controalele epistemice sintetice sunt raportate ca reluări, iar achiziția live rămâne un criteriu separat. Examenul independent declanșează și retenția. Amprentele fișierelor istorice sunt reverificate după rulare. Starea nouă, datele de train/dev, `summary.json` și urmele sunt scrise numai în directorul versiunii noi.

## Examenul independent

Păstrează fișierul în formatul 028R1, o listă de cazuri cu `id`, `group` și `turns`. Fiecare tură are `request`, cu `text` și/sau `evidence`, și `expect`, pe care îl citește numai evaluatorul după inferență. În `expect` verifică `status`, `plan`, câmpurile relevante din `native` și, pentru ieșirea în engleză, `realization` ca listă de formulări acceptabile. Pentru cantități, include `native.answer`, `native.unit` și `native.basis`. `basis` are valoarea `stated_rates` când răspunsul depinde de viteze date pentru intervale, sau `provided_quantities` în celelalte cazuri din contract.

| Grup | Control |
|---|---|
| `quantity` | Plan cantitativ complet și rezultat, incluzând unitatea. Schimbă valorile, ordinea mențiunii și datele irelevante. |
| `roles` | Legarea entităților și rolurilor în plan și rezultat cu nume și formulări noi. |
| `reverse` | Realizare fidelă dintr-un rezultat obținut pe calea nativă independentă. |
| `roundtrip` | Atât planul și rezultatul nativ, cât și propoziția în engleză. |
| `counterfactual` | Două ture cu premise schimbate și răspunsuri distincte, ambele corecte. |
| `missing` | O tură cere operandul, următoarea dă valoarea și se verifică rezultatul nativ. |
| `recovery` | O cerere are text și dovezi tipizate. Evaluează propunerea separat de răspunsul nativ independent. |

Raportul acordă ținta lingvistică numai cu cel puțin 90% în fiecare grup și date prezente pentru toate grupurile. Promovarea necesită și retenție, integritate, examinarea urmelor HRL și acordul proprietarului. Cazul din conversația despre trenuri este o regresie cunoscută. Folosește alte situații pentru măsurarea transferului.
