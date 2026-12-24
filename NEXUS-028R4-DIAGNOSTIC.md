# NEXUS-028R4 — Diagnostic diferențial offline

Stare `PREPARED_NOT_RUN`. Acest pas folosește candidatul 028R3 existent pentru a localiza eșecul înainte de o nouă antrenare. Examenul, citirea lui și raportul sunt artefacte noi. Implementările livrate, curriculumul anterior, checkpointul și HRL rămân intacte.

## Comandă

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r4_diagnostic.py --device cuda
```

Implicit se folosește checkpointul 028R3 din rularea `1797515583584891200`, SHA-256 `8bb9fcf07bd18268cbd4847e0fa939f224267eac0e3e98fede1d041bc5498fee`. Scriptul apelează evaluatorul existent, care autentifică checkpointul și rulează offline cu ponderile înghețate. Nu are loc antrenarea. Comanda include retenția și verificările de integritate ale 028R3. În rularea precedentă, verificările discurilor au durat împreună aproximativ nouă minute.

## Cazuri și interpretare

Cele cinci perechi `P01`–`P05` pun aceleași probleme sub două intrări izolate, o cerere în engleză și un plan tipizat transmis direct. Se verifică valoarea, unitatea și baza rezultatului nativ, apoi propoziția în engleză. Perechile acoperă viteza din kilometri și minute, distanța la viteză constantă, durata în minute, conversia metrilor la kilometri și compunerea a două segmente. Examenul mai verifică roluri, premise inversate, un operand completat ulterior și un control de recuperare în care intrarea lingvistică depășește deliberat limita modelului.

- `typed_control_failed` indică unde trebuie investigată mai întâi calea nativă, inclusiv domeniul contractului și conversia.
- `english_plan_mismatch` indică faptul că planul furnizat independent a produs răspunsul corect, iar planul propus din engleză a diferit. Raportul acceptă permutarea argumentelor la adunare și înmulțire. Alte forme echivalente pot necesita inspecție manuală.
- `native_result_after_translation_failed` indică faptul că planul propus corespundea oracolului, iar rezultatul nativ a diferit în ruta lingvistică.
- `reverse_english_failed` indică un rezultat nativ corect pe care decoderul nu l-a redat conform referinței. Raportul păstrează și scorul invers atunci când prima problemă a perechii a apărut mai devreme.

Fișierul de examen este ținut în afara antrenării și nu conține întrebările din sesiunea cu trenuri. Controlul de recuperare este o intervenție deliberată, raportată ca atare. Numărul mic de cazuri îl face potrivit pentru diagnostic, iar promovarea cere un examen independent mai larg. Rularea scrie fișierul detaliat `exam.jsonl` în directorul ei unic 028R3 și un rezumat separat în `runs/NEXUS-028R4-DIFFERENTIAL-DIAGNOSTIC/<run_id>/summary.json`.

## Achiziția de pe internet

În codul curent, consola 028R3 poate activa 027R3 pentru descoperire în furnizori publici, compararea dovezilor, jurnalizarea provenienței și învățarea unor asocieri lexicale. Ruta formală 015 poate dobândi definiții executabile și prerechizite din sursele publice autorizate. Aceste mecanisme păstrează urme distincte pentru sursă, ipoteză și consecință nativă. Disponibilitatea lor a fost verificată în sursă pentru acest diagnostic. Acuratețea și disponibilitatea online cer o probă live separată.

Optimizatorul traducătorului 028R3 citește curriculumul și replay-ul definite pentru antrenare. Descoperirea online din consolă scrie în jurnalele sesiunii și folosește modelele înghețate. O viitoare buclă de autoînvățare lingvistică ar trebui să propună exemple din surse reale, să păstreze sursa și contextul, să verifice planul prin consecințe native și să trimită numai exemplele acceptate către un candidat nou. Dev-ul și examenul rămân independente de corpusul dobândit. Diagnosticul de față nu schimbă achiziția online și nu o activează.
