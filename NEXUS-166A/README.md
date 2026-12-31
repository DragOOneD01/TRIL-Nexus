# NEXUS-166A owner run guide

**Faza 0: audit read-only al interfețelor + design pentru Native Cognitive
Language Grounding (limbajul ca ipoteze/reprezentări în interiorul TRIL, nu
translator extern transformer/parser). Fără antrenament, fără inferență, fără
LLM extern, fără GSM8K.**

## Ce verifică

- ancore cognitive existente: `Factor136` + `ConceptMemory` + `HRLAdapter`
  (136R3/136R4), checkpoint `direct-frozen` (100% cold exam);
- buclă lexicală/memorie/episoade: `binding139/140`, `induce143`, 144B/145B/146,
  jurnal + cold reload;
- HRL/native: `nexus021r1` 8 contracte + Composer/graph, Frontier/relational
  selectors, quant086, slot/planner 151, sinteza nativă 157A;
- bazele anterioare: 163AR1 structured 100% vs raw, 164A HRL A–D identice,
  164B silver evidence (~90% schema valid, ~60–66% exact, end-to-end ~51–61%);
- designul etapelor 1–6 + intervenții cauzale + metrici de acceptare în
  `DESIGN_166A.md`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A\audit166a.py --out .\NEXUS-166A\runs\arch-audit-v1
```

Dacă folderul există, folosește `arch-audit-v2`. Read-only; după rulare trimite
`NEXUS-166A\runs\arch-audit-v1\REPORT.md`. Dacă toate check-urile sunt verzi,
următorul pas aprobat separat este **166A-1** (experimentul de ancorare
lingvistică în bucla HRL/VM/memorie). **165A** rămâne comparație ulterioară
pentru dovezile 164B dacă vrem.
