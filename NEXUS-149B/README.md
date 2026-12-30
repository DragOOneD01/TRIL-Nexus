# NEXUS-149B owner run guide

**Academy Phase B foundation: operații aritmetice extinse exacte + curriculum
general independent + probă zero-shot pe modelul frozen NEXUS-136R4.**

Fără antrenament în această versiune; fără acces la GSM8K/test/diagnostic; fără
fiting pe benchmark. Antrenamentul pe acest curriculum independent este
planificat pentru **NEXUS-149C**.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149B\run.py --device cuda --out .\NEXUS-149B\runs\foundation-v1
```

Dacă folderul există, folosește `foundation-v2`.

## Ce verifică

- selfcheck operații exacte: add/sub/mul/div/frac_of/multi-step/div0;
- curriculum independent: 140 train / 42 dev / 70 exam, hash-uri unice,
  subiecte add/sub/mul/div/fractions/units/multi-step;
- probe zero-shot NEXUS-136R4 frozen pe examenul de curriculum (onest, probabil
  aproape tot abstention/parse_failure);
- integritate checkpoint/core și sidecare; `promotion = NONE`.

După rulare trimite `NEXUS-149B\runs\foundation-v1\REPORT.md`; apoi 149C.
