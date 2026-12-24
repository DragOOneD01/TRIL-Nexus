# TRIL-Nexus NEXUS-080-C-R3 — raportul pilotului de învățare

## Verdict

**FAIL pentru achiziția lingvistică neuronală. PASS pe diagnosticul cognitiv cu premise tipizate.** Baseline-ul `1797714666303945100` și pilotul `1797714700931871500` au terminat fără eroare de execuție. Analiza folosește doar fișierele acestor rulări și ale probelor de retenție pornite de utilizator.

| Probă | Rezultat |
|---|---:|
| Cele 24 de probleme istorice cu premise tipizate | **24/24** |
| Aceleași întrebări, intrare brută, adaptor la inițializare | **0/24** cu legare și traseu complet |
| Legare semantică exactă și rezultat verificat, pe examenul generat determinat | **0/52** în fiecare braț |
| Răspuns numeric corect, fără credit pentru legare | 5/52 la inițializare, 3/52 în fiecare dintre cele două brațe antrenate selectate |
| Cazuri ambigue sau insuficiente care au primit o execuție fără suport | **8/8** în fiecare braț al examenului |
| Recuperare după contradicții executabile, cu feedback | **0/2** într-un lot de opt diagnostice |
| Examen uman independent și reaplicare într-un proces proaspăt a adaptorului antrenat | **NOT RUN** |

Examenul generat a inclus 60 de întrebări: 52 determinate și 8 fără rezultat autorizabil. Răspunsurile numeric corecte nu au fost interpretări semantice verificate. Brațul cu un singur pas de propunere a avut 6 răspunsuri numeric corecte, dar tot 0 legări complete. Pe setul brut istoric se raportează 0/24 pentru metrica comună, nu o afirmație despre numărul de ieșiri numerice eventual coincidente.

## Ce s-a întâmplat în antrenament

Au fost efectuate **384 de actualizări**, 192 în brațul supravegheat și 192 în cel cu contrast bazat pe consecințe, față de plafonul de 512. Ambele s-au oprit automat după trei checkpointuri fără îmbunătățire pe dezvoltarea fixă. Ambele au rămas în etapa 1. Adaptorul are 411.691 parametri; cele 39.654.660 ponderi istorice au rămas înghețate.

- Pierderea medie raportată a coborât de la aproximativ **3,266** la **0,014** în brațul supravegheat și la **0,016** în brațul cu consecințe.
- În dezvoltarea simplă a etapei 1, **cantitatea, traseul numeric și răspunsul au fost 12/12**, dar **entitatea a rămas 0/12 la fiecare măsurare**, iar legarea comună 0/12. Câmpul de atribut a ajuns la 12/12 la final; pe această etapă atributul poate fi absent, deci cifra nu demonstrează discriminarea între două atribute.
- Brațul cu consecințe a găsit **18 contraste**. Semnalul de gradient a ajuns la calea continuă de feedback în ambele brațe, cu maxime înregistrate de aproximativ 0,312 și 0,426. Nu s-au observat câștiguri în legarea sau execuția semantică comună.
- Selectorul de dezvoltare fixă a ales checkpointul de la **pasul 1** pentru ambele brațe. Cele trei checkpointuri ulterioare au stagnat la criteriul de selecție. Examenul sigilat măsoară **checkpointurile selectate**, nu rezultatul examenului pentru checkpointurile de la pasul 192. Arhiva păstrează toate cele opt checkpointuri experimentale și curbele care permit investigarea acestei diferențe.
- Brațul cu memorie și brațul fără aceeași memorie au avut aceleași scoruri. Nu s-a stabilit un avantaj al memoriei ori al feedbackului în această cohortă.

## Ce înseamnă pentru direcția următoare

**Primul blocaj observat este identificarea entității din text, chiar înainte de compoziția cu două acțiuni.** Baseline-ul tipizat de 24/24 arată că sarcinile diagnostice erau executabile când premisa ajungea în reprezentarea nativă. Scăderea pierderii nu a remediat identificarea entității pe dezvoltare.

Următoarea probă propusă este un diagnostic pereche al pointerului de entitate. Se păstrează aceeași structură și se schimbă separat numele, apoi se păstrează numele și se schimbă numai construcția propoziției. Se compară pe aceleași cazuri propoziția inițială și checkpointul târziu, cu poziția entității etichetată strict la evaluator. Asta separă transferul lexical de sensibilitatea la sintaxă și de efectul selecției checkpointului. Cauza exactă a erorii de pointer nu este încă stabilită.

Separat, **o execuție validă prin VM nu trebuie să autorizeze un enunț subdeterminat**. Cele opt execuții fără suport arată o problemă de autorizare chiar dacă executarea aritmetică funcționează. Înainte de extinderea la mai multe operații, următorul test trebuie să ceară o legare probată a referentului și să păstreze abținerea pe controalele contradictorii sau insuficiente. Nu există dovezi pentru mărirea modelului sau reluarea aceluiași antrenament mai mult timp.

## Retenție, resurse și integritate

Reluările lansate de pilot au păstrat 078 la 12/12 achiziții și 12/12 aplicări cu cheie după restart, 079 la 16/16 în fiecare grup de adresare și controale din reluare, 080-A la 64/64 compoziții și 24/24 recuperări și 080-C pilot la 6 înregistrări și 34/46 aplicări. Retenția 021R1 a obținut 32/32, 015IR3 a păstrat 640/640 predicții, iar matematica 310/312, cu zero rezultate anterior corecte pierdute. P6 a rămas nerezolvat. Hashurile ponderilor istorice și manifestul surselor au rămas intacte.

Pilotul complet a durat 683,3 secunde, inclusiv examenul și retenția. Timpul raportat pentru antrenarea celor două brațe a fost 57,0 și 63,0 secunde. Vârfurile măsurate în procesul principal au fost aproximativ 1.023 MiB RAM și 407 MiB VRAM alocați.

## Cum se citește pachetul

- `sources/` conține codul R3, documentația metodologică relevantă și modulele istorice de care depinde experimentul. Checkpointurile istorice voluminoase nu sunt copiate; identitatea lor este în manifestele rulărilor.
- `results/` păstrează cele două rapoarte R3, urmele brute sigilate, răspunsurile evaluatorului, curbele, diagnosticul de gradient și toate checkpointurile experimentale R3.
- `retention/` conține rapoartele JSON ale reluărilor 078, 080 și 080-C. `exam/` are fișierul celor 24 de probleme istorice.
- `MANIFEST_SHA256.json` permite verificarea fișierelor incluse. Arhiva este destinată analizei post-hoc, cu răspunsurile evaluatorului separate de ieșirile sigilate.
