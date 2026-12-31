# NEXUS-167R12R1 owner run guide

**R12R1 — revenire pentru R12 bounded discovery** după eroarea de import
`ModuleNotFoundError: No module named 'synth120'` din lanțul HRL selector
(`relational128 -> relational127 -> structural126 -> synth120`).

## Ce s-a reparat

- Wrapper-ul `NEXUS-167R12R1/run.py` adaugă în `sys.path` directorul existent
  `NEXUS-120` (unde se află `synth120.py`) înainte de a executa entry-ul
  `NEXUS-167R12/run.py`, reutilizat read-only.
- `HERE` și `VERSION` sunt rebind-uite la `NEXUS-167R12R1`, astfel încât
  output-urile, child-ul de cold reload, manifestul și `results.zip` merg în
  folder nou `NEXUS-167R12R1/runs`; `NEXUS-167R12` rămâne nealterat.
- **Nu s-a schimbat** nimic din experiment: generator generic peste primitive
  observabile, selector HRL Frontier înghețat, verificator public, parafrază,
  unknown-word + `evidence_need`, conflict/retragere/restaurare, cold reload,
  controale/baseline-uri/ablații, retenție L/W/P/C/S/R10/R11 Tier-1/2/3/4,
  integritate/lineage/core/checkpoints/native-access/retention;
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R12R1\run.py --out .\NEXUS-167R12R1\runs\r12-discovery-r1-v1
```

Dacă folderul există, folosește `r12-discovery-r1-v2`. Implicit HRL rulează pe
CPU; opțional poți adăuga `--device cuda`. După rulare trimite
`NEXUS-167R12R1\runs\r12-discovery-r1-v1\REPORT.md`.
