# NEXUS-167R9 owner run guide

**Stage S — strat semantic bounded peste fundația structurală Stage C (R8)
înghețată**, conform auditului aprobat `NEXUS-167R9-AUDIT`.

## Ce face

- **Lexicon semantic grounded separat** (`semantic-lexicon.json`): 24 concepte
  de cuvânt învățate în R6 primesc atomi semantici tipați
  (`entity/object/quantity/action`) printr-un curriculum public cu proveniență
  (`evidence`); conflict fail-closed, consistent, retragere + restaurare,
  cold reload. Fără lookup pe spelling, fără cuvinte în clar în jurnal.
- **Compoziție semantică peste structurile R8 înghețate**: arborele structural
  (frunze de frază, grupuri ordonate, bind-uri între fraze) este mapat în
  arbore semantic tipat; combinații noi, bind semantic între fraze, variante
  de majuscule; abstinență dacă semantica unui cuvânt lipsește.
- **Examene S0–S4** (`exams167r9.py`, inputuri publice separate de gold):
  - S0 control structural R8 (ambele brațe);
  - S1 recall lexic semantic + abstinență pe concepte ne-groundate/necunoscute;
  - S2 compoziție semantică pe structuri noi + bindings + variante;
  - S3 verificare afirmații semantice (acceptare adevărat / respingere fals /
    abstinență nerezolvat);
  - S4 reconstrucție unică și reparație selectivă constrânse semantic vs
    abstinență ambiguu/fără potrivire (structural ambiguu prin construcție;
    cerința semantică dezambiguizează).
- **Măsurarea separată a contribuției**: `with_semantic` vs `structure_only`
  (baseline fără strat semantic) + ablații cauzale `lexicon_lesion`
  (retragerea intrărilor entity/object/quantity → scade S1/S2, S0 rămâne) și
  `no_semantic_bind` (bind semantic dezactivat → scade S2 bindings).
- **Praguri Stage S** (`STAGE_S_FLOORS`): S0 `0.95` ambele brațe; S1 recall/
  unseen `0.95`; S2 compoziție `0.95`, bindings/variants `0.90`; S3
  true/false/unresolved `0.90`; S4 reconstruct/repair unique `0.90`,
  abstention `0.90`; câștiguri vs structure-only `>=0.50`; false-accept
  `<=0.05`.
- **Retenția tuturor competențelor anterioare**: Stage L/W/P/C reexecutate
  read-only pe examenele publice originale (predicții bit-identice) +
  artefacte înghețate SHA-256 neschimbate; auditul părinte verificat.
- **Cold reload** ambele brațe fără gold; conflict/retraction probe
  fail-closed; integritate/lineage/core/access 11/11/retention; fără
  antrenament/encoder neural/adaptor extern/LLM; fără claim de descoperire a
  gramaticii; semantica nu are drept de veto; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R9\run.py --license-ack --out .\NEXUS-167R9\runs\stage-s-semantics-v1
```

Dacă folderul există, folosește `stage-s-semantics-v2`. După rulare trimite
`NEXUS-167R9\runs\stage-s-semantics-v1\REPORT.md`.
