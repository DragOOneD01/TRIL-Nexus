# NEXUS-149C owner run guide

**Academy Phase B training pe curriculum general independent (nu GSM8K). Model
nou izolat MathSeq2Seq + evaluator aritmetic exact extins; fără fiting pe
benchmark.**

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149C\run.py --device cuda --out .\NEXUS-149C\runs\train-v1
```

Dacă folderul există, folosește `train-v2`.

## Ce face

- generează curriculum general independent extins (1400 train / 140 dev) din
  generatorul 149BR1, exclude toate hash-urile 149B (inclusiv examenul 149B
  înghețat) din train/dev; fără date GSM8K în antrenament;
- antrenează un Transformer encoder-decoder mic (parametri noi, checkpoint
  izolat `models/math149c.pt` + sha256) să traducă întrebarea în program prefix;
  early stop pe dev exact-program target 1.0, patience 2;
- evaluează pe examenul 149B înghețat (70 probleme) cu evaluator aritmetic exact;
- re-verifică aceleași 50 întrebări GSM8K din 148B (fără să le folosească la
  antrenament; testul oficial neatins) și raportează onest scorul;
- verifică integritatea, 16 sidecare, 11/11 access, retenția nativă;
- `promotion = NONE`; scorurile mici/zero rămân rezultate valide.

După rulare trimite `NEXUS-149C\runs\train-v1\REPORT.md`.
