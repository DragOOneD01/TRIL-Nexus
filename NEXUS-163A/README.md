# NEXUS-163A owner run guide

**Diagnostic „unde stăm”: separă limbajul natural de capacitatea
specificație→program→execuție nativă, plus error analysis 162A și auditul
contractelor HRL (8 vs 4). Fără antrenament, fără GSM8K, fără LLM extern.**

## Ce compară pe aceleași rânduri reale (split salt=NEXUS-158A)

- **Arm A — specificație structurată**: graful de dovezi derivat din
  curriculum (`evidence157a.serialize_evidence`) → sinteza nativă 157A cu gap
  guard strict → justificator J1–J8 152B → execuție nativă 151/VM.
- **Arm B — limbaj natural brut**: modelul 162A frozen (encoder +
  `ConceptMemory` + pointeri) pe întrebarea brută, cu pragul lui calibrat pe
  dev.
- Pentru ambele: dev full / single-op, sealed full / single-op; Arm B are și
  decompoziția erorilor: `op_wrong`, `left_pointer_wrong`,
  `right_pointer_wrong`, `operands_swapped`, accepted vs abstained wrong.
- **Catalog HRL**: verifică `nexus021r1.CATALOG` = 8 contracte (`recall`,
  `soft_feedback`, `acquire_program`, `typed_binding`, `verify_repair`,
  `frontier`, `cost_vm`, `formal_vm`) și rapoartele 144B/145B/146; notează clar
  că 162A a avut doar 4 operații + 2 pointeri, fără bucla HRL completă.
- Exposed-50 + SVAMP observat = regresie separată.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-163A\diagnostic163a.py --device cuda --license-ack --out .\NEXUS-163A\runs\grounding-diag-v1
```

Dacă folderul există, folosește `grounding-diag-v2`. Opțional `--skip-svamp`.
Nu antrenează nimic; după rulare trimite
`NEXUS-163A\runs\grounding-diag-v1\REPORT.md`.
