# NEXUS-147B-1 owner run guide

**Faza 1 (B1): unknown / dovezi insuficiente -> EvidenceNeed -> selecție HRL
Frontier -> achiziție mărginită -> reverificare nativă, plus ledger de
integritate `VERIFIED/UNVERIFIED/MISSING/INVALID`.**

Stack frozen NEXUS-136R4 + VM nativ + HRL Frontier frozen; fără antrenament,
fără LLM extern, fără internet. B2 (antrenament pentru competențe noi +
eventual provider internet) rămâne separată și se pregătește după rezultatul B1.

## Ce verifică

- **missing_world_fact**: întrebare fără inventar -> issue nativ -> need
  `missing_world_fact` -> HRL selectează -> fapt furnizat -> răspuns nativ
  verificat.
- **ambiguity_resolution**: `drem` partial `{blue, green}` -> need
  `distinguishing_observation` -> a doua observație -> `resolved_unique blue`
  + query corect.
- **unsupported_unknown**:
  - `aggregate_total` (`How many items in total?`) absent din schema nativă ->
    UNKNOWN onest + need `missing_native_operation`, fără aritmetică hardcodată;
  - categorie necunoscută `zup` -> `category_unknown` + need
    `category_evidence_request`, fără commit.
- **contradiction_resolution**: două dovezi contradictorii -> INVALID/conflict,
  fără răspuns -> retragere `ev-c2` -> stare VERIFIED -> răspuns nativ corect.
- **integrity fixtures**: VERIFIED, UNVERIFIED (hash/sursă), MISSING (referință
  absentă), INVALID (hash, claim, referință circulară, contradicție).
- **cold reload**: proces copil nou re-auditează ledger-ul și compară cu
  starea persistată.
- Gates: 16 sidecare, `core.unchanged()`, 11/11 access, retenție, HRL frozen.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-1\run.py --device cuda --out .\NEXUS-147B-1\runs\planning-v1
```

Dacă folderul există, folosește `planning-v2`.

## Ieșiri

`REPORT.md`, `summary.json`, `plans.json`, `ledger.json`,
`evidence-store.json`, `state-digest.json`, `cold-reload/summary.json`,
`inventory.json`, `native-access.json`, `diagnostics.jsonl`, `manifest.json`,
`results.zip`.

## Limite oneste

- B1 nu învață competențe noi: `aggregate_total` rămâne UNKNOWN; maparea
  limbajului natural către operații noi și antrenamentul sunt B2.
- Graph-ul candidaților de evidence needs rămâne cod harness transparent;
  selecția HRL nu e claim de superioritate.
- Fără CellBoundary code/dependency; doar principii, credit MIT notat.
- `promotion = NONE`; audit semantic uman în așteptare.
