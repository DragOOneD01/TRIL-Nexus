# NEXUS-167R5R1 owner run guide

**Fix selfcheck pentru NEXUS-167R5.** Singura eroare era accesul `b1`/`c1` la
nivelul greșit al dicționarului de predicții; logica runtime/examene rămâne
neschimbată.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R1\run.py --license-ack --out .\NEXUS-167R5R1\runs\orthographic-exams-r1-v1
```

Dacă folderul există, folosește `orthographic-exams-r1-v2`. După rulare trimite
`NEXUS-167R5R1\runs\orthographic-exams-r1-v1\REPORT.md`.
