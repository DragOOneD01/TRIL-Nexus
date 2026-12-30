# NEXUS-147B-2R1 owner run guide

**Fix pentru rezultatul PARTIAL din NEXUS-147B-2: gate-ul `t1_provider_coverage`
a picat din cauza HTTP 429 (rate limit) pe Wikipedia/Wiktionary/Wikidata, nu
din cauza metricilor. Toate metricile T1/T2 au fost 100%.**

## Ce s-a schimbat în R1

- `gateway147b2.py` local: păstrează același boundary HTTPS allowlist + DNS
  public pinned + TLS + fără redirects/proxy/cookies/credentials/compresie,
  dar adaugă:
  - pacing per host (1.2s Wikimedia, 0.25s Datamuse);
  - retry bounded pe HTTP 429/503 (max 5 încercări, Retry-After respectat,
    așteptare plafonată la 10s).
- raportul afișează corect T2 `dev_eval` (înainte apărea `null`; doar display,
  nu metrică).
- pragurile și gate-urile sunt identice cu B2; restul modulelor sunt reutilizate
  read-only din `NEXUS-147B-2`.

## Comanda (o linie, folder nou, cu internet)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-2R1\run.py --device cuda --live --out .\NEXUS-147B-2R1\runs\b2-v1
```

Dacă folderul există, folosește `b2-v2`. Durează mai mult decât B2 din cauza
pacing-ului/retry-urilor (bounded). Dacă un host rămâne limitat, rularea va
raporta eroarea onest, fără fallback fabricat.

După rulare trimite `NEXUS-147B-2R1\runs\b2-v1\REPORT.md`.
