# NEXUS-167R9-AUDIT owner run guide

**Audit read-only înainte de stratul semantic**, după ce lanțul L→W→P→C
(R5R4 → R6 → R7 → R8) a trecut. Nu implementează semantica încă: inventariază
componentele semantice/grounding existente, verifică lanțul înghețat și
gap-ul de semantică din R6/R7/R8, și propune un design bounded Stage-S pentru
aprobarea ta.

## Ce verifică / produce

- Statusurile și hash-urile lanțului înghețat L/W/P/C + artefactele părinte
  înregistrate în R8 (`recorded_parent_hashes_ok`).
- Inventar read-only al componentelor existente: 151 VM/quantities, 152B
  grounding, 157A evidence/synthesis, 166A/166A-4 ConceptMemory, 166B
  projection, 167 concepte silver, 156A sinteză abstracții, 128R1 Frontier,
  R8 structure runtime.
- Gap semantic: jurnalele R6/R7/R8 au doar ID-uri opace/structuri explicite,
  fără câmpuri semantice; nu există punte semantică directă către R8.
- `DESIGN_SEMANTIC_LAYER.md`: propunere bounded Stage-S (lexicon semantic
  grounded separat, compoziție semantică peste structurile R8 înghețate,
  verificare nativă/observabilă, măsurarea separată a contribuției cu brațe
  structure-only vs structure+semantic vs leziune/ablație, retenția
  L/W/P/C, examene S1–S6 propuse, non-obiective explicite: fără gramatică
  hardcodată, fără LLM extern, fără semantică ca veto).
- Read-only: fără antrenament/inferență/rețea/text brut/arhitectură nouă;
  `capability_result=INVENTORY_ONLY`, `provenance_status=VERIFIED`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R9-AUDIT\audit.py --out .\NEXUS-167R9-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-167R9-AUDIT\runs\audit-v1\REPORT.md` și
`NEXUS-167R9-AUDIT\runs\audit-v1\DESIGN_SEMANTIC_LAYER.md`.
