# NEXUS-168-AUDIT owner run guide

**Audit read-only înainte de R12** (descoperirea structurilor semantice/
lingvistice), după ce lanțul L/W/P/C/S/R10/R11 Tier-1..4 a ajuns la 3000
concepte grounded (fără fill sintetic).

## Ce face

- Verifică lanțul înghețat Tier-4/Tier-3: status, gate-uri, mastery,
  promotion, hash-urile artefactelor părinte înregistrate; consemnează
  scaling-ul Tier-4 și metadata (3000 concepte grounded, 0 fill sintetic).
- Inventariază read-only mecanismele existente de descoperire/abstracție/
  ipoteze/selecție/dovezi: 124, 128R1/128R3, 144B/145B, 156A, 157A, 152B,
  163? (nu), 090R1, 166A/166A-4, fundația semantică Tier-4.
- Scrie `DESIGN_R12_DISCOVERY.md`:
  - avertismentul central: **descoperire != selecție**; separare obligatorie
    **generator / selector HRL-Frontier / verificator nativ**; raportare
    separată pentru fiecare; interzis să includem în generator schema țintă
    (`gave -> transfer(...)`) sau lista de construcții;
  - domeniu bounded propus: mini-lume de evenimente transfer/inventar cu
    stări observabile înainte/după + propoziții publice peste tokeni
    învățați; transfer pe nume/obiecte/cantități noi; parafrază
    (`gave` vs `received`) de descoperit fără regulă furnizată; cuvânt
    necunoscut + `evidence_need`/investigație activă; contradicție/retractare;
    cold reload/reutilizare;
  - controale obligatorii: hand-coded schema baseline, selection-only,
    random/shuffled states, language-only, ablations cauzale, Transformer
    separat (fără achiziție nativă; comparație matched R169);
  - metrici separate: generator/selector/verifier/false-commit/abstention/
    evidence_need/transfer/paraphrase/unknown-word reutilizare/retragere/
    retenție L/W/P/C/S/R10/R11; `promotion=NONE`;
  - non-obiective explicite: fără gramatică hardcodată/semantic switchboard,
    fără LLM extern/agent/solver extern, fără internet necontrolat, fără
    antrenament/dependență nouă fără aprobare separată, fără veto semantic.
- Read-only: fără antrenament/inferență/rețea/text brut/arhitectură nouă;
  `capability_result=INVENTORY_ONLY`, `provenance_status=VERIFIED`,
  `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-168-AUDIT\audit.py --out .\NEXUS-168-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-168-AUDIT\runs\audit-v1\REPORT.md` și
`NEXUS-168-AUDIT\runs\audit-v1\DESIGN_R12_DISCOVERY.md`.
