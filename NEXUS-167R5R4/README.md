# NEXUS-167R5R4 owner run guide

**Fix evaluator L1/L2** după R5R3: toate gate-urile de protocol/integritate
trecuseră; doar `L1_mastery` și `all_exam_mastery` erau `False` din cauza unei
greșeli de lookup în evaluator, nu a runtime-ului.

- L1: predicțiile runtime sunt plate (`l1-identity-*`, `l1-discrim-*`,
  `l1-unknown-*`), evaluatorul le căuta sub chei imbricate → 0 corecte.
- L2: 2/100 `positions_of` aveau gold greșit când litera-query apărea de fapt
  mai târziu în secvență; acum gold-ul se recalculează din secvența publică.
- Restul rămâne neschimbat: `LetterConceptSpace` explicit, fără adaptor extern,
  fără W/P/C, praguri 0.95/0.90/0.90/0.90, cold reload, masked 0.40 doar
  referință istorică.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R4\run.py --license-ack --out .\NEXUS-167R5R4\runs\orthographic-exams-r4-v1
```

Dacă folderul există, folosește `orthographic-exams-r4-v2`. După rulare trimite
`NEXUS-167R5R4\runs\orthographic-exams-r4-v1\REPORT.md`.
