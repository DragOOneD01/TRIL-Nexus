# NEXUS-153CR2 owner run guide

Fix pentru 153CR1: modulul local `real_curriculum153c.py` era încărcat din
folderul `NEXUS-153CR1`, dar aserțiunea de proveniență aștepta `NEXUS-153C`.
R2 corectează aserțiunea; restul rămâne identic (inclusiv `_sha_bytes`).

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR2\run.py --device cuda --license-ack --out .\NEXUS-153CR2\runs\real-train-v1
```

Dacă folderul există, folosește `real-train-v2`. După rulare trimite
`NEXUS-153CR2\runs\real-train-v1\REPORT.md`.
