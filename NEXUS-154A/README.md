# NEXUS-154A owner run guide

**Pre-René vs curent — aceeași evaluare, aceeași calibrare, fără antrenament.**

## Ideea

Vrem să vedem diferența dintre:

- **metoda noastră dinainte de René** = pipeline-ul **NEXUS-151** înghețat:
  model char→slot antrenat de la zero pe curriculum nostru **sintetic**
  (`nlsynth151` + curriculum-urile anterioare convertite), semnături acoperite
  originale 151, extracție transparentă cantități, verificare sloturi, planner
  pas-cu-pas cu rollback/acord nativ, abținere activă — **fără** stratul
  evidence-graph/J1–J8 din 152B/C și **fără** antrenament pe corpus real;
- **metoda curentă** = checkpoint-ul **NEXUS-153CR3R1** (warm-start 151 +
  antrenament pe corpusul real ASDiv/MAWPS) dacă rularea există.

Ambele brațe sunt evaluate pe:

- **același split real salted** `NEXUS-153CR3` (train/dev/sealed_eval);
- **exposed-50 GSM8K diagnostic** (doar regresie; exclus din antrenament);
- **SVAMP** (regresie observată, nu unseen);
- aceeași calibrare de siguranță pe dev (max corecte acceptate cu
  `greșite <= corecte`, altfel abținere totală);
- același runtime slot/planner/verificare/native execution.

Se raportează separat corecte / greșite / abțineri, `raw_top_correct`,
`raw_program_exact`, pragul de calibrare, iar pentru brațul pre-René și
rezultatele la pragul original 0.8. Dacă brațul curent lipsește, scriptul
raportează onest `current_arm_available=False` și comparația rămâne incompletă.

## Cerințe

- `--license-ack` pentru corpusul ASDiv/MAWPS din checkout-ul SVAMP;
- dacă ai rulat deja **NEXUS-153CR3R1**, checkpoint-ul e detectat automat din
  `NEXUS-153CR3R1\runs\*\models\real153cr3.pt`; altfel poți da
  `--current-ckpt <cale>` sau rulezi întâi 153CR3R1 și apoi 154A într-un folder
  nou (`pre-rene-vs-current-v2`).

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-154A\compare154a.py --device cuda --license-ack --out .\NEXUS-154A\runs\pre-rene-vs-current-v1
```

Dacă folderul există, folosește `pre-rene-vs-current-v2`. Opțional
`--skip-svamp` (atunci gate-ul SVAMP va fi false). Nu se antrenează nimic;
după rulare trimite `NEXUS-154A\runs\pre-rene-vs-current-v1\REPORT.md`.
