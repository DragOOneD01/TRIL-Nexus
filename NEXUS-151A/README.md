# NEXUS-151A owner run guide

**Audit read-only al NEXUS-151** — fără antrenament, fără inferență, fără
modificarea ponderilor/pragurilor/core-ului, fără acces la testul GSM8K.

## Ce verifică auditul

- traseul complet al celor 30 de cazuri GSM8K diagnostice acceptate
  (1 corect + 29 greșite): predicatele de certificare, semnături, sloturi
  folosite/nefolosite, încredere, planner;
- de ce verificatorul 151 a confundat validitatea structurală/executabilă cu
  validitatea semantică;
- calibrarea de încredere (prag 0,80, plafon, greșeli acceptate pe dev);
- inventarul competențelor istorice efectiv apelate în runtime-ul 151 față de
  gate-urile din `run.py`;
- punctul exact în care o ipoteză neuronală devine răspuns certificat;
- avertisment: cele 50 de probleme diagnostic GSM8K au fost observate și nu
  mai sunt un set unseen; următoarea evaluare independentă trebuie să folosească
  probleme neobservate; testul oficial rămâne sigilat.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-151A\audit151.py --out .\NEXUS-151A\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. Nu modifică nimic în 151 sau în
artefactele istorice. După rulare trimite `NEXUS-151A\runs\audit-v1\REPORT.md`.
