# NEXUS-147D owner run guide

**B2 revizuit cu observabilitate completă + gate validity: T1 cu ablație
„fără internet” și rule baseline netrivial, T2 cu formulări naturale ținuute
deoparte și zero suprapunere exactă train–exam.**

## Ce rezolvă față de B2R1

- persistă predicțiile/feature-urile per-caz T1 și predicțiile/cazurile T2;
  metricile sunt recalculate din fișierele salvate (fără `UNVERIFIABLE`);
- T1: etichete din politică ponderată pe provideri (rule majority ≠ etichetă);
  ablație fără internet (feature-urile de provider zeroizate); baseline rule
  raportat;
- T2: formulări naturale ținuute deoparte; standard train/dev/exam pe combinații
  diferite culoare–item; zero texte identice train–examen; audit de overlap
  exact + token coverage raportat;
- pre-registrare scrisă înainte de achiziție/antrenament;
- păstrează: gateway R1 cu pacing/retry, ledger/provenance, early stop pe dev,
  `aggregate_total` versionat, retenția și integritatea istorică.

## Comanda (o linie, folder nou, cu internet)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147D\run.py --device cuda --live --out .\NEXUS-147D\runs\d-v1
```

Dacă folderul există, folosește `d-v2`. Fără `--live` sau `--snapshot-dir`
refuză; snapshot replay: `--snapshot-dir .\NEXUS-147D\runs\d-v1\internet-cache`
în folder nou (provenance `UNKNOWN`).

## Limite oneste

- T1 rămâne contract sintetic de trust peste date reale de provider — nu adevăr
  web; gate validity cere în continuare etichete independente în viitor.
- T2 rămâne vocabular închis + template-uri/parafraze mânuite; nu NLU open-domain.
- `promotion = NONE`; audit semantic uman în așteptare.
- CellBoundary creditat în `NEXUS-147C/THIRD_PARTY_NOTICES_ADDENDUM.md`; fără
  cod copiat.

După rulare trimite `NEXUS-147D\runs\d-v1\REPORT.md`.
