# NEXUS-170-AUDIT-R1R2 — Cognitive Educational Interface Inventory (owner run guide)

Wrapper de reparare pentru `NEXUS-170-AUDIT-R1R1` care a raportat `PARTIAL`
cu `components_parsed=False` fără să indice fișierul/cauza.

## Cauza reală găsită

Componenta istorică read-only `NEXUS-156A/synthesis156a.py` are ea însăși o
eroare de sintaxă în sursa înghețată:
`SyntaxError: unmatched ')'` la linia 356 (`    )`), în blocul istoric de
selfcheck. Nu este o problemă a arhitecturii R12/R12R1/HRL sau a
interfețelor cognitive curente; fișierul istoric nu se modifică (versionare
imutabilă).

## Ce face R1R2

- Aplică în memorie corecția de string din R1R1 + clasificarea explicită a
  erorilor de parsare:
  - `parse_errors` cu `id`, `relative`, `error` în summary/inventory/rapoarte;
  - `native_synthesis_156a` marcat ca **reference-only historical**;
  - gate pentru componentele cerute: `required_components_parsed=True`;
  - `historical_reference_parse_issues_documented=True` — defectul istoric
    este raportat cinstit, nu ascuns;
  - `components_parsed` devine `True` doar dacă toate componentele cerute
    parsează; eroarea istorică rămâne listată explicit.
- Restul auditului rămâne neschimbat: scope cognitiv (observații, HRL/
  Frontier, ipoteze/verificare, feedback/contradicții/recuperare,
  persistență/izolare), AST static, fără import/execuție/antrenament/rețea;
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-AUDIT-R1R2\audit.py --out .\NEXUS-170-AUDIT-R1R2\runs\audit-r1r2-v1
```

Dacă folderul există, folosește `audit-r1r2-v2`. După rulare trimite
`NEXUS-170-AUDIT-R1R2\runs\audit-r1r2-v1\COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md`
și `REPORT.md`.
