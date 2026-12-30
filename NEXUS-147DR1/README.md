# NEXUS-147DR1 owner run guide

**Fix pentru T1 din 147D: set echilibrat pe clase + ablație „fără internet”
corectă (toate feature-urile derivate din dovezi zeroizate).**

## Ce s-a schimbat

- T1 build_examples selectează determinist clase egale
  `VERIFIED/UNVERIFIED/INVALID` pe fiecare split (min 8/clasă); nu mai e
  dominat de clasa `INVALID`.
- vector de feature-uri 20-dim: cele 16 anterioare + lungimi normalizate ale
  descrierilor reale de la cei 4 provideri (variație între termeni);
- ablația fără internet zeroizează **tot** vectorul (nu doar biții provider);
- predicțiile/feature-urile per-caz se salvează ca în 147D și se recalculează;
- pragurile pre-registrate rămân cele din 147D; restul runnerului/modulelor
  (T2, gateway, early stop, `aggregate_total`) sunt reutilizate read-only.

## Comanda (o linie, folder nou, cu internet)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147DR1\run.py --device cuda --live --out .\NEXUS-147DR1\runs\d-v1
```

Dacă folderul există, folosește `d-v2`. Fără `--live` sau `--snapshot-dir` refuză.

După rulare trimite `NEXUS-147DR1\runs\d-v1\REPORT.md`.
