# NEXUS-150 owner run guide

**Planificare multi-pas cu cinci cantități + memorie de lucru + verificare +
rollback/recuperare + încredere calibrată.** Fără fiting pe GSM8K, fără date
de test, fără LLM extern.

## Ce face

1. **Curriculum independent de lanț multi-pas** (`chain150.py`):
   - structură nouă cu 3 operații: `sub(mul(add(a,b), c), add(d,e))`;
   - **5 cantități distincte** per rând, proprietari/obiecte noi, două variante
     de formulare pentru 160 train / 28 dev / 24 probe proaspete; o a treia
     formulare nevăzută este doar stress explorator;
   - semnătura structurală e nevăzută de părintele 149FR1 și nicio semnătură
     acoperită de părinte nu poate consuma 5 cantități distincte → înainte de
     Academy verificatorul dă abțineri active garantat fail-closed.
2. **Planner cu memorie de lucru** (`planner150.py`):
   - execută programul pas cu pas, păstrează trace + memorie intermediară;
   - verifică fiecare pas (div0, operație necunoscută), face **rollback** la
     stare anterioară la eșec, compară rezultatul final cu extensia aritmetică
     nativă și poate încerca candidați alternativi (recuperare din beam).
3. **Continuare char-level** (`charmodel150.py`):
   - încarcă read-only checkpoint-ul frozen **149FR1** (hash verificat);
   - antrenează checkpoint nou izolat pe 160 exemple lanț + replay bază/
     parafrază/compoziție/lexical (2500 train / 294 dev), buget 800 pași;
   - runtime: guards → beam candidates → verificare semantică → planner
     stepwise cu rollback/recuperare → prag de încredere calibrat pe dev.
4. **După Academy**:
   - probe lanț proaspete (abțineri active → corecte, greșite, recuperări);
   - retenție: bază 149B (70), parafrază 149D (24), compoziție 149E (24),
     lexical 149FR1 (28);
   - stress wording nevăzut raportat separat (nu e gate);
   - diagnostic GSM8K 148B neschimbat (50, test oficial neatins);
   - 8 probe must-abstain; grafic `training-curve.csv`+`.svg`.

## Comanda (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-150\run.py --device cuda --out .\NEXUS-150\runs\planning-v1
```

Dacă folderul există, folosește `planning-v2`. `promotion = NONE`; audit
semantic uman în așteptare. După rulare trimite
`NEXUS-150\runs\planning-v1\REPORT.md`.
