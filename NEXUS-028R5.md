# NEXUS-028R5 — Decodare tipizată pentru candidatul existent

Stare `IMPLEMENTED_NOT_RUN`. Revizia urmărește două defecțiuni din diagnosticul 028R4. În patru din cinci cereri cantitative, traducătorul a copiat cuvinte în câmpuri pentru numere. În cazul operandului lipsă, răspunsul explicit `value:` fără un plan în așteptare a ajuns la interpreta­rea ca termen de cercetare.

## Rulare

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r5.py --device cuda --exam
```

Comanda relansează cele cinci perechi și cazurile de control din 028R4. Pentru consola în engleză, omite `--exam`. `--retention` adaugă reluarea competențelor istorice. Examenul aici este o probă de regresie după diagnostic, iar promovarea necesită un examen independent nou.

## Schimbări

- Simbolul de deschidere a planului rămâne alegerea traducătorului. După deschidere, decodorul limitează câmpurile numerice la numere copiate din intrare și păstrează gramatica planurilor de cantități, clase și rute. Restricția se aplică la tokenul curent și nu alege operația, unitatea sau relația corectă în locul modelului. Urma `interventions` consemnează tokenul preferat de model și tokenul ales în interiorul contractului. Se păstrează verificarea dimensiunilor înainte de execuția nativă.
- Un `value:` fără operand în așteptare întoarce o cerere de clarificare. Dovezile tipizate și HRL continuă pe ruta nativă independentă a 028R3.
- Părinte de interfață, `translator.pt` din 028R3, rularea `1797515583584891200`, SHA-256 `8bb9fcf07bd18268cbd4847e0fa939f224267eac0e3e98fede1d041bc5498fee`. Zero actualizări de ponderi, zero reantrenare. Nucleul IR3, jurnalele 027R3 și encoderul Academy se restaurează prin căile existente.
- Rulările se scriu în `runs/NEXUS-028R5-TYPED-DECODER/<run_id>/`. Se păstrează verificările de identitate ale dependențelor efectiv încărcate și se verifică tensorii ținuți înghețați. Conform deciziei proprietarului, consola și proba de regresie nu mai recitesc pentru SHA întreaga arhivă `runs` la pornire și la final. Raportul măsoară explicit timpul de încărcare.

O scădere a planurilor invalide indică efectul contractului. O îmbunătățire a înțelegerii cere și planuri corecte, nu doar planuri executabile. Verifică separat operația, perechile valoare–unitate, capacitatea de a lega rolurile și verbalizarea rezultatului. Erorile rămase vor arăta ce exemple lipsesc din curriculum.
