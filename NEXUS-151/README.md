# NEXUS-151 owner run guide

**Slot-program + curriculum independent de limbaj natural matematic, pentru
primul transfer onest către GSM8K.** Fără antrenament pe GSM8K, fără reguli
specifice benchmarkului, fără LLM extern, test oficial neatins.

## Ideea

Păstrăm **char encoder-ul** ca intrare (util pentru nume/cuvinte/cifre
arbitrare), dar schimbăm ieșirea: în loc de numere literale, modelul prezice un
**program peste sloturi de cantitate** (`q0, q1, ...`). Cantitățile se extrag
transparent din întrebare (cifre, zecimale, cuvinte-număr zero..twenty) și se
leagă la sloturi; pot exista și cantități nefolosite (distractori), fără ca
modelul să inventeze numere.

## Ce conține

1. **`quantities151.py`** — extracție cantități + reprezentare slot program +
   conversie programe literale din curriculum-urile anterioare.
2. **`nlsynth151.py`** — curriculum sintetic independent larg:
   11 familii (totaluri, diferențe, grupuri egale, împărțire, fracții, rate,
   comparații, lanțuri multi-pas, totaluri pe două grupuri etc.), proprietari/
   obiecte variate, numere mari, propoziții cu numere irelevante;
   **1200 train / 140 dev / 120 probe proaspete**; fără GSM8K.
3. **`slot_runtime151.py`** — verificare sloturi (structură acoperită, interval
   valid, minim 2 sloturi distincte, invarianți fracție), execuție exactă pas
   cu pas cu rollback + acord nativ + recuperare din candidați beam, diagnoză
   activă.
4. **`slotmodel151.py`** — model nou izolat char-encoder / slot-decoder
   antrenat de la zero pe curriculum-urile anterioare convertite + nlsynth
   (3700 train / 434 dev), runtime beam + verificare + planner + prag de
   încredere calibrat pe dev.
5. **Țintă preregistrată pe diagnosticul GSM8K 148B neschimbat**:
   **corect ≥ 1/50 și răspunsuri greșite = 0**; raportăm onest corecte,
   greșite, abțineri active/pasive. Retenție ≥0.80 pe probele convertite din
   149B/149D/149E/149FR1/150, transfer nlsynth ≥0.80, probe disciplină cu zero
   false accept, integritate istorică/access/retenție nativă. `promotion = NONE`.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-151\run.py --device cuda --out .\NEXUS-151\runs\slot-v1
```

Dacă folderul există, folosește `slot-v2`. Nu am rulat nimic; după rulare
trimite `NEXUS-151\runs\slot-v1\REPORT.md`.
