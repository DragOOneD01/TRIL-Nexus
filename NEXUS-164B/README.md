# NEXUS-164B owner run guide

**164B Semantic Competency Acquisition — antrenăm un extractor semantic
token-level pe limbaj real ASDiv/MAWPS, cu grafuri de dovezi silver derivate
din ecuații (roluri used/distractor, relații cu direcție/operanzi/rezultate,
obiectiv). Fără LLM extern, fără SVAMP/GSM8K la antrenament.**

## Ce face

- pregătește rândurile reale din splitul `salt=NEXUS-158A` cu evidence tokens
  din `evidence157a` (toate validate prin J1–J8 + program curriculum);
- tokenizer hibrid 155A construit **doar din train** (`min_freq=1`);
- antrenează de la zero un extractor token-level `CharMathSeq2Seq` (dim192,
  3 layere, 4 heads, ff512, dropout0.2), rețetă clasică + early stop pe dev;
- la runtime: graful de dovezi prezis → sinteza nativă 157A (gap guard strict)
  → justificator J1–J8 152B → execuție nativă 151/VM; calibrare dev-only pe
  precizie (implicit >=0.85);
- raportează separat:
  - **extraction**: schema valid, exact evidence tokens, roles exact,
    relations exact, goal exact;
  - **end-to-end**: corecte/greșite/abțineri după prag;
- evaluează dev, sealed, exposed-50 și SVAMP observat (regresie, nu training);
  **toate logurile de antrenament sunt în `REPORT.md`/`summary.json`**;
- fără antrenament pe SVAMP/GSM8K, fără test oficial GSM8K, fără LLM extern,
  fără Colab; `capability_result = PARTIAL/FAIL`; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164B\run.py --device cuda --license-ack --out .\NEXUS-164B\runs\semantic-acq-v1
```

Dacă folderul există, folosește `semantic-acq-v2`. Opțional `--steps 6000`,
`--min-precision 0.90`, `--skip-svamp`. După rulare trimite
`NEXUS-164B\runs\semantic-acq-v1\REPORT.md`.
