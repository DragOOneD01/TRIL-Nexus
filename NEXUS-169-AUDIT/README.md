# NEXUS-169-AUDIT owner run guide

**Audit read-only + design pentru R169** (evaluare independentă mai grea și
comparație matched separată cu referințele istorice Transformer 164B/166B),
după ce R12R1 a trecut toate cele 52 de query-uri dar s-a dovedit un pilot
saturat: hand-coded 1.0, selection-only 1.0, remove-one 1.0.

## Ce face

- Verifică lanțul înghețat: R12R1 status/gates/mastery/promotion + cele 61 de
  hash-uri de artefacte părinte înregistrate; păstrează run-ul R12 eșuat
  (`synth120`) ca istoric; verifică Tier-4, Tier-3, auditul 168, referințele
  164B/166B.
- Documentează explicit **saturația R12**: toate blocurile 1.0, baseline-urile
  hand-coded/selection-only 1.0, remove-one 1.0; role ablations 0.0. Deci R12
  validează separarea protocolului și retenția, nu descoperire grea sau
  semantică generală.
- Inventariază read-only componentele și sursele disponibile: runtime/examene/
  controale R12, runtime/examene Tier-4, evidence157a, intrările/sumarile
  Transformer 164B/166B (referință read-only), căile/licența SVAMP/ASDiv/MAWPS,
  exposed-50 (doar prezență/hash; fără text brut third-party în artefacte),
  directorul extern tire0011.
- Scrie `DESIGN_R169_HARDER_EVAL.md`:
  - split-uri compoziționale ținute afară (systematicitate, combinații
    reținute, inversare direcție, compoziție imbricată, distractor);
  - ambiguitate/context și interpretări multiple cu dovezi active și
    abstention sigur;
  - transfer în mai mulți pași, contrafactuale, contradicții, retrageri,
    consecințe recalculate, observații parțiale;
  - achiziție de forme necunoscute multiple, dovezi zgomotoase/contradictorii,
    `evidence_need` activ, reutilizare pe nume/obiecte/cantități noi;
  - zgomot/distractori/insuficiență și urmărire false-accept;
  - armă separată de evaluare pe limbaj real: split-ul licențiat ASDiv/MAWPS
    existent + SVAMP observed + exposed-50, cu comparație matched față de
    Transformer 164B/166B read-only; official GSM8K test rămâne sealed;
  - controale obligatorii (runtime-uri înghețate R9/Tier-4/R12R1, hand-coded,
    selection-only, random/shuffled, language-only, ablații cauzale, referințe
    Transformer separate), metrici pe categorii, stop criterion pentru
    saturație, sealed exam, `promotion=NONE`.
- Read-only: fără antrenament/inferență/rețea/text brut/arhitectură nouă;
  `capability_result=INVENTORY_ONLY`, provenance `VERIFIED`, promotion `NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169-AUDIT\audit.py --out .\NEXUS-169-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-169-AUDIT\runs\audit-v1\REPORT.md` și
`NEXUS-169-AUDIT\runs\audit-v1\DESIGN_R169_HARDER_EVAL.md`.
