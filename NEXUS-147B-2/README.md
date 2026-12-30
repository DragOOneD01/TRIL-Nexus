# NEXUS-147B-2 owner run guide

**B2 aprobat: T1 — competență de adjudecare a dovezilor din internet public +
T2 — operație nativă nouă `aggregate_total` și grounding lingvistic învățat,
ambele cu early stop pe dev (target 100%) și examen offline sigilat.**

Bază: pattern-uri NEXUS-012 (gateway HTTPS controlat, provenance/snapshot,
conflict/abstention, early stop/verificare epistemică), fără LLM extern și fără
modificarea fișierelor istorice.

## Ce face

- **T1**: descarcă live (doar cu `--live`) dovezi JSON publice de la provideri
  din allowlist (Wikipedia REST, Wiktionary REST, Wikidata search, Datamuse);
  salvează bytes bruți + SHA-256 + metadata; ledger `VERIFIED/UNVERIFIED/INVALID`
  din simulare de trust transparentă (nu adevăr web); antrenează un mic
  `EvidenceAdjudicator` cu early stop pe dev; examen offline pe termeni ținuți
  deoparte din caracteristici salvate.
- **T2**: extindere versionată nouă `aggregate_total` (fără modificarea VM-ului
  istoric) + mic `QueryIntentNet` antrenat pe curriculum mărginit cu early stop;
  examen offline pe formulări ținuute deoparte, verificare nativă a răspunsului
  și retenție pentru întrebările standard.
- **Early stop**: `early_stop147b2.py` monitorizează doar dev accuracy
  (target 1.0, patience 2), restaurează cel mai bun checkpoint dev, loghează
  `stopped_early/stop_step/steps_saved`; selfcheck inclus.
- Gates: 16 sidecare, `core.unchanged()`, 11/11 access, retenție, HRL frozen,
  provider coverage, raw hash verification, T1/T2 thresholds, fără false
  aggregate, early stop respectat.

## Comanda (o linie, folder nou, cu internet)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-2\run.py --device cuda --live --out .\NEXUS-147B-2\runs\b2-v1
```

Dacă folderul există, folosește `b2-v2`. Fără `--live` și fără
`--snapshot-dir` rulează refuzat (nu simulează internet). Replay local:
`--snapshot-dir .\NEXUS-147B-2\runs\b2-v1\internet-cache` într-un folder nou
(provenance `UNKNOWN`, nu certifică acces live).

## Limite oneste

- T1 nu dovedește adevăr web și nu înțelege text liber; etichetele de
  adjudecare sunt din contractul de trust simulat peste date reale de provider;
- T2 adaugă operația în cod versionat nou, nu în VM-ul istoric; grounding-ul
  este un mic model antrenat pe template-uri, nu open-domain NLU;
- fără LLM extern, fără scraping arbitrar, fără răspunsuri hardcodate;
- `promotion = NONE`; audit semantic uman în așteptare.

După rulare trimite `NEXUS-147B-2\runs\b2-v1\REPORT.md`.
