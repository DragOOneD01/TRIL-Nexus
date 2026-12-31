# NEXUS-153C owner run guide

**Curriculum real + antrenament pilot pe corpus ASDiv/MAWPS (din checkout-ul
local SVAMP).** Fără SVAMP challenge în antrenament, fără GSM8K, fără LLM
extern, fără test oficial.

## Ce face

- citește `external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv`
  (placeholder-uri `number0` etc.);
- renderizează întrebări concrete în limbaj natural, mapează ecuațiile prefix
  la programe slot q0..q11, filtrează constante/ecuații invalide, deduplică și
  exclude suprapunerile cu cele 50 diagnostice GSM8K expuse;
- split deterministic prin hash: train ~80% / dev ~10% / **sealed real eval
  ~10%** (hashat înainte de antrenament);
- antrenează un model nou izolat char→slot seq2seq de la zero, cu dev early
  stop, checkpoint + SHA + `training-curve.csv/svg`;
- calibrează pragul de încredere doar pe dev;
- evaluează o singură dată după freeze:
  - **sealed real split** (nou, neobservat);
  - **exposed-50 GSM8K diagnostic** (regresie; excluse din antrenament);
  - **SVAMP** (regresie observată; baseline 153B era 5/1000; nu e unseen și nu
    e folosit pentru selecție);
- păstrează gate-urile istorice: lineage/core/checkpoint/sidecare/access/
  retenție nativă; `promotion = NONE`.

## Licență / acord owner

Corpusul folosit e cel ASDiv/MAWPS inclus în repo-ul SVAMP; licențele upstream
(ASDiv CC BY-NC 4.0, MAWPS de verificat) trebuie acceptate de owner înainte de
antrenament — de aceea comanda include `--license-ack`. Nu se copiază întrebări
brute în artefactele noastre.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153C\run.py --device cuda --license-ack --out .\NEXUS-153C\runs\real-train-v1
```

Dacă folderul există, folosește `real-train-v2`. Opțional `--skip-svamp`
pentru a sări regresia SVAMP (dar gate-ul `svamp_regression_reported` va fi
false). După rulare trimite `NEXUS-153C\runs\real-train-v1\REPORT.md`.
