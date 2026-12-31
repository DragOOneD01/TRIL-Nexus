# NEXUS-160A owner run guide

**Audit read-only al arhitecturii pre-seq2seq (136R4 / 144B / 145B-R1 / 146R2)
și plan de integrare în linia de matematică. Fără antrenament, fără inferență,
fără GSM8K, fără LLM extern.**

## Ce verifică

- modelul `Factor136` din `NEXUS-136R3/model136.py` + fixul `NEXUS-136R4`:
  transformer **encoder** pe tokeni de cuvinte + `ConceptMemory` +
  pointer queries + `HRLAdapter`, **fără decoder seq2seq**;
- checkpoint-urile 136R4 (16 `.pt` + sidecar SHA), inclusiv
  `direct-frozen/step-2048.pt` SHA `32540e...`;
- rapoartele/summary-urile 136R4 (100% cold exam toate 4 arm-urile),
  144B (buclă diagnostic cu HRL/Frontier/VM/memorie/cold reload, 0 training),
  145B-R1 și 146R2 (`PASS/VERIFIED`, tot pe direct-frozen, 0 training);
- lanțul istoric disponibil pentru reutilizare (HRL composer/Frontier,
  binding/address/cognition, quant086, access/revision 090, evidence planning
  147, active abstention 149D, planner 150, slot runtime 151);
- contrastul cu succesorii seq2seq 149C/149FR1/150/151/155A/158A/159A
  (transformer encoder-decoder, fără ConceptMemory/HRLAdapter în calea de
  răspuns).

## Rezultate

`NEXUS-160A\runs\arch-audit-v1\REPORT.md` conține:
- toate check-urile (așteptate `True`),
- inventarul modulelor + SHA-256,
- dovada 100% / 144B / 145B / 146,
- comparația de arhitectură,
- planul de integrare pe faze și riscurile cunoscute (144A/152A: enumerarea
  ipotezelor încă în harness Python, Frontier cap 16 / BFS-dominated, memoria
  lexicală în JSON harness).

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-160A\audit160a.py --out .\NEXUS-160A\runs\arch-audit-v1
```

Dacă folderul există, folosește `arch-audit-v2`. Nu antrenează și nu modifică
nimic; după rulare trimite `NEXUS-160A\runs\arch-audit-v1\REPORT.md`.
