# NEXUS-162A owner run guide

**Pilot concept-grounded 136R4-style pe matematică: encoder + `ConceptMemory`
(operații) + pointer queries cantitate stânga/dreapta, fără decoder seq2seq.**

## Ce face

- tokenizer cuvânt/caracter? Nu: tokeni de cuvinte + `<num>` păstrând pozițiile
  tokenilor din auditul 161A (pointerii sunt poziții de token, mapați
  transparent la sloturile qK);
- model `FactorMath162a`: `TransformerEncoder` (dim128, 2 layere, 4 heads,
  ff256, dropout 0.15) + `ConceptMemory` cu 4 prototipuri de operație +
  query-uri pointer `left`/`right`; **fără decoder**;
- antrenament pe rândurile reale ASDiv/MAWPS single-op din splitul
  `salt=NEXUS-158A` (1339 train / 152 dev / 176 sealed), rețetă clasică
  AdamW + warmup/cosine + weight decay + grad clip + early stop pe
  `dev_program_exact`;
- la runtime: prezice operația + pozițiile pointer, compune programul slot,
  verificare sloturi 151 + planner/execuție nativă pas-cu-pas; calibrare
  dev-only pe precizie (implicit >=0.85) + abținere activă;
- evaluează: dev single-op, sealed full (271, include multi-step),
  sealed single-op subset (176, doar diagnostic), exposed-50 full, SVAMP full
  observat; **toate logurile de antrenament sunt în `REPORT.md`/`summary.json`**.

Fără antrenament pe SVAMP/GSM8K, fără test oficial GSM8K, fără LLM extern, fără
Colab; `capability_result = PARTIAL/FAIL`; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-162A\run.py --device cuda --license-ack --out .\NEXUS-162A\runs\concept-math-v1
```

Dacă folderul există, folosește `concept-math-v2`. Opțional `--steps 4500`
sau `--min-precision 0.90`. După rulare trimite
`NEXUS-162A\runs\concept-math-v1\REPORT.md`.
