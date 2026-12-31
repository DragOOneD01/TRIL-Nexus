# NEXUS-152A owner run guide

**Inventar read-only + design pentru semantic grounding**, fără antrenament,
fără inferență, fără modificare de ponderi/praguri/core, fără date GSM8K.

## Ce face

- scanează static modulele candidate (HRL/Frontier, 078–086 binding/quant,
  141–145 semantic probes, 147B-1 evidence planning/integrity, 090R1/R3
  reinterpretare, 149D abstention, 150 planner, 151 slot/verifier, 151A audit)
  și raportează simbolurile/așa-zisele interfețe reale;
- verifică ce markeri istorici apar efectiv în runtime-ul de certificare 151
  (confirmă absența HRL Binding/Frontier, quant086, 147 evidence planning,
  090 revision, external solvers; documentează că active-abstention schema și
  verificarea structurală există dar nu sunt semantic justification);
- validează prezența documentelor de design:
  - `SEMANTIC_GROUNDING_DESIGN.md` — schema dovezi + predicate J1–J8 + separarea
    propunere/justificare/execuție;
  - `EVAL_PROTOCOL.md` — set independent neobservat + contrast set
    „executabil dar nejustificat”, metrici/gate-uri, regula celor 50 expuse;
  - `RENE_REVIEW.md` — sinteza read-only a repo-ului lui René și ce folosim /
    ce nu folosim.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152A\inventory152a.py --out .\NEXUS-152A\runs\inventory-v1
```

Dacă folderul există, folosește `inventory-v2`. Nu antrenează și nu modifică
nimic istoric; după rulare trimite `NEXUS-152A\runs\inventory-v1\REPORT.md`.
Implementarea pilotului **NEXUS-152B** cere aprobare separată.
