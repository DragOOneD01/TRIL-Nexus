# NEXUS-167R5-AUDIT-R1 owner run guide

**Fix pentru `AUDIT_PARTIAL`**: auditul static confunda wrapper-ul
`NEXUS-167R2/curriculum167.py` (reexport dinamic) cu lipsa funcțiilor. R1
scanează fișierul real `NEXUS-167/curriculum167.py` pentru
`concept_vector/stage_subsets/word_type_split` și așteaptă doar `selfcheck` în
wrapper; restul auditului este neschimbat.

Rezultatele așteptate: `AUDIT_COMPLETE`, toate gate-urile `True`, verdictul
direct-reuse + examenele L1–L4. Auditul rămâne read-only: fără antrenament,
inferență, rețea, text brut sau arhitectură nouă; pragul masked-character 0.40
rămâne istoric; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5-AUDIT-R1\audit.py --out .\NEXUS-167R5-AUDIT-R1\runs\audit-r1-v1
```

Dacă folderul există, folosește `audit-r1-v2`. După rulare trimite
`NEXUS-167R5-AUDIT-R1\runs\audit-r1-v1\REPORT.md`.
