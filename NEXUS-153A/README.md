# NEXUS-153A owner run guide

**Audit read-only pentru date reale de limbaj matematic + protocol de evaluare
independentă.** Fără descărcare automată, fără antrenament, fără inferență,
fără acces la testul oficial GSM8K.

## Ce face

- scanează `external/real-datasets/<name>/` (gitignored) sau `--datasets-dir`;
- extrage JSON/JSONL/XML (inclusiv formatul SVAMP/ASDiv), raportează număr
  înregistrări, duplicate normalizate, rată de parsare a răspunsurilor, prezența
  LICENSE/README, hash-uri fișiere;
- verifică overlap exact normalizat cu:
  - nlsynth 151, eval/gap 152B, eval 152C;
  - cele 50 de probleme GSM8K diagnostic expuse (doar referință de
    contaminare; nu se atinge testul oficial);
- validează documentele: `REAL_EVAL_PROTOCOL.md`, `DATASET_CANDIDATES.md`,
  `PLAN_153B.md`.

## Pregătire opțională a unui dataset real (SVAMP, licență MIT)

Dacă aprobi folosirea SVAMP ca set real de evaluare (vezi
`DATASET_CANDIDATES.md`; nu se comite în repo — `external/` e gitignored):

```powershell
git clone --depth 1 https://github.com/arkilpatel/SVAMP "F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP"
```

## Comanda de audit (o linie, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153A\audit153a.py --out .\NEXUS-153A\runs\real-audit-v1
```

Dacă folderul există, folosește `real-audit-v2`. Fără dataset prezent,
auditul rulează și raportează `dataset_present=False` cu instrucțiuni.
După rulare trimite `NEXUS-153A\runs\real-audit-v1\REPORT.md`. Antrenamentul
real și baseline-ul sealed intră în **NEXUS-153B** cu aprobare separată.
