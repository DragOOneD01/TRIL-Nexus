# NEXUS-149F owner run guide

**Generalizare lexicală character-level + verificare semantică + încredere
calibrată.** Fără fiting pe GSM8K, fără acces la testul oficial, fără LLM
extern.

## Ce face

1. **Vocabular fix înlocuit cu encoder pe caractere** (`charmodel149f.py`):
   sursa e tokenizată la nivel de caracter (lowercase, normalizare ASCII), deci
   nu mai există barieră OOV pe cuvinte; decoderul emite în continuare programe
   prefix validate (add/sub/mul/div/frac_of).
2. **Curriculum lexical independent** (`lexical149f.py`):
   - proprietari/obiecte noi (Milo/Nora/Omar/Priya; marbles/stickers/cookies/
     coins/ribbons/stamps), cuvinte pentru numere (zero..twenty), plural/
     singular, propoziții distractoare fără numere;
   - 280 train / 49 dev / 28 probe proaspete de transfer, disjoint de
     curriculum-urile anterioare; probele nu intră în antrenament.
3. **Înainte**: părintele frozen **149E** (word-level) are OOV pe toate cele
   28 probe → 28/28 abțineri active, 0 răspunsuri greșite; obiectivul Academy
   se derivă din cues runtime (`lexical_grounding` / `math_language_interface`).
4. **Verificare + încredere calibrată** (`verification149f.py`):
   - extracție cantități și din cifre și din cuvinte-număr (zero..twenty);
   - acoperire structurală, multisetul cantităților (cu aliasul fracției),
     invarianți fracție, gardă de conflict (cifre, cuvinte, forma „both N and M”);
   - prag de încredere calibrat **doar pe dev-ul de curriculum**:
     `threshold = max(confidence dev verified-wrong) + eps`, altfel 0;
   - orice eșec aruncă răspunsul candidat → abținere activă.
5. **Academy**: model char-level nou izolat antrenat pe 1400 bază + 120
   parafrază + 120 compoziție + 280 lexical (replay pe competențele vechi),
   dev 140+28+28+49, buget 800 pași, early stop dev exact.
6. **După**: aceleași 28 probe lexicale noi (abțineri active → corecte,
   răspunsuri greșite), retenție bază 70 / parafrază 24 / compoziție 24,
   diagnostic GSM8K 148B neschimbat (50, test oficial neatins), 8 probe
   must-abstain, grafic `training-curve.csv`+`.svg`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149F\run.py --device cuda --out .\NEXUS-149F\runs\lexical-v1
```

Dacă folderul există, folosește `lexical-v2`. `promotion = NONE`; audit
semantic uman în așteptare. După rulare trimite
`NEXUS-149F\runs\lexical-v1\REPORT.md`.
