# NEXUS-167 owner run guide

**Curriculum secvențial pe limbaj real: L (litere) → W (cuvinte → ConceptMemory)
→ P (fraze simple) → C (fraze compuse), cu reguli Academy și control pentru
principiul „competență dobândită → competență nouă”.**

## Etapele

1. **L — litere/ortografie**
   - se construiește vocabularul de cuvinte reale din întrebările ASDiv/MAWPS
     train (doar train; split determinist 90% train / 10% held-out word types);
   - `CharOrthography` învață denoising pe caractere mascate;
   - se evaluează acuratețea pe litere mascate din cuvinte reale held-out;
   - encoder-ul de caractere se îngheață și devine competența reutilizată în W.

2. **W — cuvinte → ConceptMemory**
   - `WordConceptModel`: token embeddings pentru cuvinte reale + caracteristici
     din encoder-ul L (înghețat) → proiecție învățată token→ConceptMemory;
   - ConceptMemory are 19 concepte silver derivate din ecuații/evidence tokens:
     operații, root-op, roluri used/distractor, buckets cantități/relații,
     goal quantity/computed;
   - antrenare multi-label BCE pe train; masterizare dev micro-F1/macro-F1;
   - encoder-ul W se îngheață pentru P/C.

3. **P — fraze simple**
   - subsetul „simple phrase” = întrebări train cu număr de relații ≤ prag
     ales doar pe train;
   - `PhraseConceptSeq2Seq` folosește memoria înghețată din W și antrenează
     doar decoder-ul pe grafuri 157A;
   - Academy-style safe-step: evaluare dev, rollback la `best_state` și
     înjumătățire LR la regresie; prag dev simple extraction/end2end.

4. **C — fraze compuse**
   - pornește din checkpoint-ul P; antrenează pe întrebările compuse (relații
     > prag) cu **25% replay** din frazele simple P + **KL(softmax/2)** și
     **cosine hidden distillation** către teacher-ul P înghețat;
   - păstrează un floor de safe-history pe frazele simple; rollback + LR
     halving la regresie compusă sau încălcarea floor-ului;
   - evaluare finală: dev/sealed extraction + end-to-end, exposed-50 și SVAMP
     ca regresie observată (nu antrenament/selecție).

## Controale René

- **no-letters Stage W**: aceeași arhitectură W, dar caracteristicile L sunt
  zero → se compară micro-F1 dev cu W principal (câștig raportat onest).
- **no-words Stage P**: același decoder P, dar encoder-ul W este random și
  înghețat → se compară extraction exact dev simple cu P principal.
- Reutilizarea structurală este garantată prin îngheţarea L→W→P și prin
  replay/retention în C; câștigurile empirice sunt raportate separat, fără a
  fi ascunse dacă sunt zero/negative.

## Comparație 164B

- Același split/corpus/runtime ca 164B (`salt=NEXUS-158A`) pentru comparație
  matched; 164B este baseline-ul non-staged.
- `sealed_eval` a fost deja observat în linia 164B → split comparativ
  controlat, nu seal nou. SVAMP/exposed-50 = regresie observată; testul oficial
  GSM8K rămâne sigilat.
- `capability_result=PARTIAL` sau `FAIL`, `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167\run.py --device cuda --license-ack --out .\NEXUS-167\runs\staged-real-v1
```

Dacă folderul există, folosește `staged-real-v2`. După rulare trimite
`NEXUS-167\runs\staged-real-v1\REPORT.md`.
