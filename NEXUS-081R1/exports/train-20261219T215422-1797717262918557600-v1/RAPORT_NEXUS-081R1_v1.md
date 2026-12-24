# TRIL-Nexus · Raport NEXUS-081R1

NEXUS-081R1 a încheiat toate cele 128 de actualizări ale pilotului bidirecțional pe CUDA. Checkpointul de la pasul 128 a fost selectat pe setul de dezvoltare. Starea salvată este CANDIDATE_PRODUCED, cu promovarea în așteptare.

## Pilotul NEXUS-081R1

Rulare train-20261219T215422-1797717262918557600. Durata totală a fost de 36 s. Vârful raportat a fost de 1,17 GB RAM și 244 MB alocați CUDA. Fișierele protejate și ponderile istorice verificate de rulare au rămas neschimbate.

| Pas | Engleză → reprezentare, dev | Reprezentare → engleză, dev | Pierdere de antrenament | Pierdere dev | Actualizări cu fundamentare cumulată |
|---:|---:|---:|---:|---:|---:|
| 1 | 0/24 | 0/24 | 8.920 | 4.214 | 0 |
| 64 | 0/24 | 3/24 | 5.752 | 1.859 | 3 |
| 128 | 6/24 | 6/24 | 3.368 | 1.135 | 7 |

La pasul 128, fiecare direcție a reușit în 6 din cele 24 de cazuri dev. Conservarea sensului pe ciclul complet nu a fost măsurată. Proiecția de revizuire a primit gradient nenul la pașii 72 și 128. Pentru a stabili dacă feedbackul corectează interpretări, sunt necesare comparațiile pe aceleași cazuri între feedback verificat, feedback dezactivat și feedback amestecat.

Rularea 081 originală a executat 71 de actualizări și s-a oprit la pregătirea pasului 72 cu eroarea bad initial traces. R1 păstrează traseul R6 cu două hopuri și trimite către repararea primei tranziții un contract cu un hop. Rularea R1 a trecut de punctul de întrerupere. Arhiva păstrează raportul și checkpointurile ambelor rulări.

## Reevaluarea checkpointurilor 080-C-R3

Rulare r3-final-20261219T214730-1797716850250784300. Același set sigilat avea 60 de cazuri per braț, dintre care 52 determinabile, cu referință tipizată.

| Braț | Pas | Răspuns corect conform graderului | Legare exactă | Reușită comună pe cazurile determinabile |
|---|---:|---:|---:|---:|
| supervised | 1 | 3/60 | 0/60 | 0/52 |
| supervised | 192 | 9/60 | 0/60 | 0/52 |
| grounded | 1 | 3/60 | 0/60 | 0/52 |
| grounded | 192 | 11/60 | 0/60 | 0/52 |

Checkpointurile R3 de la pasul 192 au crescut scorul de răspuns în ambele brațe. Ambele au rămas la 0 legări exacte și 0 reușite comune. Reevaluarea confirmă că alegerea pasului 1 nu explică singură lipsa de generalizare semantică observată în R3.

## Acoperirea rezultatelor

La momentul exportului erau disponibile pilotul R1, rularea 081 întreruptă și reevaluarea R3. Examenul 081R1, testul de conservare pe enunțuri independente, ablațiile și reluarea retenției încă nu au rapoarte salvate. Scorurile dev servesc selecției checkpointului. Verdictul de promovare rămâne în așteptare.

Arhiva include sursa ambelor versiuni 081, sursa R3 folosită de reevaluare, rapoartele brute, predicțiile și notarea R3, checkpointurile 081 și 081R1 cu fișierele lor de integritate. Manifestele referă runtime-ul istoric și modelele înghețate din proiectul local.
