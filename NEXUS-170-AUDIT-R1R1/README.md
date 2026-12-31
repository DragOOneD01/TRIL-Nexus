# NEXUS-170-AUDIT-R1R1 — Cognitive Educational Interface Inventory (owner run guide)

Wrapper de reparare pentru eroarea de sintaxă din `NEXUS-170-AUDIT-R1`
(`SyntaxError: unterminated string literal` la linia 545 — un string era rupt
pe două linii fără închidere). `NEXUS-170-AUDIT-R1` rămâne nealterat; wrapper-ul
aplică doar corecția în memorie și rulează aceeași logică de audit read-only,
cu output în folder nou `NEXUS-170-AUDIT-R1R1/runs`.

Scope-ul rămâne exact cel cerut:
- achiziția prin observații (R12/R12R1);
- HRL/Frontier;
- formularea/verificarea ipotezelor;
- feedback, contradicții, recuperare;
- persistență și izolare a stării elevului.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-AUDIT-R1R1\audit.py --out .\NEXUS-170-AUDIT-R1R1\runs\audit-r1r1-v1
```

Dacă folderul există, folosește `audit-r1r1-v2`. După rulare trimite
`NEXUS-170-AUDIT-R1R1\runs\audit-r1r1-v1\COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md`.
