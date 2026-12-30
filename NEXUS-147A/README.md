# NEXUS-147A owner run guide

**Inventar read-only + design input pentru NEXUS-147: transformarea
necunoașterii în obiectiv de investigație + integritatea dovezilor dincolo de
hash.**

## Ce face 147A

- verifica read-only 28 de componente existente (harness-uri de achiziție
  144B/145B/146R2, stiva 090R4, HRL/Frontier 126/128/128R3, memorie 010/142R2/
  143R1, modelul frozen 136R4, 146R3R1);
- verifica toate cele 16 sidecar-uri ale checkpoint-urilor NEXUS-136R4;
- verifica existența rapoartelor baseline 145B-R1 / 146R2 / 146R3R1;
- scrie `inventory.json`, `INVENTORY.md`, `REPORT.md`, `summary.json`,
  `manifest.json`;
- nu face inferență, antrenament, rețea sau modificări de checkpoint.

`DESIGN.md` conține propunerea pentru **NEXUS-147B** (faza 1, stack frozen,
fără antrenament): evidence need structurat -> selecție HRL Frontier ->
achiziție -> verificare nativă -> revenire la problema inițială, plus ledger de
integritate `VERIFIED/UNVERIFIED/MISSING/INVALID`. Implementarea 147B cere
aprobarea owner-ului.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147A\run.py --out .\NEXUS-147A\runs\inventory-v1
```

Dacă folderul există, folosește `inventory-v2`.

## Ce NU face 147A

- nu copiază cod CellBoundary și nu adaugă nicio dependență (doar principii,
  credit MIT notat în `DESIGN.md` pentru viitor dacă s-ar adapta cod);
- nu rezolvă prin hardcoding `How many items in total?`; cazul rămâne marcat ca
  UNKNOWN/out-of-contract și este propus ca probe pentru 147B;
- nu antrenează și nu modifică nimic istoric.

După rulare trimite-mi `NEXUS-147A\runs\inventory-v1\REPORT.md` și spune-mi
dacă aprobi scopul 147B din `DESIGN.md` (evidence planning + integrity ledger,
fără antrenament) sau vrei altă împărțire.
