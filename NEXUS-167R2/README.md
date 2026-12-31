# NEXUS-167R2 owner run guide

**Fix startup selfcheck pentru NEXUS-167.** NEXUS-167 și R1 rămân intacte.

## Ce s-a reparat

1. `curriculum167.selfcheck()` verifica `metrics_exact` cu un vector de
   probabilități all-ones față de un vector gold multi-label parțial → `exact_set=0`.
   R2 reexportă logica din NEXUS-167 și corectează doar fixture-ul selfcheck
   (probabilități = gold vector), astfel încât `model167.selfcheck()` și
   `curriculum167.selfcheck()` trec.
2. Wrapper-ul R2 păstrează și corecția `curriculum153cr3 → curriculum` din R1.

## Ce rulează

Exact aceeași suită:
- **L** litere/ortografie → **W** cuvinte → ConceptMemory → **P** fraze simple
  → **C** fraze compuse;
- Academy-style safe-step rollback + LR halving, replay + KL/cosine
  distillation în C, safe-history floor, retenție Stage W;
- controale no-letters / no-words pentru regula René;
- comparație matched 164B; fără antrenament SVAMP/GSM8K, test GSM8K sigilat,
  `--license-ack`, fără text brut, `capability_result=PARTIAL/FAIL`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R2\run.py --device cuda --license-ack --out .\NEXUS-167R2\runs\staged-real-r2-v1
```

Dacă folderul există, folosește `staged-real-r2-v2`. După rulare trimite
`NEXUS-167R2\runs\staged-real-r2-v1\REPORT.md`.
