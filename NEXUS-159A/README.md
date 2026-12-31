# NEXUS-159A owner run guide

**Diagnostic plafon ~70%: capacitate mică vs mare vs augmentare lexicală din
enunțuri reale, cu train exact vs dev exact.**

## Ce testează

Toate armele folosesc același split ca 158A (`salt=NEXUS-158A`) — deci
rezultatele sunt direct comparabile cu 158AR1 (best dev 69.1%):

1. **`small_plain`** — model mic (`dim=96, heads=4, layers=2, ff=192`) pe
   train real;
2. **`large_plain`** — capacitatea 158A (`dim=192, heads=4, layers=3,
   ff=512`) pe train real;
3. **`large_aug`** — model mare + augmentare lexicală din enunțuri reale:
   duplicăm rândurile de train cu tokenizare char-fallback deterministă pentru
   25% din tipurile de cuvinte din vocabular (aceeași ortografie, aceleași
   caractere, același program țintă; fără șabloane noi, fără schimbări
   semantice).

Fiecare armă loghează la fiecare evaluare:
`step, lr, train_loss, train_exact_sample, dev_exact, dev_loss, stopped`;
la final se calculează `train_exact_full` pe rândurile originale de train.
Asta arată dacă modelul memorează train-ul (gap mare train vs dev) sau dacă
capacitatea/datele sunt limita.

Runtime pre-René 151 păstrat: extracție transparentă cantități, verificare
sloturi, planner pas-cu-pas, abținere activă. Calibrare dev-only pe precizie
(implicit >=0.85). Se evaluează sealed (regresie comparativă; deja observat în
158A), exposed-50 și SVAMP observat pentru fiecare armă. Fără antrenament pe
SVAMP/GSM8K, fără test oficial GSM8K, fără LLM extern, fără Colab/cloud;
`capability_result = PARTIAL/FAIL`; `promotion = NONE`. **Toate logurile de
antrenament sunt în `REPORT.md` și `summary.json`.**

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-159A\run.py --device cuda --license-ack --out .\NEXUS-159A\runs\plateau-v1
```

Dacă folderul există, folosește `plateau-v2`. Opțional `--steps 6000`,
`--arms small_plain,large_plain,large_aug` (implicit toate). După rulare
trimite `NEXUS-159A\runs\plateau-v1\REPORT.md`.
