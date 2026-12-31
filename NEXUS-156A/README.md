# NEXUS-156A owner run guide

**Pilot hibrid pe direcția René: Arm A native-only vs Arm B cvc5/Stitch
explicite, pe grafuri de dovezi publice + regresie pe limbaj brut prin
extractorul frozen 152C. Fără antrenament; 155A poate rula în continuare.**

## Ce face

- **Arm A — native-only** (`synthesis156a.py`):
  - primește grafuri de dovezi publice 152B (cantități, relații, obiectiv;
    fără răspunsuri/gold în runtime);
  - reconstruiește programul slot prin backtracking transparent peste relații
    (`add/sub/mul/div/frac_of`) și îl trece prin justificatorul J1–J8 152B +
    execuție nativă;
  - pe cazuri gap/conflict se abține activ cu `evidence_need`.
- **Arm B — hibrid explicit**:
  - aceeași sinteză nativă + **cvc5** verificare formală de echivalență a
    termenului sintetizat față de definiția relațiilor din dovezi
    (`setLogic ALL`, timeout 2s) + **Stitch** descoperire de abstracții/
    compresie pe un corpus bibliotecă separat (32 cazuri, disjoint de eval/gap);
  - uneltele externe sunt atribuite explicit (cvc5 BSD-3-Clause, stitch-core
    MIT, versiuni din repo-ul René: `cvc5==1.5.0`, `stitch-core==0.1.25`); nu
    sunt runtime solver ascuns și nu sunt declarate cogniție nativă;
  - dacă lipsesc pachetele, arm B e raportată incompletă (`arm_b_external_tools_available=False`),
    fără să pretindem că a rulat.
- **Contrast + gap**: candidatele contrast 152B trebuie respinse 100%; probele
  gap trebuie abținere activă cu `evidence_need`.
- **Regresie limbaj brut**: extractorul frozen 152C → sinteza nativă → J1–J8
  pe SVAMP observat, exposed-50 și splitul salted cunoscut; raportăm separat
  „specificație dată” de „specificație extrasă din limbaj”.
- Fără antrenament, fără SVAMP challenge/GSM8K în antrenament, fără test
  oficial GSM8K, fără LLM extern, fără text brut terț în artefacte,
  `--license-ack` obligatoriu, `promotion = NONE`.

## Dependențe pentru Arm B

În `.venv-neural` nu sunt instalate acum `cvc5`/`stitch-core` (am verificat).
Pentru ambele brațe, instalează în venv-ul local (licențe: cvc5 BSD-3-Clause,
stitch-core MIT; binary wheel; fără Colab/cloud):

```powershell
.\.venv-neural\Scripts\python.exe -m pip install --only-binary=:all: cvc5==1.5.0 stitch-core==0.1.25
```

Dacă nu vrei dependențe noi, rulezi doar Arm A + regresia raw (Arm B rămâne
raportată incompletă).

## Comanda completă (o linie: instalează dacă lipsește, apoi rulează)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -m pip install --only-binary=:all: cvc5==1.5.0 stitch-core==0.1.25; .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156A\run.py --device cuda --license-ack --out .\NEXUS-156A\runs\hybrid-pilot-v1
```

Dacă folderul există, folosește `hybrid-pilot-v2`. Recomandat să rulezi după
terminarea 155A (sau pe CPU dacă GPU-ul e ocupat). După rulare trimite
`NEXUS-156A\runs\hybrid-pilot-v1\REPORT.md`.
