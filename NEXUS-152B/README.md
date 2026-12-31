# NEXUS-152B owner run guide

**Pilot bounded de justificare semantică**: grafuri publice de dovezi + predicate
J1–J8 + contrast set „executabil dar nejustificat” + probe de gap + armă
proposal cu modelul frozen 151 filtrat de justificare.

## Ce face

- generează un set independent proaspăt de probleme și **grafuri publice de
  dovezi** (entități, cantități, roluri, relații, obiectiv, distractori,
  conflicte) — fără gold/answers în inputul runtime-ului;
- **contrast set**: candidați structural-valizi/executabili dar semantic
  greșiți (operație greșită, operand/rol greșit, obiectiv greșit, distractor,
  wrap nejustificat) — justificatorul trebuie să-i respingă;
- **gap probes**: dovezi lipsă (cantitate lipsă, relație lipsă, obiectiv lipsă,
  conflict) → abținere activă cu `evidence_need`, fără răspuns;
- **armă proposal** (implicit): modelul frozen NEXUS-151 slot151.pt propune
  candidați beam; fiecare candidat trece prin justificator; se acceptă doar
  `JUSTIFIED` + execuție nativă; checkpoint-urile rămân read-only;
- **limită declarată**: 152B este component pilot cu evidence graphs publice;
  extragerea dovezilor din limbaj natural brut nu e încă implementată; cele 50
  de probleme GSM8K diagnostic NU sunt folosite; testul oficial rămâne sigilat.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152B\run.py --device cuda --out .\NEXUS-152B\runs\grounding-v1
```

Dacă folderul există, folosește `grounding-v2`. Opțional `--skip-proposal`
pentru doar componenta de justificare (gate-urile de proposal vor fi false).
După rulare trimite `NEXUS-152B\runs\grounding-v1\REPORT.md`.
