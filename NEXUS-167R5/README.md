# NEXUS-167R5 owner run guide

**Stage L — litere/ortografie pe regulile aprobate: spațiu explicit de concepte
de litere, fără adaptor extern, fără W/P/C.**

## Ce implementează

- **`LetterConceptSpace`**: 26 prototipuri ortogonale de litere + jurnal de
  asocieri formă→concept (litere mici/mari) cu `bound/consistent/conflict`,
  fail-closed pe forme necunoscute și cold reload.
- **`PositionBinder`**: binding literă↔poziție și ordine.
- **`OrderComposer`**: copy/reverse/rotate/permute și discriminare de ordine.
- **`OrthographicMemory`**: teach/recall + memorie persistentă, reconstrucție
  cu candidați publici și abținere când e ambiguu, verify/repair cu distanță
  minimă și abținere la dovezi insuficiente.
- **Examene independente L1–L4** (`exams167r5.py`), cu inputuri publice separate
  de gold/evaluator; praguri aprobate:
  - L1 identitate/discriminare: `0.95`
  - L2 binding/ordine: `0.90`
  - L3 compoziție/ordine: `0.90`
  - L4 recall/reconstrucție/repair/abstinență: `0.90`, false-accept `<= 0.05`
- **Cold reload** în proces copil: copilul primește doar inputurile publice +
  jurnalele, **fără gold**; predicțiile trebuie identice cu cele hot.
- **Masked-character 0.40** rămâne doar referință istorică (nu se rulează aici
  și nu e singurul gate).
- Fără W/P/C, fără adaptor extern, fără encoder neural/antrenament, fără LLM,
  fără text brut de întrebare în artefacte; `--license-ack` pentru cuvinte reale
  din splitul train ASDiv/MAWPS; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5\run.py --license-ack --out .\NEXUS-167R5\runs\orthographic-exams-v1
```

Dacă folderul există, folosește `orthographic-exams-v2`. După rulare trimite
`NEXUS-167R5\runs\orthographic-exams-v1\REPORT.md`.
