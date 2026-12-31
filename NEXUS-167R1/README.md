# NEXUS-167R1 owner run guide

**Fix rapid pentru NEXUS-167**: corectează doar `NameError`-ul de la import
(`curriculum153cr3` → `curriculum`) și rulează exact aceeași suită staged
L→W→P→C. NEXUS-167 și run-ul eșuat rămân intacte.

## Ce s-a schimbat

- În wrapper-ul `NEXUS-167R1/run.py`, sursa `NEXUS-167/run.py` este citită
  read-only și compilată în memorie cu o singură înlocuire:
  `Path(curriculum153cr3.__file__)` → `Path(curriculum.__file__)`.
- `HERE` devine folderul `NEXUS-167R1`, `VERSION='NEXUS-167R1'`; cold-reload
  child și `results.zip` folosesc R1.
- Restul: Stage L litere/ortografie → W cuvinte→ConceptMemory → P fraze simple
  → C fraze compuse; Academy safe-step/rollback/LR halving; replay/KL/cosine;
  controale no-letters/no-words; comparație matched 164B; fără antrenament
  SVAMP/GSM8K; test GSM8K sigilat; `--license-ack`; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R1\run.py --device cuda --license-ack --out .\NEXUS-167R1\runs\staged-real-r1-v1
```

Dacă folderul există, folosește `staged-real-r1-v2`. După rulare trimite
`NEXUS-167R1\runs\staged-real-r1-v1\REPORT.md`.
