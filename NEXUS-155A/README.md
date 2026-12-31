# NEXUS-155A owner run guide

**Antrenare îmbunătățită local (fără Colab): tokenizare cuvânt/caracter + rețetă
clasică de transformer seq2seq, pe același split real ca 154A/153CR3R1.**

## Ce schimbă față de 153CR3R1

- **Tokenizer nou** `tokenizer155a.py`: cifrele și cuvintele-număr devin un
  singur token `<num>` (potrivit extracției transparente `quantities151`);
  cuvintele frecvente sunt tokeni întregi, OOV cade pe caractere; vocabularul
  se construiește **doar din train**.
- **Model nou de la zero** (nu warm-start pe vocabular char): `CharMathSeq2Seq`
  token-level, `dim=192, heads=4, layers=3, ff=512, dropout=0.2` (~2M
  parametri, în bugetul GTX 1060 6 GB).
- **Rețetă clasică**: AdamW + warmup 300 pași + cosine decay, weight decay
  0.01, label smoothing 0.05, gradient clipping 1.0, early stop pe dev exact
  cu patience 6 evaluări și restore la cel mai bun checkpoint; implicit 6000
  pași.
- Runtime neschimbat: extracție transparentă cantități, verificare sloturi,
  planner pas-cu-pas cu rollback/acord nativ, abținere activă; calibrare de
  siguranță doar pe dev (`greșite <= corecte`, altfel abținere totală).
- Aceleași date ca 154A: split real salted `NEXUS-153CR3`, exposed-50
  (regresie), SVAMP (regresie observată). Fără SVAMP challenge/GSM8K în
  antrenament; fără test oficial; fără LLM extern; fără Colab/cloud.
- Raportare onestă: `capability_result` este `PARTIAL`/`FAIL`, nu `PASS`;
  gate-urile `True` înseamnă doar protocol/integritate; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-155A\run.py --device cuda --license-ack --out .\NEXUS-155A\runs\token-recipe-v1
```

Dacă folderul există, folosește `token-recipe-v2`. Opțional `--steps 10000`
pentru mai mulți pași sau `--skip-svamp` (gate-ul SVAMP va fi false). După
rulare trimite `NEXUS-155A\runs\token-recipe-v1\REPORT.md`.
