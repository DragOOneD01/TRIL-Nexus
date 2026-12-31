# NEXUS-164AR3 owner run guide

Fix pentru `TypeError: int() argument ... not 'generator'` din 164AR2:
sumăm `hrl_stats` cu paranteze greșite (`sum(int(bool(...) for item in entries))`);
R3 folosește generatoare explicite pentru toate cele cinci statistici. Fixurile
R1 (`ROOT` în `sys.path` pentru `nexus021r1`) și R2 (fixture tie selfcheck) sunt
păstrate; logica celor 5 arme rămâne identică.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164AR3\run.py --device cuda --license-ack --out .\NEXUS-164AR3\runs\cognitive-integration-v1
```

Dacă folderul există, folosește `cognitive-integration-v2`. Fără antrenament,
fără SVAMP/GSM8K training, fără test oficial GSM8K, fără LLM extern, fără
Colab; `promotion = NONE`. După rulare trimite
`NEXUS-164AR3\runs\cognitive-integration-v1\REPORT.md`.
