# NEXUS-083R2-ACADEMY

Rulează din rădăcina TRIL-Nexus. Comenzile sunt pentru rularea ta locală. Directorul de corpus poate fi reluat. Pilotul și antrenamentul intensiv pornesc în directoare noi. Pentru resume se reutilizează directorul întrerupt. Bugetele inițiale sunt lot 6, 192 actualizări per braț și 4.096 maximum intensiv, cu evaluare la 48, respectiv 128. Throughput-ul real se raportează după pilot.

1. Descărcare, pregătire și sigilarea examenului final.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-ACADEMY\run.py --mode prepare --corpus .\NEXUS-083R2-ACADEMY\local-corpus-v1
~~~

2. Baseline și comparația limitată.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-ACADEMY\run.py --mode compare --device cuda --corpus .\NEXUS-083R2-ACADEMY\local-corpus-v1 --run .\NEXUS-083R2-ACADEMY\runs\pilot-v1 --updates 192 --batch 6 --eval-every 48
~~~

3. Continuare, dacă pilotul salvează INTENSIVE_READY.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-ACADEMY\run.py --mode intensive --device cuda --corpus .\NEXUS-083R2-ACADEMY\local-corpus-v1 --pilot .\NEXUS-083R2-ACADEMY\runs\pilot-v1 --run .\NEXUS-083R2-ACADEMY\runs\intensive-v1 --updates 4096 --batch 6 --eval-every 128
~~~

4. Reluarea antrenamentului intensiv.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-ACADEMY\run.py --mode resume --device cuda --corpus .\NEXUS-083R2-ACADEMY\local-corpus-v1 --pilot .\NEXUS-083R2-ACADEMY\runs\pilot-v1 --run .\NEXUS-083R2-ACADEMY\runs\intensive-v1 --updates 4096 --batch 6 --eval-every 128
~~~

Pentru reluarea pilotului folosește comanda 2 cu --mode resume și păstrează restul argumentelor.

5. Evaluarea finală lingvistică, cognitivă și de retenție.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-ACADEMY\run.py --mode final --device cuda --corpus .\NEXUS-083R2-ACADEMY\local-corpus-v1 --training .\NEXUS-083R2-ACADEMY\runs\intensive-v1 --pilot .\NEXUS-083R2-ACADEMY\runs\pilot-v1 --run .\NEXUS-083R2-ACADEMY\runs\final-v1 --batch 6
~~~

Corpusul folosește Gutenberg pentru engleză naturală și UD English PUD pentru diagnosticul gramatical. Disponibilitatea bibliografică și declarațiile licențelor au fost verificate. Descărcarea și numărătorile reale sunt consemnate prin prepared.json după pregătirea locală. [Project Gutenberg](https://www.gutenberg.org/policy/permission.html) · [UD English PUD, CC BY-SA 3.0](https://universaldependencies.org/treebanks/en_pud/)

Păstrează final_exam/custodian separat de intrarea autonomă. Arhiva măsurată se creează în final-v1 după evaluare. Conține etaloanele din procesul evaluator, deci rămâne un artefact de raportare.
