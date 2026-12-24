# NEXUS-083R2-ACADEMY-R1 · Raportul pilotului

**Antrenamentul intensiv rămâne blocat.** Ambele brațe au terminat 192 de actualizări și au pierdut competențe pe toate cele șase lecții istorice. Niciunul dintre cele patru checkpointuri evaluate per braț nu a trecut retenția. Raportul pilotului are verdictul HOLD_AFTER_PILOT și niciun checkpoint selectat.

## Ce a regresat în fiecare braț

Tabelul arată scăderea față de R13 la actualizarea 192, în puncte procentuale. Pragul de retenție a permis cel mult 5 puncte procentuale pierdere per metrică. Toate valorile din tabel încalcă pragul.

| Competență istorică | Control, relații F1 | Control, coreferință F1 | Experimental, relații F1 | Experimental, coreferință F1 |
|---|---:|---:|---:|---:|
| L1 · SVO și posesie | −7,22 | −6,93 | −7,69 | −5,12 |
| L2 · Pasiv și entități multiple | −10,42 | −10,19 | −10,67 | −7,13 |
| L3 · Cuantificatori, fracții și timp | −11,02 | −30,62 | −11,05 | −28,75 |
| L4 · Negație și condiționale | −12,17 | −48,68 | −12,69 | −53,56 |
| L5 · Coreferință între propoziții | −12,12 | −44,17 | −11,09 | −43,06 |
| L6 · Contradicții și competențe epistemice | −8,48 | −44,39 | −7,09 | −39,28 |

Precizia etichetelor la nivel de token a scăzut, dar a rămas în toleranță în toate lecțiile la pasul 192. Primele probe, la pasul 48, înregistrau deja 10 din 18 criterii slabe în fiecare braț: toate cele șase scoruri relaționale și coreferința în L3–L6. La pasul 192 au eșuat 12 din 18 criterii în ambele brațe. Experimentalul a păstrat ceva mai multă coreferință în cinci lecții, dar a pierdut mai mult la L4. Aceste măsurători privesc Academy. Retenția comportamentală completă a nucleului nativ rămâne distinctă de acest pilot.

## Ce au adus actualizările

Ambele brațe au văzut 106.282 tokeni și 3.151 exemple distincte, pornind de la aceeași stare Academy. Corpusul natural de studiu conține 1.171.463 tokeni și 27.075 forme lexicale unice, conform manifestului local. Scorul dev compozit a crescut de la 0,07385 la 0,14602 pentru control și 0,13895 pentru experimental. Experimentalul a atins 0,14072 la pasul 144. Niciunul dintre aceste scoruri nu a venit de la un checkpoint care respectă retenția.

- **Obiectivul în formulări noi.** Destinația a crescut de la 0/192 la 6/192 în fiecare braț, iar sursa a scăzut de la 14/192 la 6/192 în control și la 3/192 în experimental. Este un diagnostic cu număr de roluri cunoscut de evaluator.
- **Contraste în aceeași formulare.** La final, contextualul a avut 1/64 în control și 0/64 în experimental. Martorul lexical ordonat a rămas la 21/64 pentru ambele.
- **Incertitudinea.** Sonda epistemică a greșit toate cele 12 cazuri care cereau abținere în fiecare braț, față de 9/12 la bază. Acestea sunt erori ale sondei pe structura de studiu a corectării, fără o măsurătoare nouă de execuție autonomă.
- **Textul natural.** Diagnosticul cloze pe găleți lexicale a rămas la 0/437 la fiecare checkpoint, inclusiv la bază. Expunerea la corpus este confirmată. Învățarea lexicală utilă rămâne de demonstrat.
- **Feedback.** Referințele au fost confirmate de Frontier în 84/84 configurații tipizate, cu 244 apeluri de controler și 160 pași. Experimentalul a corectat local 196/934 tipuri de token când a reinjectat rolul verificat. Câștigul local nu a produs avantaj contextual, păstrarea coreferenței sau abținere pe setul dev.

## Ce trebuie corectat înainte de antrenamentul intensiv

1. **Stabilizarea competențelor istorice.** Ambele brațe pierd masiv aceleași aptitudini, deci feedbackul experimental singur nu explică degradarea. Reluați de la R13, cu un pilot mai scurt și rată de învățare redusă. Acordați replay-ului prioritate pe coreferința L3–L6 și păstrați distilarea explicită pe atașările pozitive, tipurile rare și propoziții. Introduceți verificări înainte de pasul 48, păstrați ultimul checkpoint în toleranță și opriți când regresia se repetă. Trebuie verificate separat ponderea replay-ului, actualizarea parametrilor partajați și etichetele de relație NONE pe perechi neadnotate. Codul actual pune obiectivele noi și istorice pe același encoder, fără ca rezultatul pilotului să izoleze contribuția fiecăruia.
2. **Validarea obiectivului de învățare lexicală.** Verificați pierderea și rangul găleții corecte pe un mic subset ținut deoparte, față de un martor de frecvență, înainte de a crește volumul sau ponderea cloze. Dacă obiectivul nu produce semnal util, limitați gradientul lui asupra encoderului până când cauza este identificată.
3. **Separarea progresului real de scorul compozit.** Cereți îmbunătățiri distincte pentru sursă, destinație, contraste cu aceeași formulare și abținere pe informații incomplete. Verificați transferul corecției pe un context nou, fără reinjecția etichetei în timpul evaluării. Un scor compozit crescut și corecții locale nu justifică un antrenament mai lung cât timp ambele brațe pierd relații și coreferință.

Arhiva păstrează sursa celor două versiuni, verificările de integritate, manifestul corpusului pregătit și fișierele pilotului, inclusiv cele 12 checkpointuri intermediare. Corpusul descărcat și checkpointurile istorice rămân la locațiile identificate în manifeste. Nu au fost pornite rulări suplimentare.
