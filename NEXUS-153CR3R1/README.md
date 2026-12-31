# NEXUS-153CR3R1 owner run guide

Fix pentru eroarea de sintaxă din 153CR3: apelului
`_write(out / 'training-manifest.json', dict(...))` îi lipsea o paranteză de
închidere (`SyntaxError` la linia 298, înainte de orice antrenament). R1
adaugă paranteza lipsă și actualizează versiunea/aserțiunile de folder la
`NEXUS-153CR3R1`; logica de curriculum/antrenament/licență/evaluare rămâne
identică.

## Ce face 153CR3R1

- **Warm-start** din checkpoint-ul NEXUS-151 (gramatica slot, citit read-only,
  SHA verificat) + continuare antrenament pe corpusul real ASDiv/MAWPS din
  checkout-ul SVAMP, **2600 pași** implicit;
- **split sealed nou, cu salt `NEXUS-153CR3`** (neobservat în 153C/CR2);
- **calibrare de siguranță pe dev**: maximizează răspunsurile corecte acceptate
  cu condiția `greșite <= corecte`; dacă niciun prag nu e sigur, abține tot
  (prag > 1.0);
- **SVAMP regresie cu beam width 1** (observat, nu unseen și nu criteriu de
  selecție);
- păstrează toate gate-urile de integritate/lineage/core/access/retenție și
  `promotion = NONE`; fără SVAMP challenge în antrenament, fără GSM8K, fără LLM
  extern, fără test oficial.

## Licență

Corpusul sursă e ASDiv/MAWPS (ASDiv CC BY-NC 4.0; MAWPS de verificat). Comanda
include `--license-ack` — confirmi că ai verificat/acceptat termenii upstream.
Nu se copiază întrebări brute în artefactele rulării.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR3R1\run.py --device cuda --license-ack --out .\NEXUS-153CR3R1\runs\real-train-v1
```

Dacă folderul există, folosește `real-train-v2`. Opțional `--steps 4000`
pentru mai mulți pași sau `--skip-svamp` (atunci gate-ul SVAMP va fi false).
După rulare trimite `NEXUS-153CR3R1\runs\real-train-v1\REPORT.md`.
