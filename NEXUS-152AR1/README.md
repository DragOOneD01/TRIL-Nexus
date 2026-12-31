# NEXUS-152AR1 owner run guide

Fix pentru 152A: inventarul static raporta fals `all_expected_symbols_present=False`
pentru că scanner-ul AST colecta doar funcții/clase, nu și variabilele de modul;
`CATALOG` din `nexus021r1.py` este o atribuire top-level. R1 include
`Assign`/`AnnAssign` în inventar și reutilizează read-only documentele de design.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152AR1\inventory152ar1.py --out .\NEXUS-152AR1\runs\inventory-v1
```

Dacă folderul există, folosește `inventory-v2`. Fără antrenament/inferență/
modificări; după rulare trimite `NEXUS-152AR1\runs\inventory-v1\REPORT.md`.
