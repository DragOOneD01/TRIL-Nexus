# NEXUS-167R11T4 owner run guide

**R11 Tier-4 — extinderea vocabularului semantic 1000 → 3000 concepte
grounded** peste lanțul înghețat, cu vocabular lexical de 3000 concepte de
cuvânt (1200 legacy Tier-3 păstrate exact + word types reale rămase din
corpusul licențiat + fill lexical sintetic transparent **doar dacă** pool-ul
licențiat nu ajunge; numărul e raportat onest) și curriculum semantic public
transparent — fără WordNet/Wiktionary/dicționare externe/rețea.

## Ce face

- **Extindere lexicală 1200 → 3000 concepte de cuvânt**: memoria de cuvinte R6
  (read-only) cu literele Stage L înghețate; primele 1200 cuvinte/concepte
  Tier-3 păstrate exact; restul din word types reale din train split-ul
  licențiat (toate cuvintele alfabetice rămase, lungimi 1–12), iar dacă nu
  ajung se completează transparent cu formе sintetice lexicale (raportate în
  `synthetic_fill_words`); jurnal `tier4-word-memory.json`.
- **Lexicon Tier-4** (`tier4-lexicon.json`): **3000 concepte grounded** — cele
  1000 mapări Tier-3 păstrate exact + 2000 noi cu atomi tipați opaci, extinzând
  toate cele 13 tipuri semantice; predare Academy în două faze
  (`legacy_refresh`, `tier4_extension`); conflict fail-closed, retragere +
  restaurare, cold reload.
- **Examene Tier-4 noi** (`exams167r11t4.py`, seed nou, ref-id-uri noi
  `t4p*`/`t4b*`, gold sealed): control structural 50, recall 3000, unseen 20,
  compoziție 250, bindings 120, afirmații true/false 100/100, raționament
  semantic 75 — **3715 itemi**.
- **Baseline separat**: runtime-ul înghețat Tier-3 1000-concepte evaluat pe
  exact aceleași itemi publici; măsoară câștigul 1000→3000; compatibilitate
  legacy Tier-3 (predicțiile grounded vechi identice; diferențele doar pe
  itemii unde cuvinte anterior ne-groundate devin acum cunoscute).
- **Metrici de scalare Tier3→Tier4**: vocabular 1200→3000, concepte
  1000→3000, bytes jurnale cuvinte/lexicon, timpi încărcare/achiziție/predict,
  latență/item, reload determinist, tracemalloc peak, VRAM `0/NA`.
- **Retenție**: Stage L/W/P/C/S/R10/R11 Tier-1/Tier-2/Tier-3 reexecutate
  read-only bit-identic; artefacte înghețate SHA-256 neschimbate; cold reload
  copil fără gold; integritate/lineage/core/access 11/11/retention; referință
  istorică Transformer 164B/166B read-only (fără head-to-head; task diferit;
  comparație matched la R169); fără surse externe/dicționare/rețea/
  antrenament/encoder neural/LLM; fără claim de descoperire a gramaticii;
  fără veto semantic; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T4\run.py --license-ack --out .\NEXUS-167R11T4\runs\tier4-semantic-v1
```

Dacă folderul există, folosește `tier4-semantic-v2`. După rulare trimite
`NEXUS-167R11T4\runs\tier4-semantic-v1\REPORT.md`.
