# NEXUS-158A owner run guide

**Revenire la linia pre-René (direct slot-program) + învățăm limbajul real al
profesorilor (ASDiv/MAWPS train), nu șabloanele noastre. SVAMP = doar audit/
regresie observată, niciodată antrenament sau selecție.**

## Ce face

1. **Audit de distribuție read-only** (`audit158a.py`):
   - compară curriculum-ul nostru sintetic 151 cu corpusul real ASDiv/MAWPS
     train și cu SVAMP observat;
   - raportează OOV față de vocabularul train real, lungimi, distribuția
     numărului de cantități, distribuția operațiilor, acoperirea semnăturilor
     151 pe rânduri reale și cuvintele distinctive SVAMP vs sintetic;
   - salvează `audit-distribution.json` (fără text brut de întrebări).
2. **Curriculum din limbaj real**: split salted nou `NEXUS-158A` din
   `train.csv` (ASDiv/MAWPS; `--license-ack`), excludere exposed-50; tokenizer
   hibrid cuvânt/caracter built **doar din train** cu `min_freq=1` și `<num>`
   pentru cifre/cuvinte-număr.
3. **Model direct slot-program pre-René**: `CharMathSeq2Seq` token-level nou
   de la zero (`dim=192, heads=4, layers=3, ff=512, dropout=0.2`), rețetă
   clasică (AdamW + warmup/cosine, weight decay, label smoothing, grad clip,
   early plateau stop + restore best); runtime frozen 151: extracție
   transparentă cantități, verificare sloturi, planner pas-cu-pas cu
   rollback/acord nativ, abținere activă.
4. **Calibrare pe precizie pe dev** (`calibration158a.py`): pragul care
   maximizează răspunsurile corecte acceptate cu **precizie >= 0.85** (implicit;
   configurabil `--min-precision`), altfel abținere totală — mai sigur decât
   vechiul `wrong <= correct` care lăsa 66 greșeli pe dev / 81 pe sealed.
5. **Evaluare**: sealed nou (o singură dată după freeze), exposed-50 regresie,
   SVAMP observat regresie; raport complet cu **toate logurile de antrenament**
   în `REPORT.md` și `summary.json`; gate-uri integritate/lineage/core/access/
   retenție; `capability_result = PARTIAL/FAIL` (niciodată PASS pentru
   protocol); `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-158A\run.py --device cuda --license-ack --out .\NEXUS-158A\runs\real-teacher-v1
```

Dacă folderul există, folosește `real-teacher-v2`. Opțional `--steps 9000`
sau `--min-precision 0.90` (mai conservator). După rulare trimite
`NEXUS-158A\runs\real-teacher-v1\REPORT.md` (conține auditul, toate logurile de
antrenament și rezultatele).
