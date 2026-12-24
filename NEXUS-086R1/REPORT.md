# NEXUS-086R1 — Reluarea rulării oprite în prima sesiune

Rularea NEXUS-086 `1797858655106228100` a salvat jurnalul primei sesiuni și registrul dovezilor. S-a oprit în proba cantitativă imediat următoare. Inventarul gol a fost transmis ca tuplu din interfața de predicție, iar compunerea a încercat să îl extindă ca listă. Eroarea originală este `AttributeError: 'tuple' object has no attribute 'extend'`. NEXUS-086 nu a ajuns să genereze jurnalul final cerut de consolă.

R1 normalizează contextul într-o listă mutabilă înainte de compunere. Afișează eroarea lucrătorului direct în raport dacă o etapă eșuează. La pornirea consolei fără jurnal final, indică raportul disponibil.

Cu `--resume`, R1 verifică jurnalul și registrul sigilat din rularea oprită. Reia evaluarea celor trei demonstrații de transfer rămase neconfirmate. Pentru ele, verificarea nativă a identificat că interpretarea inversă ar consuma mai mult decât inventarul inițial certificat. R1 tratează explicit această contradicție în achiziție. Alte motive de neexecutare rămân incertitudini. Rezultatele acestei reevaluări și toate ieșirile ulterioare se salvează în NEXUS-086R1.

Achiziție și examen, de la starea salvată:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-086R1\run.py --mode research --device cuda --resume
```

Consolă:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-086R1\run.py --mode interactive --device cuda
```

Pragurile de contact, retenția și separarea custodelui rămân cele din NEXUS-086. Varianta R1 a fost verificată static. Rularea și validarea modelului rămân la proprietar.
