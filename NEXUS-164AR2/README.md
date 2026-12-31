# NEXUS-164AR2 owner run guide

Fix pentru selfcheck-ul `model164`: fixture-ul de tie folosea încrederi 0.9/0.8
(gap 0.10 > marginea 0.01), deci `frontier_tie_abstains` era `False`. R2
folosește 0.9/0.895 (gap 0.005 < 0.01); logica rămâne identică, iar fixul R1
de `sys.path` pentru `nexus021r1` este păstrat.

## Ce face

- **A**: 162A baseline cu ponderi/prag înghețate;
- **B**: A + HRL `typed_binding`;
- **C**: B + `verify_repair`;
- **D**: bucla completă 8 contracte + memorie + frontier tie abstention; ordine
  aleasă de HRL Composer (`nexus021r1.graph` + `composer.paths`);
- **E**: referință specificație structurată (graf din curriculum → 157A sinteză
  → J1–J8 → VM nativ 151).
- Rapoarte: corecte/greșite/abțineri, recuperări/regresii față de A,
  tranziții, statistici typed/repair/frontier/memorie, `planner_calls`.
- Fără antrenament/greutăți noi, fără SVAMP/GSM8K training, fără test oficial
  GSM8K, fără LLM extern, fără Colab; `promotion = NONE`.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164AR2\run.py --device cuda --license-ack --out .\NEXUS-164AR2\runs\cognitive-integration-v1
```

Dacă folderul există, folosește `cognitive-integration-v2`. După rulare trimite
`NEXUS-164AR2\runs\cognitive-integration-v1\REPORT.md`.
