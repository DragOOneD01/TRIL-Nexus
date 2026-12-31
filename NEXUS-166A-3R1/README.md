# NEXUS-166A-3R1 owner run guide

**Fix version pentru NEXUS-166A-3.** Rulează aceeași suită 166A-3, dar cu
lumea comună celor 5 probe counterfactual redusă la 4 grupuri de inventar —
limita nativă `quant086.plan_for` este de maximum 4 grupuri distincte.

## De ce a luat 166A-3 `PARTIAL_OR_FAILED`

- Toate gate-urile de arhitectură/integritate au fost `True`.
- Cele 5 probe `c-*` foloseau o lume cu 5 grupuri (`bella cups blue`, `nora
  cups blue`, `bella boxes blue`, `bella boxes red`, `bella cups red`).
- VM-ul nativ a refuzat execuția (`Unresolved: native inventory limit is four
  distinct groups`), deși modelul a parsat obiectivul exact.
- Aceasta a tras după sine: `all_query_checks=False`, eșecuri în baseline-ul
  prior 166A-2, eșecuri „retained” în ablații și `cold_reload_ok=False`.

## Ce schimbă R1

- Lumea comună devine:
  - `bella cups blue 7`
  - `nora cups blue 3`
  - `bella cups red 4`
  - `bella boxes red 9`
- Cele 5 probe au aceleași obiective/răspunsuri așteptate:
  `7`, `3`, `4`, `9`, `9`.
- Restul codului, probelor, gate-urilor și criteriilor rămâne neschimbat;
  NEXUS-166A-3 și run-ul eșuat rămân intacte.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-3R1\run.py --device cuda --out .\NEXUS-166A-3R1\runs\grounding-generalization-r1-v1
```

Dacă folderul există, folosește `grounding-generalization-r1-v2`. După rulare
trimite `NEXUS-166A-3R1\runs\grounding-generalization-r1-v1\REPORT.md`.
