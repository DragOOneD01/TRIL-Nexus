# NEXUS-167R5R3 owner run guide

**Fix pentru `--fit-dir` lipsă în secțiunea de integritate.** Examenele și
cold reload-ul rulaseră deja; a picat doar verificarea lineage/core după ele.
R5R3 adaugă argumentul `--fit-dir` în wrapper-ul read-only și păstrează
selfcheck-ul corectat din R5R2.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R3\run.py --license-ack --out .\NEXUS-167R5R3\runs\orthographic-exams-r3-v1
```

Dacă folderul există, folosește `orthographic-exams-r3-v2`. După rulare trimite
`NEXUS-167R5R3\runs\orthographic-exams-r3-v1\REPORT.md`.
