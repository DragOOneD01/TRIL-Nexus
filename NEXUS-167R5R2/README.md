# NEXUS-167R5R2 owner run guide

**Fix selfcheck fixture pentru NEXUS-167R5/R5R1.** R5R1 a picat rapid la
selfcheck pentru că fixture-ul propunea candidatul `['a','g']` fără să fi
învățat `g`; runtime-ul a refuzat corect (`unknown_candidate_form`). R5R2
folosește doar formele învățate `a/t`; logica de examene/runtime e neschimbată.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R2\run.py --license-ack --out .\NEXUS-167R5R2\runs\orthographic-exams-r2-v1
```

Dacă folderul există, folosește `orthographic-exams-r2-v2`. După rulare trimite
`NEXUS-167R5R2\runs\orthographic-exams-r2-v1\REPORT.md`.
