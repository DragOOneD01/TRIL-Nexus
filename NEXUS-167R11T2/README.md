# NEXUS-167R11T2 owner run guide

**R11 Tier-2 — extinderea vocabularului semantic 100 → 500 concepte grounded**
peste lanțul înghețat, cu extindere lexicală din corpusul licențiat
ASDiv/MAWPS (600 concepte de cuvânt: 180 legacy păstrate + 420 word types
reale noi) și curriculum semantic public transparent — fără WordNet/
Wiktionary/dicționare externe/rețea.

## Ce face

- **Extindere lexicală**: memoria de cuvinte (clasa R6 read-only) cu literele
  Stage L înghețate; primele 180 cuvinte/concepte R6 păstrate exact; 420
  cuvinte reale noi din train word types primesc concepte 180..599; jurnal
  `tier2-word-memory.json`.
- **Lexicon Tier-2** (`tier2-lexicon.json`): **500 concepte grounded** —
  cele 100 mapări Tier-1 păstrate exact + 400 noi cu atomi tipați opaci:
  entități/obiecte/proprietăți/cantități/acțiuni extinse + tipuri noi
  `relation`, `category`, `state`, `context`; predare Academy în două faze
  (`legacy_refresh`, `tier2_extension`); conflict fail-closed, retragere +
  restaurare, cold reload.
- **Examene Tier-2 noi** (`exams167r11t2.py`, seed nou, ref-id-uri noi
  `t2p*`/`t2b*`, gold sealed): control structural 30, recall 500, unseen 20,
  compoziție 100, bindings 60, afirmații true/false 40/40, raționament
  semantic 40 (reconstrucție/reparație unică + ambiguu/fără potrivire).
- **Baseline separat**: runtime-ul înghețat Tier-1 100-concepte evaluat pe
  exact aceleași itemi publici; măsoară câștigul 100→500; compatibilitate
  legacy (predicțiile grounded Tier-1 rămân identice; diferențele doar pe
  itemii unde cuvinte anterior ne-groundate devin acum cunoscute).
- **Metrici de scalare Tier1→Tier2**: vocabular 180→600, concepte 100→500,
  bytes jurnale cuvinte/lexicon, timpi încărcare/achiziție/predict, latență/
  item, reload determinist, tracemalloc peak, VRAM `0/NA`.
- **Retenție**: Stage L/W/P/C/S/R10/R11 Tier-1 reexecutate read-only
  bit-identic; artefacte înghețate SHA-256 neschimbate; cold reload copil
  fără gold; integritate/lineage/core/access 11/11/retention; referință
  istorică Transformer 164B/166B read-only (fără head-to-head; task diferit;
  comparație matched la R169); fără surse externe/dicționare/rețea/
  antrenament/encoder neural/LLM; fără claim de descoperire a gramaticii;
  fără veto semantic; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11T2\run.py --license-ack --out .\NEXUS-167R11T2\runs\tier2-semantic-v1
```

Dacă folderul există, folosește `tier2-semantic-v2`. După rulare trimite
`NEXUS-167R11T2\runs\tier2-semantic-v1\REPORT.md`.
