# NEXUS-167R7 owner run guide

**Stage P — concepte de frază compuse peste memoria Stage W (R6) înghețată,
cu comparația obligatorie cu vs fără competențele Stage W, în condiții
echivalente.**

## Ce face

- **Arm A `with_stage_w`**: încarcă read-only memoria de cuvinte din
  `NEXUS-167R6/runs/stage-w-words-v1/word-journal-with-stage-l.json`
  (care reutilizează asocierile de litere Stage L + binding pozițional +
  reparație la nivel de cuvânt). Compune conceptul frazei = tuplul ordonat de
  concepte de cuvânt pentru:
  - combinații noi de cuvinte învățate (nepredate ca frază);
  - variante de majuscule/minuscule ale frazelor predate;
  - discriminare de ordine (aceleași cuvinte altă ordine vs aceeași ordine);
  - reconstrucție parțială din candidați + abținere la ambiguu/fără potrivire;
  - verify/repair: valid, typo la nivel de cuvânt reparat de memoria Stage W,
    înlocuire de cuvânt întreagă la nivel de frază, abținere la ambiguu/
    incorectabil/necunoscut.
- **Arm B `without_stage_w`**: același `PhraseConceptRuntime`, dar doar
  memorie pe string brut de frază (hash sărat); învață doar frazele predate
  exact, fără compoziție/parțial/reparație. Primește exact același stream de
  predare și evaluare.
- **Examene P1–P5** (`exams167r7.py`, inputuri publice separate de gold):
  P1 recall + unseen; P2 compoziție + variante; P3 ordine; P4 reconstrucție
  parțială; P5 verify/repair + abstinență. Frazele sunt secvențe sintetice de
  tokeni din cele 180 de cuvinte învățate; sensul frazei = tuplu ordonat de
  concepte de cuvânt; fără gramatică/parser hardcodat; fără text brut de
  întrebare.
- **Praguri Stage P** (`STAGE_P_FLOORS`): P1 recall `0.99`, unseen abstention
  `0.95`, P2 compoziție `0.95` + câștig `>=0.50`, P2 variante `0.95` + câștig
  `>=0.50`, P3 ordine `0.90` + câștig `>=0.50`, P4 reconstruct `0.90`,
  abstention `0.90`, P5 valid/typo/repair `0.90`, abstention `0.90`;
  false-accept `<=0.05`.
- **Ablații cauzale**: `no_word_repair` (P5 typo repair scade `>=0.50`);
  `no_uppercase_associations` (P2 variante scade `>=0.50`).
- **Cold reload** ambele brațe: doar inputuri publice + jurnale (+ jurnal
  Stage W + asocieri Stage L pentru with), fără gold; predicții/metrici
  identice.
- Parent Stage W/L verificat read-only (status, mastery, 180/180 acoperire
  vocabular, SHA-256 neschimbat); conflict probe fail-closed; fără Stage C,
  fără adaptor extern/encoder neural/antrenament/LLM; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R7\run.py --license-ack --out .\NEXUS-167R7\runs\stage-p-phrases-v1
```

Dacă folderul există, folosește `stage-p-phrases-v2`. După rulare trimite
`NEXUS-167R7\runs\stage-p-phrases-v1\REPORT.md`.
