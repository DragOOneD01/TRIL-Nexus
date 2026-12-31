# NEXUS-167R11-AUDIT owner run guide

**Audit read-only înainte de extinderea vocabularului semantic (R11+)**, după
baseline-ul R10 `DIAGNOSTIC_COMPLETE` (100/100 pe interfețele controlate).

## Ce face

- Verifică lanțul înghețat R9/R10 + artefactele baseline R10 (status, gate-uri,
  totaluri 100/100, hash-urile artefactelor părinte înregistrate).
- Confirmă starea curentă: 180 concepte de cuvânt învățate + 24 intrări în
  lexiconul semantic tipat; lanțul R6→R7→R8→R9 înghețat.
- Inventariază local surse/licențe candidate sub `external/` doar după
  nume/dimensiuni (fără text brut, fără rețea/download).
- Scrie `DESIGN_R11_SCALING.md`: reguli seriei (retenție obligatorie,
  scalabilitate măsurată — timp achiziție, RAM, VRAM 0/NA până la aprobare
  neurală, dimensiune jurnal, latență, cold reload —, fără contaminarea
  examenelor pe lemma/sense/synset, fără substituirea cogniției), politică
  surse/licențe (WordNet permissiv + atribuire; Wiktionary CC BY-SA cu
  atribuire/share-alike de verificat; corpusuri educaționale licențiate cu
  `--license-ack`; fără scraping necontrolat), plan pe trepte
  24→100→500→1000→3000 ca țintă experimentală cu criterii de oprire
  pre-registrate, cerințe pe fiecare treaptă (splits separate, provenance/
  conflict/retragere/cold reload, separare lexic vs semantică vs sens,
  polisemie/abstinență, contribuție/ablații, retenție) și non-obiective
  explicite (fără claim de descoperire a gramaticii — 168-AUDIT rămâne separat
  înainte de R12; fără LLM/răspunsuri din dicționar/veto semantic/arhitectură
  nouă fără aprobare separată).
- Read-only: fără antrenament/inferență/rețea/download/text brut/arhitectură
  nouă; `capability_result=INVENTORY_ONLY`, `provenance_status=VERIFIED`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11-AUDIT\audit.py --out .\NEXUS-167R11-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-167R11-AUDIT\runs\audit-v1\REPORT.md` și
`NEXUS-167R11-AUDIT\runs\audit-v1\DESIGN_R11_SCALING.md`.
