# NEXUS-153CR3 owner run guide

Îmbunătățire peste 153CR2 pe aceeași direcție reală (ASDiv/MAWPS din checkout-ul
local SVAMP; fără SVAMP challenge în antrenament, fără GSM8K, fără LLM extern,
fără test oficial).

## Ce schimbă față de 153CR2

- **Warm-start** din checkpoint-ul NEXUS-151 (gramatica slot, citit read-only,
  SHA verificat) + continuare antrenament pe corpus real **2600 pași**
  (implicit; 153CR2 a avut 1200 și era încă în creștere);
- **split sealed nou, cu salt `NEXUS-153CR3`** — sealed-ul din 153C/CR2 a fost
  deja observat, deci nu mai poate fi unseen; noul split e neobservat;
- **calibrare de siguranță pe dev**: alege pragul care maximizează răspunsurile
  corecte acceptate cu condiția `greșite <= corecte`; dacă niciun prag nu
  îndeplinește condiția, abține tot (prag > 1.0), în loc să accepte greșeli;
- **SVAMP regresie cu beam width 1** (mai rapid; SVAMP rămâne observat, nu
  unseen și nu criteriu de selecție);
- păstrează toate gate-urile de integritate/lineage/core/access/retenție și
  `promotion = NONE`.

## Licență

Corpusul sursă e ASDiv/MAWPS (ASDiv CC BY-NC 4.0; MAWPS de verificat). Comanda
include `--license-ack` — confirmi că ai verificat/acceptat termenii upstream.
Nu se copiază întrebări brute în artefactele rulării.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR3\run.py --device cuda --license-ack --out .\NEXUS-153CR3\runs\real-train-v1
```

Dacă folderul există, folosește `real-train-v2`. Opțional `--steps 4000`
pentru mai mulți pași sau `--skip-svamp` (atunci gate-ul SVAMP va fi false).
După rulare trimite `NEXUS-153CR3\runs\real-train-v1\REPORT.md`.
