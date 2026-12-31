# NEXUS-167R11T3 owner run guide

**R11 Tier-3 — extinderea vocabularului semantic 500 → 1000 concepte
grounded** peste lanțul înghețat, cu extindere lexicală din corpusul licențiat
ASDiv/MAWPS (target 1200 concepte de cuvânt: 600 legacy Tier-2 păstrate + 600
word types reale noi; minim 400 noi dacă pool-ul e mai mic) și curriculum
semantic public transparent — fără WordNet/Wiktionary/dicționare externe/
rețea.

## Ce face

- **Extindere lexicală**: memoria de cuvinte R6 (read-only) cu literele Stage L
  înghețate; primele 600 cuvinte/concepte Tier-2 păstrate exact; cuvinte reale
  noi din train word types primesc concepte 600+; jurnal
  `tier3-word-memory.json`.
- **Lexicon Tier-3** (`tier3-lexicon.json`): **1000 concepte grounded** — cele
  500 mapări Tier-2 păstrate exact + 500 noi cu atomi tipați opaci: extensii
  entități/obiecte/proprietăți/cantități/acțiuni + relații/categorii/stări/
  contexte + tipuri noi `process`, `attribute`, `modifier`, `frame`; predare
  Academy în două faze (`legacy_refresh`, `tier3_extension`); conflict
  fail-closed, retragere + restaurare, cold reload.
- **Examene Tier-3 noi** (`exams167r11t3.py`, seed nou, ref-id-uri noi
  `t3p*`/`t3b*`, gold sealed): control structural 40, recall 1000, unseen 25,
  compoziție 150, bindings 80, afirmații true/false 60/60, raționament
  semantic 50 — **1465 itemi**.
- **Baseline separat**: runtime-ul înghețat Tier-2 500-concepte evaluat pe
  exact aceleași itemi publici; măsoară câștigul 500→1000; compatibilitate
  legacy (predicțiile grounded Tier-2 rămân identice; diferențele doar pe
  itemii unde cuvinte anterior ne-groundate devin acum cunoscute).
- **Metrici de scalare Tier2→Tier3**: vocabular 600→~1200, concepte 500→1000,
  bytes jurnale cuvinte/lexicon, timpi încărcare/achiziție/predict, latență/
  item, reload determinist, tracemalloc peak, VRAM `0/NA`.
- **Retenție**: Stage L/W/P/C/S/R10/R11 Tier-1/Tier-2 reexecutate read-only
  bit-identic; artefacte înghețate SHA-256 neschimbate; cold reload copil
  fără gold; integritate/lineage/core/access 11/11/retention; referință
  istorică Transformer 164B/166B read-only (fără head-to-head; task diferit;
  comparație matched la R169); fără surse externe/dicționare/rețea/
  antrenament/encoder neural/LLM; fără claim de descoperire a gramaticii;
  fără veto semantic; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T3\run.py --license-ack --out .\NEXUS-167R11T3\runs\tier3-semantic-v1
```

Dacă folderul există, folosește `tier3-semantic-v2`. După rulare trimite
`NEXUS-167R11T3\runs\tier3-semantic-v1\REPORT.md`.
