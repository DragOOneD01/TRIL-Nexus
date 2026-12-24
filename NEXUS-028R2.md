# NEXUS-028R2 — Răspunsuri în limbaj uman

Stare `IMPLEMENTED_NOT_RUN`. Revizia răspunde la problema observată în consola 028R1. Aceasta afișa planul și urma nativă ca JSON chiar când generatorul de limbaj nu păstra argumentele. Exemplul raportat avea o categorie cerută de două ori, un rezultat duplicat și o verbalizare respinsă.

## Rulare

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r2.py --device cuda
```

Consola afișează mesaje în română. Pentru clasificări și rute propuse din text, afișează interpretarea și cere confirmarea înainte de a prezenta răspunsul. Când propunerea repetă aceeași întrebare, execuția a rămas incompletă sau verbalizarea a alterat datele, consola cere o reformulare. Calculul formal și graful furnizat explicit continuă prin calea nativă. Verbalizările de interfață descriu statutul, premisele și rezultatele efectiv primite de la TRIL. Ele sunt formulări fixe de prezentare, fără răspunsuri sau reguli de domeniu încorporate.

Modul de intrare și checkpointul lingvistic rămân cele din 028R1. Consola în română nu adaugă competență de înțelegere a românei sau de conversație generală. Căutarea în surse publice rămâne opțională prin `--online`.

## Reutilizare și verificare

- 028R1 rămâne disponibil cu evaluatorul semantic și trasarea originală. 028R2 folosește restaurarea sa pentru 015IR3, 027R3 și checkpointul experimental 028. Nu există dependențe sau ponderi noi.
- Fiecare sesiune creează un director nou sub `runs/NEXUS-028R2-CONVERSATION-CONSOLE/`. `turns.jsonl` leagă mesajul afișat de propunere și rezultatul nativ. `diagnostics.log` păstrează ieșirea de diagnostic a componentelor. `summary.json` include părinții, starea, verificarea integrității și limita de 2 GiB pentru allocatorul CUDA. Inventarul de amprente se verifică înainte și după sesiune. Bugetul consolei este de 600 s, verificat între ture.
- Pentru acceptare, repetă întrebarea care a produs clasificarea duplicată și verifică dacă interfața cere clarificarea. Verifică apoi un calcul formal, un operand lipsă, o clasificare coerentă confirmată și una corectată de interlocutor. Compară fiecare mesaj cu `turns.jsonl`. Competența lingvistică și retenția cer aceleași examene independente definite pentru 028R1. Testele rămân la proprietar și promovarea este în așteptare.
