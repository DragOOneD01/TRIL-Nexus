# NEXUS-028R7 — Traducere bidirecțională cu Frontier în timpul generării

Stare `IMPLEMENTED_NOT_RUN`. Proprietarul a aprobat integrarea și runda limitată de antrenare a traducătorului. Proprietarul execută antrenarea și examenele. Fiecare rulare scrie numai în `runs/NEXUS-028R7-BIDIRECTIONAL-FRONTIER/<run_id>/`.

## Rulare

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r7.py --device cuda --train --exam --retention
```

Comanda antrenează candidatul, reia retenția istorică și compară aceleași cazuri de regresie 028R4 cu Frontier activ și dezactivat. Pentru a conversa după evaluare, adaugă `--interactive`. Pentru a încărca un candidat ulterior, înlocuiește `--train` cu `--candidate` urmat de calea noului `translator.pt`. Pentru un examen independent folosește `--exam-file` în loc de `--exam`. Un fișier independent cu cereri copiate identic din train, dev sau regresia R4 este respins.

Bugetul implicit este de 600 de actualizări, lot de 8 și cel mult 20 de minute pentru antrenare. Limitele configurabile sunt 800 de actualizări, lot de cel mult 12 și 20 de minute. Fiecare braț de evaluare are un buget de 600 s verificat între ture. Pentru fiecare secvență se examinează cel mult șase tokeni candidați la fiecare pas, pe cel mult 80 de pași, cu cel mult 32 de decizii Frontier înregistrate. Verificarea intrărilor efectiv încărcate se păstrează. Arhiva `runs` nu este recitită integral pentru amprente. Pe CUDA, allocatorul PyTorch este limitat la 2 GiB.

## Unde intervine HRL

- **Engleză → plan nativ.** Perechile explicite valoare–unitate, atribuirile copulative și unitatea cerută sunt puse la dispoziția encoderului înainte de generare. Tokenii care copiază valori sau nume indică poziții din textul original. Când propunerile pentru următorul token diferă ca susținere, `021R1.Composer.paths` evaluează un graf al capabilităților gata să fie folosite. Astfel, legarea operanzilor, compatibilitatea dimensională și alegerea pașilor pot influența planul înainte să fie terminat. Traducătorul decide între opțiunile susținute la același nivel. Graful folosește obligații de contract, fără acces la răspunsul examenului.
- **Rezultat nativ → engleză.** Decoderul primește înregistrarea cu valoare, unitate, calificare și, după caz, legături entitate–rol. Pe măsură ce propoziția se construiește, Frontier verifică tokenii candidați care pot schimba conținutul nativ. Cuvintele și ordinea propoziției sunt generate de traducător. Un verificator limitat la câteva forme englezești acceptă doar propoziția care păstrează payloadul nativ, subiectul, unitatea și calificarea. Un răspuns fluent cu altă unitate sau alt rol este respins.
- **Ablația.** Ambele brațe folosesc aceleași observații în intrarea encoderului, aceleași ponderi, aceeași gramatică tipizată și același verificator final. Brațul dezactivat folosește ordinea decoderului la fiecare pas, fără trierea candidaților prin graful Frontier. `summary.json` raportează planurile corecte în fiecare braț, rezultatele native, verbalizarea separată din dovezi tipizate și câte ture s-au câștigat ori pierdut exclusiv în fiecare braț. `exam.jsonl` păstrează deciziile pe prefix, apelurile controllerului și traseul nativ.

Verificările de suprafață acoperă în mod deliberat **roluri explicite și cantități cu mai mulți pași**. Ele nu oferă înțelegere generală a pronumelor, sinonimelor de rol sau referințelor la evenimente. Dovezile native tipizate continuă să ajungă direct la HRL când traducerea se oprește. Selecția lexicală este învățată. Tipurile, unitățile, limitele și criteriile de verificare sunt contracte explicite. Dovezile insuficiente pot produce abținere.

## Învățare și părinți

- Părinte de execuție 015IR3 `1797421359369708400`, cu formalismul și procedurile dobândite 015IR2, HLR/Frontier, verificatorul, memoria și Academy înghețate. Jurnalele 027R3 se copiază pentru sesiunea nouă. Controllerul reutilizat provine din 021R1 `1797440035396950500` și din checkpointurile native existente.
- Punctul de plecare al traducătorului este candidatul experimental 028R3 `1797515583584891200`, SHA-256 `8bb9fcf07bd18268cbd4847e0fa939f224267eac0e3e98fede1d041bc5498fee`. R7 extinde vocabularul păstrând indicii vechi. Numai traducătorul învață. Frontier intervine în inferență, fără propagare de gradient în coloana nativă.
- Lecțiile noi contrastează întrebări diferite pe aceeași situație și aceleași cantități, de exemplu rata observată, distanța la rata nominală și timpul pentru distanța observată. Rolurile sunt inversate în perechi, iar decodorul învață și ieșirea de incertitudine. Lecțiile în sens invers folosesc înregistrări cantitative sau relaționale marcate drept **sintetice**, cu forme englezești alternative, alături de replay-ul curriculumului istoricului 028. Examenele folosesc numai rezultatele execuției reale pentru a valida traducerea inversă.
- `curriculum_train.json` și `curriculum_dev.json` sunt separați. Selecția candidatului folosește scorul autoregresiv pe dev, cu ponderare egală a grupurilor. După selecție, checkpointul se îngheață înainte de citirea examenului. `summary.json` păstrează amprentele părinților și tensorilor nativi, numărul de pași, pierderea și rezultatele pe grupuri. Promovarea cere retenție, minimum 90% pe fiecare direcție în examen independent și acordul proprietarului.
