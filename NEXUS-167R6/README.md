# NEXUS-167R6 owner run guide

**Stage W — cuvinte/concepte peste baza Stage L validată (R5R4), cu comparația
obligatorie TRIL cu vs fără memoria/competențele Stage L, în condiții
echivalente.**

## Ce face

- **Arm A `with_stage_l`**: folosește read-only asocierile formă→literă
  învățate în Stage L (`NEXUS-167R5R4/.../letter-associations.json`),
  `PositionBinder` și verificarea/repararea pe secvențe de concepte; formele
  de cuvânt devin secvențe ordonate de concepte de litere. Variantele de
  majuscule/minuscule trec prin asocierile învățate în Stage L (nu prin
  `lower()` hardcodat); reparația unică la o substituție e acceptată, iar
  cazurile ambigue/insuficiente abțin.
- **Arm B `without_stage_l`**: același algoritm `WordConceptMemory`, dar doar
  identitate pe string brut (hash sărat); fără concepte de litere, fără
  poziționare, fără reparație ortografică. Primește exact aceleași cuvinte,
  concepte, ordine de expunere și evaluare.
- **Examene W1–W4** (`exams167r6.py`, inputuri publice separate de gold):
  - W1 recall exact + abținere pe forme necunoscute/insuficiente + conflict
    probe fail-closed pentru ambele brațe;
  - W2 transfer pe variante de suprafață (majuscule/capitalize/alternating)
    nepredate niciodată;
  - W3 reparație unică la o substituție + abținere pe ambiguu/insuficient/
    non-litere;
  - W4 curbă de eficiență a învățării: 4 variante/cuvânt, același stream pentru
    ambele brațe; exposures-to-criterion și acuratețe la buget fix
    (1 expunere/cuvânt).
- **Praguri Stage W** (`STAGE_W_FLOORS`): W1 recall `0.99`, unseen abstention
  `0.95`, W2 transfer `0.95`, câștig W2 vs fără Stage L `>=0.50`, W3 repair
  `0.90`, W3 abstention `0.90`, W4 query `0.95`, W4 fixed-budget `0.95`,
  câștig W4 la buget fix `>=0.50`, raport reducere expuneri `>=2.0`;
  false-accept `<=0.05`. Ablații cauzale: scoaterea asocierilor uppercase
  trebuie să scadă W2 cu `>=0.50`; dezactivarea reparației trebuie să scadă
  W3 repair cu `>=0.50`.
- **Cold reload** în proces copil pentru ambele brațe: doar inputuri publice +
  jurnale (+ asocieri Stage L pentru brațul with), fără gold; predicții și
  metrici identice.
- Concepte = ID-uri opace unice predate doar prin expunere; fără text brut de
  întrebare în artefacte; fără adaptor extern/encoder neural/antrenament/LLM;
  fără Stage P/C; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R6\run.py --license-ack --out .\NEXUS-167R6\runs\stage-w-words-v1
```

Dacă folderul există, folosește `stage-w-words-v2`. După rulare trimite
`NEXUS-167R6\runs\stage-w-words-v1\REPORT.md`.
