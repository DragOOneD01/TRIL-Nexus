# NEXUS-093 — Comunicare și cunoaștere de sine

Din rădăcina TRIL-Nexus, pornește preflight-ul pe CUDA. Acesta verifică opt obiective tipizate și transportul invers înainte de optimizare.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-093\run.py --mode preflight --device cuda --out .\NEXUS-093\runs\preflight-v1
~~~

Comanda completă pregătește seturile, verifică preflight-ul, rulează o singură traiectorie cu replay și deschide examenul într-un proces rece. Bugetul maxim este de 2048 de actualizări. Dacă ai rulat deja preflight-ul separat, poți adăuga opțiunea --prepared cu calea .\NEXUS-093\runs\preflight-v1\prepared.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-093\run.py --mode all --device cuda --updates 2048 --out .\NEXUS-093\runs\pilot-v1
~~~

## Conversație

Ambele moduri scriu diagnosticul complet pe disc. Consola afișează doar conversația, cu detalii opționale prin --debug. Folosește o ieșire nouă la fiecare pornire. Pentru redeschiderea aceleiași conversații, indică directorul jurnalului anterior cu --session.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-093\run.py --mode interactive --route native --device cuda --fit-dir .\NEXUS-093\runs\pilot-v1 --out .\NEXUS-093\runs\contact-native-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-093\run.py --mode interactive --route integrated --device cuda --fit-dir .\NEXUS-093\runs\pilot-v1 --out .\NEXUS-093\runs\contact-integrated-v1
~~~

Detaliile de arhitectură și dependențele fixate sunt în [HANDOFF.md](HANDOFF.md). Preflight-ul și experimentul rămân de executat local.
