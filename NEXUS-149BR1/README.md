# NEXUS-149BR1 owner run guide

Fix pentru 149B: `math_runtime149b.evaluate` nu accepta literali scalari în
nodurile expresiei, iar curriculum-ul putea genera hash-uri duplicate între
split-uri. R1 repară ambele; restul runnerului este reutilizat read-only.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149BR1\run.py --device cuda --out .\NEXUS-149BR1\runs\foundation-v1
```

Dacă folderul există, folosește `foundation-v2`. Fără antrenament, fără acces
GSM8K/test/diagnostic, fără fiting pe benchmark; `promotion = NONE`.

După rulare trimite `NEXUS-149BR1\runs\foundation-v1\REPORT.md`.
