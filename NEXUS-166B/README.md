# NEXUS-166B owner run guide

**Învățare efectivă a embedding-urilor + proiecției token→ConceptMemory pe
cuvinte reale, cu validare pe limbaj real ASDiv/MAWPS.**

## Ce antrenează

Model nou, izolat, de la zero (`ConceptMemorySeq2Seq`, scară bounded ca 164B):
- tokenizer real 155A (vocabular din train-only, cuvinte + fallback caractere);
- **token embeddings învățate** pentru cuvintele reale;
- **TokenConceptProjection**: starea contextuală a fiecărui token real este
  proiectată printr-un query învățat prin attention cosinus într-o
  **ConceptMemory cu 48 de prototipuri învățate**; contextul de concepte este
  fuzionat rezidual în memoria encoder-ului înainte de decoder;
- decoder-ul prezice graful de dovezi silver 157A (ROLES/REL/GOAL/ANSWER)
  derivat din ecuațiile de antrenare; pierderea include un mic regularizator de
  diversitate/ortogonalitate pentru prototipuri;
- optimizator AdamW + warmup/cosine + weight decay + label smoothing + gradient
  clipping; early-stop/best-restore doar pe dev; fără LLM extern.

## Validare pe limbaj real

- **Split matched cu 164B**: `salt=NEXUS-158A`, același `train.csv` ASDiv/MAWPS
  (2070 train / 233 dev / 271 sealed), aceeași schemă de dovezi 157A, același
  runtime nativ 157A synthesis → 152B J1–J8 → 151/VM, aceeași calibrare
  dev-only și aceleași metrice.
- **dev** și **sealed**: extraction (schema/roluri/relații/goal/exact) +
  end-to-end (correct/wrong/abstentions/accuracy).
- **exposed-50** și **SVAMP**: regresie observată, **nu** antrenament/selecție.
- **Testul oficial GSM8K**: sigilat, neaccesat.
- **comparație directă 164B**: aceleași split/corpus/runtime, tabel cu delta
  pentru dev/sealed/exposed-50/SVAMP; se notează explicit că sealed a fost deja
  observat în linia 164B (comparație controlată, nu seal nou).
- Notă: 164B = seq2seq fără ConceptMemory; 166B = același backbone + proiecție
  ConceptMemory învățată. Diferența măsoară contribuția ConceptMemory în cadrul
  acestui protocol bounded.

## ConceptMemory diagnostics + integritate

- statistici agregate pe dev: entropie attention, max weight, concepte active,
  rank efectiv prototipuri, cosinus off-diagonal, temperatură, residual scale;
- delta L2 de la inițializare pentru prototipuri / query / token embeddings
  (dovada că parametrii au fost efectiv antrenați);
- verificare reload checkpoint pe subset dev determinist;
- lineage 149FR1/150/151 neschimbat, 136R4 checkpoint integrity, core istoric
  neschimbat, 11/11 native access, retention; `capability_result=PARTIAL` sau
  `FAIL` (nu PASS), `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166B\run.py --device cuda --license-ack --out .\NEXUS-166B\runs\conceptmemory-real-v1
```

Dacă folderul există, folosește `conceptmemory-real-v2`. Implicit:
`steps=5000`, `num-concepts=48`, `batch=32`, `lr=0.0008`, `min-precision=0.85`.
După rulare trimite `NEXUS-166B\runs\conceptmemory-real-v1\REPORT.md`.
