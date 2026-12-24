# Auditul de pornire NEXUS-092R1

Punctul comun de pornire este NEXUS-092 B la pasul 2048, cu SHA-256 21478e5f42963679d1e4c6473f8a983e5cd0e81dbad92e90d185417bfd2996e2. Selecția provine din dezvoltare. R1 încarcă strict starea aceluiași Learner 081/R9 și starea AdamW. HRL/Frontier, Academy, bindingul nativ tipizat, verificarea, recuperarea și memoria istorică rămân cele din traseul validat.

| Metrică verificată în artefactele 092 | Rezultat |
|---|---:|
| Examen 091R4, interpretări exacte înainte și după 092 | 81/126 → 101/126 |
| Examen 091R4, obiective exacte | 62/62 → 53/62 |
| Declarații pe noul examen, B | 0/24 |
| Tranziții pe noul examen, tipul operației / semantică exactă, B | 22/24 / 10/24 |
| Ambele seturi de argumente exacte / compoziție exactă, B | 8/24 / 0/24 |
| Compoziții extinse și obiective exacte, B | 0/24 și 0/48 |
| Acces Frontier | 11/11 |
| Exemple pe braț în 2048 de pași | 4096 |
| Tokeni-țintă la 2048, A / B / C | 87.106 / 111.001 / 111.001 |

Schedulerul 092 condiționa trecerea de la nivelul 4 de minimum 65% compoziții extinse exacte pe dezvoltare, la două evaluări consecutive. B a intrat la nivelul 4 în pasul 385. Ultima evaluare a rămas la 0/12 secvențe exacte, inclusiv cu prefixul corect furnizat, și 12/12 opriri premature. Ultimele 1.664 de actualizări au selectat un exemplu de nivel 4 și un exemplu de replay per actualizare. B și C nu au primit exercițiile dedicate nivelurilor 5 și 6. Replay-ul includea lecții originale cu obiective.

Examenul 092 a schimbat concomitent inventarul lexical și formulările declarațiilor. În B, tipul INIT a fost corect doar o dată în cele 24 de declarații la decodarea cu prefix furnizat. Rezultatul susține o problemă de discriminare a operației pentru acea distribuție. Auditul 092 a demonstrat reprezentabilitatea și execuția țintei corecte prin Frontier. Efectele lexicului, gramaticii și pointerului rămân de separat. R1 pregătește diagnosticul declaration-factorial.json, cu aceleași cantități, variații controlate de lexic și formulare și decodare cu și fără prefix. Probele rămân în afara antrenamentului și selecției.

Corpul verificat are 2.014 lecții originale și 1.653 recombinări 092. Faza de pregătire reconstruiește numărul de exemple și de tokeni sursă și țintă pe competență din sămânța, selecția deterministă și programul vechi salvate. Totalurile sunt confruntate cu numărătorile istorice înainte de optimizare. Alocarea principală pe lecție este exclusivă. O lecție compusă cu obiectiv intră la obiective, iar etichetele de contrast se contabilizează separat.

## Mecanismul R1

- În fiecare fereastră de 128 de actualizări, B și C pornesc de la 40% deficiențe, 25% replay, 25% compoziție și 10% obiective și conversație. Există cel puțin un exemplu din fiecare familie verificată.
- A trage din distribuția amestecată, condiționată doar de numărul de tokeni-țintă al perechii B/C. Diferențele rămase în tokenii-sursă sunt raportate. Comparația A–B măsoară adaptarea și replay-ul împreună. B–C păstrează exact perechile și adaugă doar pierderea pointerului pentru aparițiile independente.
- Pe dezvoltare sunt urmărite operațiile, argumentele, obiectivele, redarea inversă și terminarea. Când retenția scade, crește replay-ul în limitele ferestrei. La stagnare persistentă se salvează confuziile, diferența dintre cele două moduri de decodare, expunerea și un diagnostic al gradientului pentru un obiectiv și o compoziție.
- Noua partiție rece are familii comparabile cu 092 și probe delimitate pe factori. Vechile examene se rulează doar după selecție, ca regresii. Cazurile conversaționale noi includ reluarea jurnalului. Verificarea și autorizarea răspunsului rămân la Frontier.

R1 este pregătit pentru rularea proprietarului. Cifrele de mai sus sunt ale pilotului 092. Pragurile R1, efectul diferențial al supravegherii și păstrarea competențelor rămân de măsurat.
