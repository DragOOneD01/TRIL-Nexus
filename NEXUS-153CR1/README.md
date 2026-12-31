# NEXUS-153CR1 owner run guide

Fix pentru eroarea 153C la pornire: hash-ul manifestului sealed apela `_sha`
cu bytes în loc de cale fișier (`TypeError: argument should be a str object or
an os.PathLike...`). R1 folosește `_sha_bytes`; restul protocolului de
curriculum/antrenament/licență/evaluare rămâne identic.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR1\run.py --device cuda --license-ack --out .\NEXUS-153CR1\runs\real-train-v1
```

Dacă folderul există, folosește `real-train-v2`. După rulare trimite
`NEXUS-153CR1\runs\real-train-v1\REPORT.md`.
