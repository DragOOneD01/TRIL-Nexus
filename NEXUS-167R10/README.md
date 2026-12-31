# NEXUS-167R10 owner run guide

**Stage R10 — examen diagnostic integrat L/W/P/C/S**, pe runtime-ul înghețat
NEXUS-167R9, fără prag de promovare, ca baseline pentru educația lingvistică
următoare (R11+).

## Ce face

- Rulează **~100 de probleme noi** (seed independent, ref-id-uri structurale
  noi `rp*`/`rb*`, cuvinte unseen/ungrounded noi, verificate ca disjuncte de
  payload-urile publice R9) și le atribuie pe categorii de eșec:
  - **D1 lexical unknown**: cuvânt necunoscut → abstinență așteptată;
  - **D2 known-word semantic gap**: cuvânt cunoscut în R6 dar fără intrare în
    lexiconul semantic R9 → abstinență așteptată (separă lipsa semnificației
    de raționament);
  - **D3 semantic claims**: afirmații semantice adevărate/false → verificare;
  - **D4 semantic composition**: structuri noi ierarhice/bind/variante →
    arbore semantic exact;
  - **D5 semantic reasoning**: reconstrucție/reparație constrânsă semantic,
    unic vs ambiguu/fără potrivire;
  - **D6 structural control**: compoziție structurală R8 (control).
- Produce **taxonomie de eșec + atribuire pe strat** (Stage W lexical,
  Stage S lexicon/claims/composition/reasoning, Stage L/W/P/C structural).
- **Fără prag de promovare**: `capability_result=DIAGNOSTIC_ONLY`,
  `status=DIAGNOSTIC_COMPLETE` dacă gate-urile de protocol/integritate trec
  (nu în funcție de scor), `provenance_status=VERIFIED`, `promotion=NONE`.
- **Baseline pentru R11**: scrie `diagnostic-baseline.json` cu seed, metrici,
  taxonomie, atribuire, hash-uri înghețate.
- **Retenție**: L/W/P/C/S reexecutate read-only pe examenele publice
  originale (predicții bit-identice); artefacte înghețate SHA-256 neschimbate;
  reload proaspăt al lanțului înghețat determinist; fără tuning/antrenament/
  intrări semantice noi; fără antrenament/encoder neural/adaptor extern/LLM/
  rețea; integritate/lineage/core/access 11/11/retention; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R10\run.py --license-ack --out .\NEXUS-167R10\runs\diagnostic-v1
```

Dacă folderul există, folosește `diagnostic-v2`. După rulare trimite
`NEXUS-167R10\runs\diagnostic-v1\REPORT.md`.
