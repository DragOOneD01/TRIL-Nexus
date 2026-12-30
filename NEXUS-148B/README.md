# NEXUS-148B owner run guide

**Primul baseline extern: GSM8K diagnostic zero-shot. Fără antrenament, fără
LLM, fără acces la split-ul de test, fără solver specific de benchmark.**

## Comanda (o linie, folder nou, descarcă oficial train.jsonl)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-148B\run.py --device cuda --allow-download --out .\NEXUS-148B\runs\gsm8k-v1
```

Dacă ai deja `train.jsonl` oficial local, înlocuiește `--allow-download` cu
`--data C:\path\train.jsonl` (fără rețea). Dacă folderul există, folosește
`gsm8k-v2`.

## Ce face

- descarcă / citește `train.jsonl` oficial GSM8K (7473 rânduri), salvează
  SHA-256 + metadate; nu atinge `test.jsonl`;
- selectează determinist 50 probleme diagnostice (sortate după SHA-256-ul
  întrebării) — excluse din viitorul antrenament;
- fișierul trimis rutelor conține doar `id` + `question`; gold-ul rămâne
  separat evaluator-only;
- rulează două rute existente în procese izolate:
  - `nexus136r4` — frozen concept model parse + native probe;
  - `nexus090r4` — open-vocabulary dialogue, sesiune nouă per problemă;
- score exact numeric (`#### <număr>`), fără LLM judge; per caz se salvează
  status (`verified_answer`/`abstained`/`parse_failure`/`route_error`), motiv,
  latență, RAM/VRAM;
- raport onest de stadiu: solve %, abstention %, defalcare eșecuri, Wilson 95%,
  resurse; fără prag de promovare; `promotion = NONE`.

## Limite

- Ne așteptăm la scor foarte mic/zero — TRIL nu are încă solver integrat de
  word-problems; asta este exact baseline-ul autentic căutat.
- Nu ajustăm TRIL ca să treacă testul; Academy va antrena competențe generale
  din material independent.
- Licență/citare GSM8K în `THIRD_PARTY_NOTICES_ADDENDUM.md`; verifică upstream
  LICENSE înainte de redistribuire.

După rulare trimite `NEXUS-148B\runs\gsm8k-v1\REPORT.md` și
`diagnostic-results.json`.
