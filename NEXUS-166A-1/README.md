# NEXUS-166A-1 owner run guide

**Prima etapă practică Native Cognitive Language Grounding: limbajul ca
asocieri ipoteză↔concept în bucla TRIL existentă (frozen 136R4
`direct-frozen` + HRL Composer/Frontier + VM nativ + memorie lexicală). Fără
transformer nou, fără parser semantic nou, fără antrenament, fără LLM extern.**

## Ce testează

- **Etapa 1 — cuvinte → concepte existente**:
  - `zora` (atribut) învățat din observații: partial → blue → contradicție →
    retractat; query pe combinație nouă trebuie `no_commitment`;
  - `dela` (obiect) învățat ca `cups`; query pe combinație nouă răspunde corect.
- **Etapa 2 — expresii → relații cognitive**:
  - `vrin` → efect `add` (suprafețe `gets/receives`), `dral` → efect `sub`
    (suprafețe `eats/loses`), învățate din stare inițială + rostire + stare
    finală observată;
  - `flarg` necunoscut rămâne `category_unknown`.
- **Etapa 3 — propoziții → transformări de stare**:
  - combinații noi owner/item/cantitate `vrin`/`dral` + întrebare `current`,
    verificate nativ de VM (`9+2=11`, `11−2=9`, `4+3=7`, `10−3=7`).
- **Probe cauzale**: se elimină pe rând `dela`, `vrin`, `dral` din jurnalul
  lexical; comportamentul afectat trebuie să eșueze/abțină, iar comportamentele
  neînrudite să rămână corecte.
- **Cold reload** într-un proces copil; jurnalul nu conține chei de răspuns;
  `HRL calls`/`planner calls` pozitive; configurație HRL frozen.
- Gate-uri: 11/11 native access, retention match, 16 sidecare checkpoint
  intacte, core istoric neschimbat; `capability_result=PARTIAL` (domeniu
  restrâns formal-inventory), `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-1\run.py --device cuda --out .\NEXUS-166A-1\runs\grounding-v1
```

Dacă folderul există, folosește `grounding-v2`. Nu antrenează nimic; după
rulare trimite `NEXUS-166A-1\runs\grounding-v1\REPORT.md`.
