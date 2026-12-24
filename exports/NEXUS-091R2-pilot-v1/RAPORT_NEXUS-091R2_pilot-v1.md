# Raport NEXUS-091R2 — pilot-v1

Verdictul rulării este **INSUFFICIENT_VERIFIED_LESSONS**. Rularea a terminat generarea și verificarea, fără excepție, în 3.224,344 secunde. Nu a trecut la optimizare. Rezultatul nu măsoară generalizarea unui traductor antrenat.

## Admiterea lecțiilor

| Familie | Propuse | Au trecut filtrul | Respinse | Incluse în corpus | Necesare | Incluse cu reformulare lexicală |
|---|---:|---:|---:|---:|---:|---:|
| Declarații | 512 | 477 | 35 | 256 | 256 | 217 |
| Tranziții de inventar | 512 | 52 | 460 | 52 | 256 | 0 |
| Întrebări | 512 | 327 | 185 | 256 | 256 | 0 |
| Compoziții | 512 | 111 | 401 | 111 | 256 | 67 |
| **Total** | **2.048** | **967** | **1.081** | **675** | **1.024** | **284** |

Rata de admitere până la echilibrare a fost de 47,2%. Corpusul a rămas cu 349 de lecții sub țintă, dintre care 204 lipsesc la tranziții și 145 la compoziții. Surplusul de la declarații și întrebări a fost limitat la 256 per familie de protocolul pilotului. Dintre cele 675 de lecții incluse, 284 conțin o reformulare lexicală față de enunțul sursă, sau 42,1%. Pragul de variație nu explică oprirea.

## Ce arată diagnosticul

Cele 1.081 respingeri se împart în 877 interpretări native care nu au coincis exact cu operațiile așteptate, 163 lipsuri ale unei forme literale necesare mecanismului de copiere și 41 duplicate de suprafață. O respingere din prima categorie măsoară dezacordul filtrului, fără să decidă singură dacă engleza era corectă.

În 212 tranziții și 57 compoziții respinse pentru interpretare nativă, cuvintele și cifrele formulate de profesor au rămas identice cu enunțul sursă după normalizarea de audit. De exemplu, „Leriel loses 6 yellow tools.” a fost returnat neschimbat și tot a fost respins. Asta indică o problemă între țintele autorate și acoperirea actuală a verificatorului. Alte formulări au căzut la copiere după schimbări precum „1 red cups” în „1 red cup” sau „5” în „five”. Filtrul are nevoie de o comparație pe enunțurile sursă înainte ca refuzurile să poată fi atribuite profesorului.

Toate cele 52 de tranziții admise și toate cele 327 de întrebări admise au păstrat același șir lexical ca sursa. A lipsit astfel dovada că reformulările Qwen din aceste două familii au intrat în corpus. O creștere uniformă a numărului de apeluri ar conserva blocajul de acoperire atât timp cât sursele nevalidate și confuziile la copiere rămân în flux.

## Antrenament, generalizare și resurse

- Qwen a făcut 512 apeluri secvențiale pentru 2.048 de propuneri. Etapa a durat 2.649,75 s. Ollama a raportat eliminarea modelului din memorie la final. Valoarea maximă de memorie video eșantionată a fost 3.140.495.604 octeți.
- Antrenamentul a avut **zero actualizări**. Directorul rulării nu conține checkpointuri de pilot, raport de fit sau evenimente TRAIN ori DEVELOPMENT.
- **Generalizarea nu a fost măsurată.** Pilotul nu a produs scoruri pe dezvoltare sau examen. Rezultatul privește filtrul corpusului.

Arhiva păstrează sursa, configurația, lecțiile brute, corpusul admis, diagnosticul și rapoartele sigilate. Analiza folosește exclusiv artefactele existente. Nu s-au pornit alte rulări.
