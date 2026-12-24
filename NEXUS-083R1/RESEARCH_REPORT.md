# NEXUS-083R1 · Corecția intervențiilor în activări

Rularea NEXUS-083 din 20 decembrie a fost oprită de aserțiunea CUDA din
atribuirea cu indexare avansată. Hook-ul Academy copia un vector de rol într-o
selecție de poziții, iar kernelul a primit dimensiuni incompatibile la
expandare. În R1, hook-ul validează dimensiunile, clonează tensorul și copiază
vectorul separat în fiecare poziție țintă.

Hook-ul este activ numai în timpul propunerii engleză → cadre. Este scos
înaintea compoziției native și a traducerii inverse. Astfel, intervenția de
la encoderul traducătorului nu modifică direct procesul de formulare a
răspunsului. R1 reutilizează checkpointurile, cazurile sigilate,
condițiile comparative și diagnosticul nativ 019R1 din NEXUS-083.

Am verificat 12 cazuri cu tensori PyTorch pe CPU, inclusiv lățimile Academy
și 081, stări necontigue și poziții multiple, precum și un caz cu poziție în
afara limitelor. Toate cele 100 de trasee de intervenție au fost parcurse cu
componente simulate, cu verificarea demontării hook-ului înainte de compoziție
și traducere inversă. Au fost verificate 157 de fișiere istorice și 30 de
artefacte directe din versiunea anterioară. Rularea integrată CUDA rămâne la
proprietar. Faza H rămâne condiționată de dovezile experimentale.

Din rădăcina TRIL-Nexus:

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R1\run.py --device cuda --mode interventions --checkpoint 081R3-R1-progressive
```

Rezultatele și arhiva rulării apar sub `NEXUS-083R1/runs/`. Dacă diagnosticul
nativ 019R1 eșuează ulterior, fișierul intervențiilor semantice deja încheiate
rămâne salvat, iar rezumatul marchează rularea ca blocată.
