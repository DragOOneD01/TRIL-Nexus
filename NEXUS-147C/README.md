# NEXUS-147C owner run guide

**Audit read-only de reproducibilitate + validitate a gate-urilor / gate
families, cu control negativ și addendumul de credite CellBoundary.**

## Ce face

- **Reproducibility audit** pe run-urile 145B-R1, 146R2, 147B-1, 147B-2R1:
  - verifică hash-uri de manifest, snapshot-uri/digest-uri, jurnale vs
    arm-results;
  - recalculează metrici unde există date brute (de ex. T2 exam din lista de
    cazuri, ledger B1 din evidence-store, query/stage checks 145B/146R2, raw
    internet hashes din cache);
  - unde predicțiile per-caz nu sunt persistate (ex. T1 adjudicator) marchează
    explicit `UNVERIFIABLE`, nu PASS;
  - statusuri: `MATCH`, `MISMATCH`, `MISSING`, `UNVERIFIABLE`.
- **Negative controls**: metrică alterată, hash alterat, fișier lipsă,
  ne-verificabil — selfcheck că auditul le prinde.
- **Gate validity**:
  - mapare gate → familie (`provenance_integrity`, `network_infrastructure`,
    `process_early_stop`, `synthetic_behavior_t1`,
    `native_extension_implementation`, `template_behavior_t2`);
  - audit de suprapunere vocabular/template T2 train vs exam;
  - verdicte: T1 „competență din internet” `NOT_SUPPORTED_BY_GATES` (rule
    comparator 1.0, etichete sintetice), T2 `SCOPED_PARTIAL`, early stop și
    network provenance `SUPPORTED_SCOPED`;
  - listă de gap-uri + cerințe de pre-registrare pentru claim-uri viitoare.
- **Credite**: `THIRD_PARTY_NOTICES_ADDENDUM.md` pentru principiile CellBoundary
  (MIT, revizia menționată `c5b0a640`); fără cod copiat/dependență.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147C\run.py --out .\NEXUS-147C\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. Nu necesită GPU, rețea sau model.

## Ieșiri

`REPORT.md`, `REPRODUCIBILITY.md`, `reproducibility.json`,
`GATE_VALIDITY.md`, `gate-validity.json`, `summary.json`, `manifest.json`,
`results.zip`.
