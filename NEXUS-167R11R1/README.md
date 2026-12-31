# NEXUS-167R11R1 owner run guide

**Fix pentru `NameError: name 'subprocess' is not defined`** în
`NEXUS-167R11/run.py` (lipsea `import subprocess` la lansarea copilului
cold-reload). R11R1 execută read-only sursa R11 cu importul injectat în
memorie; restul logicii Tier-1 rămâne neschimbat.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11R1\run.py --license-ack --out .\NEXUS-167R11R1\runs\tier1-semantic-r1-v1
```

Dacă folderul există, folosește `tier1-semantic-r1-v2`. După rulare trimite
`NEXUS-167R11R1\runs\tier1-semantic-r1-v1\REPORT.md`.
