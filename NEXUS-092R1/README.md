# NEXUS-092R1 — Curriculum adaptiv și replay

Vezi [auditul](AUDIT.md) pentru punctul de plecare și interpretarea pilotului 092. Comenzile pornesc din rădăcina TRIL-Nexus. Fiecare director de ieșire este nou.

## Audit, antrenament și examen

Comanda completă pregătește partițiile, reconstruiește expunerea 092, rulează diagnosticul declarațiilor, antrenează cele trei brațe până la 4096 de actualizări fiecare și pornește examenul într-un proces separat. Etapele salvează checkpointuri la 128, 256, 512, 1024, 2048 și 4096.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode all --device cuda --updates 4096 --out .\NEXUS-092R1\runs\pilot-v1
~~~

Pentru verificarea auditului înainte de antrenament, folosește aceste două comenzi în ordine.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode prepare --device cuda --out .\NEXUS-092R1\runs\audit-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode all --device cuda --updates 4096 --prepared .\NEXUS-092R1\runs\audit-v1\prepared --out .\NEXUS-092R1\runs\pilot-v1
~~~

## Continuare deterministă

Prima comandă se oprește după un antrenament de 2048 de actualizări. A doua pornește de la checkpointurile fiecărui braț, folosind aceeași partiție, aceeași sămânță și aceeași politică salvată, apoi rulează examenul rece.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode train --device cuda --updates 2048 --prepared .\NEXUS-092R1\runs\audit-v1\prepared --out .\NEXUS-092R1\runs\stage-2048-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode all --device cuda --updates 4096 --prepared .\NEXUS-092R1\runs\audit-v1\prepared --resume .\NEXUS-092R1\runs\stage-2048-v1 --out .\NEXUS-092R1\runs\continuation-v1
~~~

Dacă sesiunea a fost întreruptă, argumentul --resume-step selectează un jalon deja salvat în directorul indicat prin --resume. Păstrează același director --prepared și alege o ieșire nouă.

## Contact în engleză

Modul nativ arată propunerea și rezultatul Frontier condiționat. Modul integrat folosește verificarea, fallback-ul istoric și jurnalul conversației. Alege directorul de antrenament final prin argumentul fit-dir.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode interactive --route native --device cuda --fit-dir .\NEXUS-092R1\runs\pilot-v1 --out .\NEXUS-092R1\runs\contact-native-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092R1\run.py --mode interactive --route integrated --device cuda --fit-dir .\NEXUS-092R1\runs\pilot-v1 --out .\NEXUS-092R1\runs\contact-integrated-v1
~~~

Fișierele centrale sunt summary.json, REPORT.md, sampling-history.json, learning-curves.csv, diagnostics.jsonl și results.zip. Arhiva include sursa R1 și 092, partițiile, evaluările și checkpointurile produse. Pragurile sunt diagnostice. Examenul uman independent și orice promovare necesită dovezi ulterioare.
