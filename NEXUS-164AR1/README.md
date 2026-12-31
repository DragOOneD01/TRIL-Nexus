# NEXUS-164AR1 owner run guide

Fix pentru 164A: `ModuleNotFoundError: No module named 'nexus021r1'` — root-ul
repository-ului nu era în `sys.path`. R1 adaugă `ROOT` în `sys.path`,
actualizează aserțiunea locală `model164a` și versiunea/guard-ul la
`NEXUS-164AR1`; logica rămâne identică.

## Ce face

- **A**: 162A top-1 baseline cu ponderi/prag înghețate;
- **B**: A + HRL `typed_binding`;
- **C**: B + `verify_repair` (verificare execuție nativă + recuperare);
- **D**: bucla completă cu 8 contracte (`recall`, `soft_feedback`,
  `acquire_program`, `typed_binding`, `verify_repair`, `frontier`, `cost_vm`,
  `formal_vm`) + jurnal memorie; ordinea e aleasă de HRL Composer
  (`nexus021r1.graph` + `composer.paths`); `frontier` se abține la tie;
- **E**: referință specificație structurată (graf din curriculum → 157A
  sinteză nativă → J1–J8 → VM nativ 151).
- Rapoarte: corecte/greșite/abțineri, recuperări/regresii față de A,
  tranziții, statistici typed/repair/frontier/memorie, `planner_calls`.
- Fără antrenament/greutăți noi, fără SVAMP/GSM8K training, fără test oficial
  GSM8K, fără LLM extern, fără Colab; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164AR1\run.py --device cuda --license-ack --out .\NEXUS-164AR1\runs\cognitive-integration-v1
```

Dacă folderul există, folosește `cognitive-integration-v2`. Opțional
`--frontier-margin 0.02`. După rulare trimite
`NEXUS-164AR1\runs\cognitive-integration-v1\REPORT.md`.
