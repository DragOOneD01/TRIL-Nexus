# NEXUS-167R5-AUDIT owner run guide

**Audit read-only înainte de orice `LetterConceptMemory`/encoder nou.** Verifică
dacă mecanismul 166A (achiziție concepte, binding, HRL/VM) poate fi reutilizat
direct pentru litere/caractere și separă competențele ortografice de benchmarkul
masked-character.

## Ce face

- scanează read-only interfețele/simbolurile din 166A-1..4, 166B, 145B/139/140,
  136R3/R4, 149FR1/155A/164B, 167/R2/R3/R4, `nexus021r1`/`nexus039`,
  `nexus_academy_learn`, `quant086`;
- citește doar sumarele run-urilor completate și hash-urile anchor checkpoint;
- verifică dacă există concepte de litere în `ConceptMemory`, probe pe caractere
  în 166A, verificator ortografic nativ, binding pozițional etc.;
- produce:
  - `interface-inventory.json`
  - `feasibility-matrix.json`
  - `exam-specs.json`
  - `source-summaries.json`
  - `summary.json` + `REPORT.md` + `results.zip`
- design independent L1 identitate, L2 binding pozițional, L3 compoziție/ordine,
  L4 memorie/reconstrucție/verify-repair; benchmarkul masked-character și pragul
  **0.40** rămân istorice, nu singurul gate.

Fără antrenament, inferență, rețea, text brut third-party sau arhitectură nouă;
`promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5-AUDIT\audit.py --out .\NEXUS-167R5-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-167R5-AUDIT\runs\audit-v1\REPORT.md` înainte de a decide NEXUS-167R5.
