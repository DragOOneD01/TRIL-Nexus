# NEXUS-149CR2 owner run guide

Fix la 149CR1: modulele vechi 149B (`curriculum149b`, `math_runtime149b`) erau
încărcate înaintea celor reparate 149BR1, de aceea `curriculum_unique=False` și
toate răspunsurile 0 deși 20 programe erau exacte. R2 forțează modulele 149BR1
și `curriculum149c` local; restul e reutilizat read-only din 149C/149CR1.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR2\run.py --device cuda --out .\NEXUS-149CR2\runs\train-v1
```

Dacă folderul există, folosește `train-v2`. Fără fiting pe GSM8K/test;
`promotion = NONE`. După rulare trimite `NEXUS-149CR2\runs\train-v1\REPORT.md`.
