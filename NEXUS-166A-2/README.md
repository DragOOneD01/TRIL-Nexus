# NEXUS-166A-2 owner run guide

**Etapa 2: Native Cognitive Language Grounding — etapele 4–6 (compoziție,
combinații noi, achiziție din explicații verbale) + geometrie internă a
prototipurilor și leziuni controlate, pe bucla TRIL existentă (frozen 136R4
`direct-frozen` + HRL Composer/Frontier + VM nativ + memorie lexicală). Fără
transformer nou, fără parser semantic nou, fără antrenament, fără LLM extern.**

## Ce testează

- **Etapele 1–3 reutilizate**: stream-urile 166A-1 (`zora`, `dela`, `vrin`,
  `dral`, `flarg`) + noul stream `luma` (atribut reținut `blue`).
- **Etapa 4 — compoziție**:
  - atribut achiziționat + item achiziționat în aceeași întrebare
    (`luma dela` → `blue cups`), verificat nativ;
  - acțiune achiziționată + atribut + item într-o transformare de stare
    (`vrin`/`dral` cu `luma dela`);
  - două acțiuni achiziționate în secvență (`vrin` apoi `dral`), executate
    nativ pas cu pas (10 + 5 − 2 = 13).
- **Etapa 5 — combinații neîntâlnite**: owner nou `nora`, cantități/item-uri
  noi, combinații de suprafețe; suprafață necunoscută `flarg` în compoziție →
  `no_commitment`.
- **Etapa 6 — explicații verbale**: definiții explicite `kora means red`,
  `bela means cups`, `nira means gets` prin binding-ul 140 existent +
  calibrare nativă; probe noi și compuse (`kora bela`).
- **Probe cauzale**:
  - eliminarea din jurnalul de categorii a `dela`, `vrin`, `dral` → comportamentul
    afectat eșuează/abține, restul rămâne corect;
  - eliminarea din jurnalul de explicații a `kora`, `bela`, `nira` → probele
    care depind de alias abțin (fail-closed), restul rămâne corect.
- **Geometrie internă + leziuni**: se măsoară prototipurile din
  `ConceptMemory` (cosinus pairwise, medii within-action/object/attribute,
  rank efectiv) și se anulează în copii în memorie prototipurile `act:add`,
  `act:sub`, `obj:cup` pentru a observa efectul selectiv asupra probelor;
  checkpoint-ul istoric rămâne neatins.
- **Cold reload** în proces copil; jurnalele nu conțin chei de răspuns;
  11/11 native access; retention; 16 sidecare checkpoint; core istoric
  neschimbat; HRL frozen; apeluri HRL/planner pozitive.
- `capability_result=PARTIAL` (domeniu formal restrâns), `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-2\run.py --device cuda --out .\NEXUS-166A-2\runs\grounding-stage46-v1
```

Dacă folderul există, folosește `grounding-stage46-v2`. Nu antrenează nimic;
după rulare trimite `NEXUS-166A-2\runs\grounding-stage46-v1\REPORT.md`.
