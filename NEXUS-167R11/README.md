# NEXUS-167R11 owner run guide

**R11 Tier-1 — extinderea vocabularului semantic 24 → 100 concepte grounded**
peste lanțul înghețat L/W/P/C/S/R10, folosind **doar resursele deja licențiate**
(lanțul de word types ASDiv/MAWPS + curriculum semantic public transparent,
fără WordNet/Wiktionary/dicționare externe/rețea) — varianta 2 aleasă de tine,
cu referință istorică la baseline-ul Transformer și comparație directă cu
baseline-ul R9 24-concepte pe exact aceleași itemi.

## Ce face

- **Lexicon Tier-1** (`tier1-lexicon.json`): 100 concepte grounded; cele 24
  mapări R9 sunt păstrate exact; 76 concepte noi din aceleași 180 de cuvinte
  învățate primesc atomi semantici tipați opaci (entitate/obiect/proprietate/
  cantitate/acțiune) prin curriculum public în două faze Academy
  (`legacy_refresh`, `tier1_extension`); conflict fail-closed, retragere +
  restaurare, cold reload.
- **Examene Tier-1 noi** (`exams167r11.py`, gold sealed, ref-id-uri noi):
  control structural, recall 100 concepte, unseen/abstention, compoziție
  semantică, binding-uri între fraze, afirmații true/false, raționament
  semantic constrâns (reconstrucție/reparație unică + ambiguu/fără potrivire).
- **Baseline R9 24-concepte** pe exact aceleași itemi publici: măsoară
  câștigul de scalare 24→100; compatibilitate legacy (predicțiile grounded
  vechi rămân identice; diferențele apar doar unde cuvinte anterior
  ne-groundate devin acum cunoscute).
- **Metrici de scalare măsurate**: timp achiziție/încărcare/predict, bytes
  jurnal 24 vs 100, latență/item, reload predict, tracemalloc peak, VRAM
  `0/NA` (fără componentă neurală).
- **Referință istorică Transformer** (164B/166B, read-only): status/metrici/
  hash-uri în raport; **fără comparație head-to-head acum** (task diferit:
  evidence extraction pe întrebări reale vs examen semantic controlat);
  aceeași proveniență corpus/split/word-type păstrată pentru comparație
  matched la examenul final R169; Transformer nu e folosit la runtime.
- **Retenție**: Stage L/W/P/C/S reexecutate read-only bit-identic; baseline
  R10 100/100 păstrat; artefacte înghețate SHA-256 neschimbate; cold reload
  copil fără gold; integritate/lineage/core/access 11/11/retention; fără
  surse/dicționare externe/rețea/antrenament/encoder neural/LLM; fără claim
  de descoperire a gramaticii; fără veto semantic; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R11\run.py --license-ack --out .\NEXUS-167R11\runs\tier1-semantic-v1
```

Dacă folderul există, folosește `tier1-semantic-v2`. După rulare trimite
`NEXUS-167R11\runs\tier1-semantic-v1\REPORT.md`.
