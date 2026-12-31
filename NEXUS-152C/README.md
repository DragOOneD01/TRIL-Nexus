# NEXUS-152C owner run guide

**Extragere raw-language → evidence graph (model nou învățat) + justificare
semantică 152B + armă proposal frozen 151 filtrată prin dovezi.**

## Ce face

- antrenează un model nou izolat char-encoder → evidence-token decoder pe
  curriculum independent cu adnotări de dovezi (1400 train / 140 dev, seed-uri
  noi), prezicând rolurile cantităților, lanțul de relații, obiectivul și
  distractorii din întrebarea brută;
- evaluează pe **64 cazuri proaspete, neobservate** (seed 152201), disjoint de
  nlsynth 151 și de eval/gap 152B; grafurile de dovezi gold rămân doar la
  evaluator, runtime-ul vede doar textul întrebării;
- trece graful prezis prin justificatorul J1–J8 din 152B și compară cu
  „oracle evidence” (upper bound);
- rulează și candidații contrast (structural-valizi/executabili, semantic
  greșiți) și brațul proposal frozen 151 filtrat prin dovezile prezise;
- fără GSM8K, fără cele 50 diagnostice expuse, fără test oficial, fără LLM
  extern, fără modificări de ponderi/praguri/core; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152C\run.py --device cuda --out .\NEXUS-152C\runs\raw-evidence-v1
```

Dacă folderul există, folosește `raw-evidence-v2`. Opțional `--skip-proposal`
pentru doar extractor + justificare. După rulare trimite
`NEXUS-152C\runs\raw-evidence-v1\REPORT.md`.
