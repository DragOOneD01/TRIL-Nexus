# NEXUS-161A owner run guide

**Faza 1 din planul de integrare 136R4: audit read-only al curriculum-ului
concept/pointer pentru matematică + schema de interfață. Fără antrenament,
fără inferență, fără metrici SVAMP/GSM8K.**

## Ce verifică

Pe corpusul real aprobat ASDiv/MAWPS (`train.csv`, split `salt=NEXUS-158A`,
excludere exposed-50):

- câte rânduri au o singură operație binară la rădăcină
  (`add/sub/mul/div` cu două sloturi de cantitate distincte) — potrivite pentru
  arhitectura 136R4 `Factor136` (concept operation + pointer queries, fără
  decoder seq2seq);
- distribuția operațiilor pe train/dev/sealed;
- fezabilitatea pointerilor: pentru fiecare operand, span-ul transparent al
  cantității din `quantities151.extract_quantity_details` se mapează la un token
  unic din enunț (pozițiile stânga/dreapta, fără text brut stocat);
- statistici lungime tokeni (mean/p90/max) și câte rânduri intră în
  `max_len=96` propus;
- câte rânduri sunt multi-step/altele (rămân pentru fazele 2/3);
- schema conceptelor propuse: operații, pointer queries, contract runtime
  nativ (compose → slot verification → stepwise VM execution → abstention).

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-161A\audit161a.py --license-ack --out .\NEXUS-161A\runs\concept-audit-v1
```

Dacă folderul există, folosește `concept-audit-v2`. Nu antrenează și nu
modifică nimic; după rulare trimite `NEXUS-161A\runs\concept-audit-v1\REPORT.md`.
Dacă `pointer_ready_rate` e bună și există suficiente rânduri single-op, următorul
pas aprobat separat este **162A**: pilotul de model concept-grounded
(operație + pointeri cantități + compunere nativă).
