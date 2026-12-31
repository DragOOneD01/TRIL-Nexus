# NEXUS-163AR1 owner run guide

Fix pentru crash-ul din 163A: `CUBLAS_WORKSPACE_CONFIG` trebuia setat înainte
de inițializarea torch/CUDA; altfel gate-ul nativ de access dădea
`RuntimeError: Deterministic behavior ... CuBLAS ...`. R1 setează
`CUBLAS_WORKSPACE_CONFIG=:4096:8` la începutul modulului și cere folder nou.
Logica diagnosticului rămâne identică.

## Ce face

- **Arm A specificație structurată**: graf de dovezi din curriculum →
  sinteză nativă 157A (gap guard) → J1–J8 152B → execuție nativă 151/VM.
- **Arm B limbaj natural brut**: model 162A frozen pe aceleași rânduri reale
  (dev/sealed `salt=NEXUS-158A`), cu pragul lui calibrat.
- **Error analysis 162A**: op greșit / pointer stâng / pointer dreapta /
  operand swap / accepted vs abstained wrong.
- **Audit HRL 8 contracte** (`nexus021r1.CATALOG`) + rapoarte 144B/145B/146;
  notează că 162A a avut doar 4 operații + 2 pointeri, fără bucla HRL.
- Exposed-50 + SVAMP observat regresie; fără antrenament, fără GSM8K, fără LLM
  extern, fără Colab; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-163AR1\diagnostic163a.py --device cuda --license-ack --out .\NEXUS-163AR1\runs\grounding-diag-v1
```

Dacă folderul există, folosește `grounding-diag-v2`. După rulare trimite
`NEXUS-163AR1\runs\grounding-diag-v1\REPORT.md`.
