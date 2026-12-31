# NEXUS-156AR1 owner run guide

Fix pentru eroarea de sintaxă din 156A: în `synthesis156a.py` (selfcheck-ul
pentru `sexpr_roundtrip`) lipsea `)` din interiorul string-ului `(+ q0 q1)` și
rămăsese o paranteză în plus la finalul apelului (old line 356). R1 corectează
linia și actualizează versiunea/aserțiunile de folder; logica rămâne identică.

## Ce face

- **Arm A — native-only**: sinteză slot din grafuri publice de dovezi 152B
  (cantități, relații, obiectiv) prin backtracking nativ transparent, apoi
  justificatorul J1–J8 152B + execuție nativă; gap/conflict → abținere activă
  cu `evidence_need`.
- **Arm B — hibrid explicit**: aceeași sinteză + `cvc5` verificare formală de
  echivalență + `stitch_core` descoperire de abstracții/compresie pe corpus
  bibliotecă separat; unelte externe atribuite (cvc5 BSD-3-Clause, stitch-core
  MIT), nu runtime solver ascuns; dacă lipsesc pachetele, Arm B e raportată
  incompletă.
- **Contrast + gap**: respingere contraste 100%; gap-uri cu abținere activă.
- **Regresie limbaj brut**: extractor frozen 152C → sinteza nativă → J1–J8 pe
  SVAMP observat, exposed-50 și splitul salted cunoscut; raportat separat de
  sinteza din specificație dată.
- Fără antrenament, fără SVAMP challenge/GSM8K în antrenament, fără test
  oficial GSM8K, fără LLM extern, fără Colab/cloud, `promotion = NONE`.

## Comanda (o linie; instalează dependențele Arm B apoi rulează)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -m pip install --only-binary=:all: cvc5==1.5.0 stitch-core==0.1.25; .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156AR1\run.py --device cuda --license-ack --out .\NEXUS-156AR1\runs\hybrid-pilot-v1
```

Dacă folderul există, folosește `hybrid-pilot-v2`. Dacă vrei doar Arm A,
rulează doar a doua parte (fără `pip install`); Arm B va fi raportată onest
incompletă. Recomandat după terminarea 155A sau cu `--device cpu` dacă GPU-ul
e ocupat. După rulare trimite `NEXUS-156AR1\runs\hybrid-pilot-v1\REPORT.md`.
