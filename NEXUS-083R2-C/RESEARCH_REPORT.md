# NEXUS-083R2-C · Cartografie lingvistică relațională

Faza B a validat efectul cauzal al muchiilor orientate în trei contexte. Faza C măsoară ce informație relațională păstrează checkpointul Academy R13 înghețat, înainte de aliniere sau execuție din text. Folosim `Context.encode` din implementarea istorică E1, cu captură la embeddingul lexical, intrarea combinată, blocurile contextuale, normele finale și media utilizată de 081. Activările păstrează ordinea și aparițiile distincte.

## Material și controale

Setul are 512 texte în study, 128 în dev și 256 în exam, grupate în cvartete. Fiecare cvartet exprimă două semnificații în câte două formulări. Formulările schimbă ordinea mențiunii sursei și destinației. În cazurile compuse se schimbă și ordinea propozițiilor despre muchii. Cele două semnificații au exact același inventar de tokeni în cadrul fiecărei formulări. Numele și construcțiile sunt distincte între partiții. Etichetele, muchiile și pozițiile rolurilor sunt sigilate separat.

Cele patru axe schimbă sursa, destinația, direcția sau continuitatea unui traseu pe două hopuri. La două hopuri, sursa celei de-a doua muchii coincide cu destinația primei doar în una dintre interpretări. Corpusul folosește adrese lingvistice sintetice și contraste de conectivitate. Nu include încă examen uman sau interpretarea autonomă a obiectivelor.

## Cum se citește rezultatul

- **Acces fără marcaje de rol:** media globală și stările ordonate în patru segmente sunt comparate cu inventarul lexical fără ordine și cu aceleași segmente la embeddingul lexical. Măsurăm dacă parafraza e mai apropiată decât contrastul redactat în cealaltă formulare. Separat, comparăm parafraza cu contrastul din aceeași formulare. Egalitățile se raportează explicit și valorează jumătate la precizia de alegere pereche.
- **Poziții furnizate evaluatorului:** măsurăm sursa, destinația și secvența rolurilor celor două muchii în pozițiile de referință, fără să le trimitem encoderului. Cosinusul dintre deplasările de contrast arată cât de asemănătoare sunt schimbările în cele două formulări.
- **Capete neuronale native:** măsurăm acoperirea și precizia candidaților ENTITY produși fără marcaje. Pe două hopuri comparăm scorul ARG_OF către predicatul propriu cu cel către predicatul celeilalte muchii, folosind poziții de referință numai în evaluator. Capetele istorice nu au o etichetă dedicată pentru capătul sursă sau destinație al unei muchii.

Raportăm rezultatele pe axe, straturi și partiții. Niciun strat nu este ales pe baza examenului și nu se ajustează nicio pondere. Rezultatul este un diagnostic al reprezentărilor. Execuția cognitivă din engleză și rolurile descoperite autonom sunt măsurate în fazele ulterioare.

## Rulare

Din rădăcina TRIL-Nexus:

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-C\run.py --device cuda --mode phase-c
```

Rezultatele includ activările fiecărei partiții, `linguistic_geometry.json`, `summary.json`, `integrity.json` și `report.zip` într-un director nou sub `NEXUS-083R2-C/runs/`. Rularea integrată aparține proprietarului.

Verificarea tehnică a folosit toate cele 896 de texte, cu un encoder simulat și procesul evaluator real. Am verificat cele 224 de cvartete, identitatea inventarului lexical, pozițiile aparițiilor și valorile martorului lexical în examen. Nu s-au obținut din această verificare scoruri pentru checkpointul Academy. Faza C rămâne în așteptarea rulării proprietarului.
