# NEXUS-149E owner run guide

**Verificare semantică pe vocabular cunoscut + buclă Academy + disciplină
epistemică.** Fără fiting pe GSM8K, fără acces la testul oficial, fără LLM
extern.

## Ce face

1. **Compoziție nouă cu vocabular 100% cunoscut**: `composition149e.py` generează
   probleme cu doi proprietari (`<owner1> has a boxes with b items... <owner2>
   has c boxes with d items... How many items in total does ... have?`) cu
   program nou `add(mul(a,b), mul(c,d))` și 4 cantități distincte. Toate
   cuvintele/operatorii/cifrele există deja în vocabularul părintelui 149D —
   deci filtrul OOV nu poate fi cauza abținerii.
2. **Verificator runtime transparent** (`verification149e.py`):
   - acoperirea structurală a programelor (semnături văzute în curriculum);
   - potrivirea multimulțimii cantităților din întrebare cu frunzele
     programului (cu aliasul legitim `sub(whole, frac_of(whole,p,q))`);
   - invarianți fracții (`sub` whole = `frac_of.value`, `0<p<q`);
   - gardă explicită de conflict pentru `X has N item` cu N diferite.
   Orice verificare eșuată aruncă răspunsul candidat și produce abținere
   activă; nu citește goldul și nu generează răspunsuri.
3. **Înainte de Academy**: părintele frozen `NEXUS-149D` (hash verificat) este
   evaluat pe 24 probe noi de compoziție → candidații sunt respinși de
   verificator → abțineri active 24/24; obiectivul Academy se formulează din
   cues runtime.
4. **Academy**: pornește read-only de la 149D, antrenează checkpoint nou izolat
   pe 1400 bază + 120 parafrază + 120 compoziție (replay), dev 140+28+28,
   buget 450 pași, early stop dev exact.
5. **După Academy**: aceleași 24 probe noi (abțineri active transformate în
   răspunsuri corecte, răspunsuri greșite), retenție examen 149B (70) și
   parafrază 149D (24), diagnostic GSM8K 148B (50, test oficial neatins),
   7 probe de disciplină epistemică (inclusiv vocabular cunoscut cu cantitate
   lipsă / cantități contradictorii).
6. **Grafic antrenament**: `training-curve.csv` + `training-curve.svg`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149E\run.py --device cuda --out .\NEXUS-149E\runs\known-vocab-v1
```

Dacă folderul există, folosește `known-vocab-v2`. `promotion = NONE`; audit
semantic uman în așteptare. După rulare trimite
`NEXUS-149E\runs\known-vocab-v1\REPORT.md`.
