# NEXUS-167R8 owner run guide

**Stage C — structuri ierarhice compuse peste runtime-ul Stage P înghețat
(R7), cu comparație cauzală cu vs fără competențele Stage P și retenția
tuturor competențelor anterioare.**

## Ce face

- **Arm A `with_stage_p`**: încarcă read-only lanțul înghețat R7 → R6 → R5
  (runtime de fraze Stage P cu memoria de cuvinte Stage W și asocierile de
  litere Stage L). Rezolvă frunzele de frază, compune **structuri ierarhice
  noi din fraze cunoscute**, rezolvă **legături între fraze** (`bind` către
  poziția unui cuvânt din altă frunză), discriminează **ordinea și structura
  ierarhică**, reconstruiește structuri parțiale din candidați și face
  **verify/reparare selectivă** (typo de cuvânt, frunză de frază coruptă,
  bind greșit), cu abținere la ambiguu/incorectabil/necunoscut.
- **Arm B `without_stage_p`**: același `StructureConceptRuntime`, dar doar
  memorie pe string brut de structură (hash sărat); învață doar structurile
  predate exact, fără compoziție/bind/parțial/reparație. Stream identic.
- **Examene C1–C6** (`exams167r8.py`, inputuri publice separate de gold):
  C1 recall + unseen; C2 compoziție structuri noi + variante de majuscule;
  C3 ordine/ierarhie; C4 binding între fraze; C5 reconstrucție parțială
  (slot de cuvânt / frunză lipsă); C6 verify/repair selectiv (valid, typo,
  leaf repair cu component id, bind repair cu bind id, abstinență).
- **Sensul structurii**: arbore ordonat explicit —
  `["phrase",[concepte...]]`, `["group",[...]]`, `["bind",concept]`.
  Fără gramatică/parser hardcodat, fără strat semantic (semantica rămâne un
  strat viitor separat, măsurat independent); fără text brut de întrebare.
- **Praguri Stage C** (`STAGE_C_FLOORS`): C1 recall `0.99`, unseen `0.95`,
  C2 compoziție `0.95` + câștig `>=0.50`, C2 variante `0.95` + câștig
  `>=0.50`, C3 ordine `0.90` + câștig `>=0.50`, C4 binding `0.95` + câștig
  `>=0.50`, C5 reconstruct/abstention `0.90`, C6 valid/typo/leaf/bind repair
  `0.90`, abstention `0.90`; false-accept `<=0.05`.
- **Ablații cauzale**: `phrase_memory_only` (doar jurnalul brut de fraze
  predate → scade C2 variante și C5 reconstruct cu `>=0.50`),
  `no_word_repair` (scade C6 typo repair cu `>=0.50`),
  `no_uppercase_associations` (scade C2 variante cu `>=0.50`).
- **Retenția tuturor competențelor anterioare**: runtime-urile Stage L, W, P
  sunt **reexecutate read-only** pe examenele publice originale și comparate
  bit-identic cu predicțiile cold-reload stocate; toate artefactele înghețate
  verificate SHA-256 înainte/după.
- **Cold reload** ambele brațe fără gold; conflict probe fail-closed;
  integritate/lineage/core/access 11/11/retention; fără antrenament/encoder
  neural/adaptor extern/LLM; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R8\run.py --license-ack --out .\NEXUS-167R8\runs\stage-c-structures-v1
```

Dacă folderul există, folosește `stage-c-structures-v2`. După rulare trimite
`NEXUS-167R8\runs\stage-c-structures-v1\REPORT.md`.
