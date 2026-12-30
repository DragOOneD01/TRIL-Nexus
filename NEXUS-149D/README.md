# NEXUS-149D owner run guide

**Abținere activă + buclă pedagogică Academy pe curriculum independent de
parafrază + probe de disciplină epistemică.** Fără fiting pe GSM8K, fără acces
la testul oficial, fără LLM extern.

## Ce face

1. **Abținere activă vs pasivă**: `active_abstention149d.py` derivă taxonomia
   doar din indicii de eșec runtime (`unseen_vocabulary`, `missing_quantities`,
   parse/execuție etc.), păstrează mai mulți candidați și formulează un obiectiv
   Academy consultativ; nu citește răspunsurile corecte și nu produce răspunsuri.
2. **Înainte de Academy**: modelul părinte frozen `NEXUS-149CR3` primește 24 de
   probleme noi de parafrază independentă (împărțire „distributes ... evenly
   among ... friends ... each friend get?”) cu vocabular nevăzut → abțineri
   active 24/24 (cu candidat `lexical_grounding` / `math_language_interface`).
3. **Academy**: pornește de la checkpoint-ul 149CR3 (read-only, hash verificat),
   extinde vocabularul cu termenii noii familii și antrenează un checkpoint nou
   izolat pe 1400 exemple de bază + 120 exemple independente de parafrază
   (replay), dev 140 + 28, early stop pe dev exact, buget 400 pași.
4. **După Academy**: reevaluează aceleași 24 probe noi nevăzute (câte abțineri
   active s-au transformat în răspunsuri corecte, câte au rămas, răspunsuri
   greșite), examenul 149B (retenție), diagnosticul GSM8K 148B (50 întrebări
   neschimbate, test oficial neatins) și 5 probe de disciplină epistemică
   (trebuie să abțină; zero false accept-uri).
5. **Grafic antrenament**: `training-curve.csv` + `training-curve.svg` din
   logurile dev.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149D\run.py --device cuda --out .\NEXUS-149D\runs\academy-loop-v1
```

Dacă folderul există, folosește `academy-loop-v2`. `promotion = NONE`; audit
semantic uman în așteptare. După rulare trimite
`NEXUS-149D\runs\academy-loop-v1\REPORT.md`.
