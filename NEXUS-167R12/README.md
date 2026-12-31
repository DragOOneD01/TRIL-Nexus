# NEXUS-167R12 owner run guide

**R12 — descoperire boundedă a structurii semantice/lingvistice** într-o
mini-lume grounded de transfer/inventar, conform designului din
`NEXUS-168-AUDIT/runs/audit-v1/DESIGN_R12_DISCOVERY.md`, cu separare explicită
**generator / selector HRL Frontier / verificator nativ** și cu toate
baseline-urile/controalele obligatorii.

## Ce face

- **Generator generic** peste primitive observabile declarate
  (`lose`/`gain`/`object`/`quantity` extrase din stările publice before/after):
  enumeră alinieri poziționale injective; **nu** conține lexeme sau tabela
  gramaticii țintă.
- **Verificator nativ/observabil**: rulează fiecare ipoteză pe observațiile
  publice before/after; fără gold în runtime.
- **Selector HRL Frontier înghețat** (pattern candidat-local 128R1/128/126):
  reachability către goal-urile observațiilor publice; candidații care ating
  toate goal-urile sunt păstrați nonexclusiv; tie-urile sunt păstrate; fără
  fallback Python în rularea owner-ului; hash-urile checkpoint-urilor HRL și
  numărul de apeluri sunt înregistrate.
- **Domeniu bounded**: 3 experiențe primare `X gave Y N objects` cu inventare
  publice before/after; 3 experiențe parafrază `Y received N objects from X`
  cu inventare publice (fără regulă de parafrază furnizată); transfer heldout
  pe nume/obiecte/cantități noi; echivalență parafrază; verb necunoscut →
  `no_commitment` + `evidence_need`; după observația publică se achiziționează
  schema de suprafață nouă și se reutilizează pe nume/obiecte/cantități noi;
  conflict fail-closed; retragere → fără commitment; restaurare; observații
  insuficiente/ambigue fail-closed; cold reload din jurnal.
- **Controale obligatorii**: baseline hand-coded schema; baseline
  selection-only cu listă fixă de candidați (izolează selecția de generație);
  control random/shuffled states (nu comite); language-only (nu inventează
  evenimente, abstention + evidence_need); ablații cauzale pe roluri, pe
  experiențe (remove-all / remove-one) și pe dovada pentru cuvânt necunoscut;
  referință istorică Transformer 164B/166B read-only (fără head-to-head;
  comparația matched rămâne R169).
- **Retenție/integritate**: L/W/P/C/S/R10/R11 Tier-1/2/3/4 reexecutate
  read-only bit-identic; artefacte înghețate SHA-256 neschimbate; hash-urile
  părinte înregistrate; lineage/core/checkpoints/native-access/retention;
  fără antrenament/encoder neural/adapter extern/LLM extern/rețea/solver
  extern/text brut third-party; bounded discovery only, nu claim de gramatică
  generală; fără veto semantic; `promotion=NONE`; `capability_result=PARTIAL`
  doar dacă mastery gates trec, altfel `FAIL`; gate-uri de protocol separate;
  audit semantic uman pending.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R12\run.py --out .\NEXUS-167R12\runs\r12-discovery-v1
```

Dacă folderul există, folosește `r12-discovery-v2`. Implicit HRL rulează pe
CPU; opțional poți adăuga `--device cuda` dacă vrei pe GTX 1060. După rulare
trimite `NEXUS-167R12\runs\r12-discovery-v1\REPORT.md`.
