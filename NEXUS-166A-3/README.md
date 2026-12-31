# NEXUS-166A-3 owner run guide

**Pasul 3: generalizare controlată în 166A — acoperirea tuturor șabloanelor,
contraste temporale/acțiune, lanțuri de explicații și conflicte, baseline-uri
fără jurnal / cu jurnal 166A-2, ablații pentru toate asocierile și leziuni ale
prototipurilor interne. Fără transformer nou, fără parser semantic nou, fără
antrenament, fără LLM extern, pe modelul frozen 136R4 + HRL/VM + memorie
lexicală.**

## Ce testează

- **Achiziție + explicații**: refolosește stream-urile 166A-2 (`zora`, `dela`,
  `vrin`, `dral`, `flarg`, `luma`) și definițiile de bază (`kora=red`,
  `bela=cups`, `nira=gets`); adaugă lanțuri:
  - `sola means kora` → `red`;
  - `virel means sola` → `red`;
  - `fela means bela` → `cups`;
  - `tavi means nira` → `gets`;
  - `ruvo means tavi` → `gets`.
  Conflicte: `kora means blue`, `nira means loses`, `tavi means receives` →
  trebuie `conflict`, jurnalul rămâne neschimbat, comportamentul vechi rămâne
  corect.
- **Toate cele 4 șabloane de întrebare**:
  - `how many ... does ... have?`
  - `how many ... does ... have left?`
  - `how many ... did ... have initially?`
  - `how many ... did ... start with?`
  pe lumea cu eveniment `add`/`sub`, deci răspunsul `current` diferă de
  `initial` (ex. 9 vs 7; 4 vs 5). Aceleași șabloane și cu lanțurile
  `virel fela`.
- **Acțiuni**: toate cele 4 șabloane canonice prin `vrin`→`gets/receives` și
  `dral`→`eats/loses`, plus `tavi`/`ruvo`; contrast `add` vs `sub` pe aceeași
  lume (13 vs 7); întrebare `initial` după acțiune (trebuie valoarea dinainte);
  acțiune pe `nora` cu întrebare pe `bella` (bella rămâne neschimbată).
- **Secvențe**: două acțiuni (`vrin` apoi `nira`, `dral` apoi `tavi`) și trei
  acțiuni (`vrin`, `dral`, `ruvo`) pe lanțuri de explicații.
- **Contrast/counterfactual**: aceeași lume cu mai mulți owner-i/atribute/
  item-uri; query-urile trebuie să selecteze corect owner-ul, atributul, item-ul.
- **Negative fail-closed**: `zora` retractat, `quen`/`flarg` necunoscute →
  `no_commitment`.
- **Baseline-uri**:
  - fără jurnal: nicio probă pozitivă nu trebuie să răspundă corect;
  - cu jurnalul 166A-2 (doar asocierile vechi): probele vechi trec, iar cele
    care folosesc aliasurile noi `sola/virel/fela/tavi/ruvo` abțin.
- **Ablații**: se elimină pe rând fiecare asociere din jurnal (4 categorii +
  8 explicații); probele afectate trebuie să eșueze/abțină, restul să rămână
  corecte.
- **Geometrie + leziuni prototipuri**: `ConceptMemory.prototypes` (22×128),
  cosinus pairwise și medii, rank; leziuni în copii în memorie pentru
  `act:add`, `act:sub`, `obj:cup`, `attr:red`; checkpoint-ul istoric neatins.
- **Cold reload** în proces copil, 11/11 native access, retention, 16 sidecare,
  core/asset-e istorice neschimbate, HRL frozen; `capability_result=PARTIAL`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-3\run.py --device cuda --out .\NEXUS-166A-3\runs\grounding-generalization-v1
```

Dacă folderul există, folosește `grounding-generalization-v2`. Nu antrenează
nimic; după rulare trimite `NEXUS-166A-3\runs\grounding-generalization-v1\REPORT.md`.
