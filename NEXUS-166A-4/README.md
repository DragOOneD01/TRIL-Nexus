# NEXUS-166A-4 owner run guide

**Internalizare lexicală în ConceptMemory / Factor136 + comparație 164B.**
Pornind de la 166A-3R1, asocierile învățate (`dela`, `vrin`, `dral`, `luma`,
`kora`, `bela`, `nira`, `sola`, `virel`, `fela`, `tavi`, `ruvo`) sunt mutate
din expansiunea textuală Python într-un vocabular extins al unei copii
deep-copy a modelului frozen 136R4: fiecare token nou primește embedding-ul
tokenului-țintă commitat. Encoder-ul și prototipurile `ConceptMemory` rămân
înghețate; checkpoint-ul istoric nu este modificat; **fără antrenament
gradient, fără LLM extern, fără date terțe**.

## Ce testează

- **Achiziție + explicații + conflicte** ca în 166A-3R1 (16 citiri de etapă,
  lanțuri `sola→kora→red`, `virel→sola→red`, `fela→bela→cups`,
  `tavi→nira→gets`, `ruvo→tavi→gets`; conflicte fail-closed).
- **Model internalizat**: vocabular extins cu cele 12 suprafețe; token
  embedding copiat din target; evaluare pe toate cele 38 de probe **fără
  jurnal lexical și fără înlocuire de stringuri**; suprafețele necunoscute
  (`zora`, `quen`, `flarg`) rămân fail-closed.
- **Comparații**:
  - referință jurnal extern 166A-3R1: 38/38;
  - model internalizat: 38/38, cu verificare că hărțile de checks sunt egale;
  - baseline fără internalizare: 0/35 pozitive;
  - braț diagnostic cu embedding-uri inițializate din prototipurile
    `ConceptMemory` (raportat, nu gate de promovare).
- **Verificări de internalizare**:
  - embedding copiat exact (diff 0) pentru fiecare suprafață;
  - starea ascunsă a modelului internalizat pe textul original este
    echivalentă cu modelul de bază pe textul cu suprafețele înlocuite cu
    țintele;
  - alinierea stărilor contextuale la prototipurile `ConceptMemory` (top-1,
    rank mediu) este măsurată și raportată.
- **Ablații internalizate**: se elimină pe rând fiecare suprafață din
  `model.ids` (copie); probele afectate trebuie să abțină/eșueze, restul să
  rămână corecte.
- **Leziuni prototipuri** pe modelul internalizat: `act:add`, `act:sub`,
  `obj:cup`, `attr:red`; selector `affected_changed` + `retained_ok`.
- **Cold reload**: se salvează `internalized-model.pt` + `.sha256` în folderul
  rulării, iar un proces copil îl încarcă și reevaluează cele 38 de probe.
- **Comparație 164B**: se citește doar sumarul/checkpoint-ul 164B și se scrie
  `comparison-164b.json` cu comparație de protocol/mecanism; **NU** este
  comparație directă de acuratețe (164B = extractor antrenat pe ASDiv/MAWPS
  real; 166A-4 = domeniu formal-inventory, probe autorate).
- Gate-uri: integritate 16 sidecare, checkpoint de bază neschimbat, core
  istoric neschimbat, asset-uri importate neschimbate, 11/11 native access,
  retention, HRL frozen, apeluri HRL/planner pozitive. `capability_result=PARTIAL`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-4\run.py --device cuda --out .\NEXUS-166A-4\runs\conceptmemory-internalization-v1
```

Dacă folderul există, folosește `conceptmemory-internalization-v2`. După rulare
trimite `NEXUS-166A-4\runs\conceptmemory-internalization-v1\REPORT.md`.
