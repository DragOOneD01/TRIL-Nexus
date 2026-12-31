# NEXUS-169A owner run guide

**R169-A — examen nativ independent mai greu** pe runtime-ul înghețat
`NEXUS-167R12R1` (generator / verificator public / selector HRL Frontier
înghețat, nemodificat). Este doar brațul A (sintetic); comparația matched pe
limbaj real cu Transformer 164B/166B rămâne pentru R169-B.

## Ce testează

- **H1 — combinații ținute afară** (12): nume/obiecte/cantități noi și
  inversare de direcție în cadrele învățate `gave`/`received`.
- **H2 — compoziție multi-eveniment** (8): propoziții cu două evenimente;
  după cum e construit runtime-ul R12R1, se așteaptă să nu poată compune
  (abstention) — eșec de capabilitate, nu de protocol.
- **H3 — ambiguitate/context** (12): observație ambiguă `quen` (trebuie
  abstention), conflict pe `plim` (nu trebuie păstrat tacit commitment-ul
  vechi), context `vorn` red/blue cu sens condiționat de context.
- **H4 — actualizare contrafactuală/restaurare** (8): aceeași suprafață
  `brix` cu direcție schimbată (remapare sau abstention sigură) + restaurare.
- **H5 — achiziție necunoscute** (12): două verbe necunoscute `plim`,`torg`
  (înainte de observație → abstention; după observații → reutilizare pe nume/
  obiecte/cantități noi) + construcție nouă pasivă length-7.
- **H6 — false-accept guards** (12): cantități/obiecte invalide, token
  distractor în plus, sloturi lipsă.
- **Total 64 de itemi** cu gold sealed; fără text brut third-party.

## Ce face

- Verifică lanțul înghețat, R12R1, auditul 169 și cele 63 de hash-uri de
  artefacte părinte; rulează descoperirea de bază cu HRL Frontier înghețat
  (CPU implicit; config/hash-uri/apeluri înregistrate), apoi protocolul de
  observații/conflict/retragere/restaurare pe runtime-ul R12R1 read-only.
- Rulează **controalele obligatorii**: hand-coded schema (H1), selection-only
  fixed-list (H1), random/shuffled, language-only, ablații de rol, ablația
  fără observație pe H5.
- Separă clar **protocol gates** (integritate, retenție, cold reload,
  controale, zero fabricație) de **capability mastery** pe categorii; godul
  evaluatorului nu intră în public/runtime.
- Retenție bit-identică L/W/P/C/S/R10/R11 Tier-1/2/3/4 + R12R1; artefacte
  înghețate SHA-256 neschimbate; lineage/core/checkpoints/native-access/
  retention; fără antrenament/encoder neural/adapter extern/LLM extern/rețea/
  solver extern/text brut; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169A\run.py --out .\NEXUS-169A\runs\r169a-hard-native-v1
```

Dacă folderul există, folosește `r169a-hard-native-v2`. Implicit HRL rulează
pe CPU; opțional poți adăuga `--device cuda`. După rulare trimite
`NEXUS-169A\runs\r169a-hard-native-v1\REPORT.md`.

**Notă:** ne așteptăm ca runtime-ul actual să nu satureze acest examen;
scorurile pe categorii sunt rezultatul cinstit căutat. `capability_result`
poate fi `PARTIAL`/`FAIL` chiar cu `protocol_gates_all_true=True`.
