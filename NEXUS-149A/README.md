# NEXUS-149A owner run guide

**Academy Phase B inventory/design pe ultimul model validat NEXUS-136R4
direct-frozen. Fără fituire pe teste; fără antrenament aici.**

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149A\run.py --out .\NEXUS-149A\runs\inventory-v1
```

Dacă folderul există, folosește `inventory-v2`.

## Ce pregătește

- verifică 25 componente/markere, 16 sidecare, rapoartele baseline și
  checkpoint-ul părinte `NEXUS-136R4/.../direct-frozen/step-2048.pt`;
- fixează principiul: **fără fituire pe GSM8K/test/diagnostic**; competențe
  generale din curriculum independent; rezultate oneste;
- direcții Phase B: interfață limbaj-matematică, operații aritmetice extinse în
  VM versionat nou, planner multi-pas cu verificare/rollback, grounding
  semantic, reevaluare pe același diagnostic GSM8K, test sigilat până la freeze;
- propune NEXUS-149B ca prim increment implementat/antrenat pe curriculum
  independent.

Nu am rulat nimic; după rulare trimite `NEXUS-149A\runs\inventory-v1\REPORT.md`.
