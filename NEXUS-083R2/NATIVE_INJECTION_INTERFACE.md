# Interfețele de injecție

**R6 / 019R1.** Contractul original acceptă muchii tipizate, adresă de interogare, direcție și număr de hopuri. R6 încorporează prompturi de muchie de șapte tokeni cu delimitatori. Capturăm vectorul de lățime 1024 al ultimului token al muchiei, după blocurile 0 și 1. Injectorul 019R1 înlocuiește același slot înaintea citirilor recurente. Masca, ordinea muchiilor, distractorii, interogarea și feedbackul continuu sunt cele ale execuției native.

**Frontier R7/006.** R7 are o intrare de 1024 per muchie și un encoder de 128 per slot. Capturăm și injectăm la ieșirea encoderului într-un tensor [caz, muchie, 128]. Endpointurile neuronale, masca, adiacența 16 × 16, propagarea și controlerul de oprire 006 rămân active. Salvează distanța, motivul opririi, pașii și numărul apelurilor. Activarea R6 de lățime 1024 și slotul R7 de lățime 128 au contracte distincte. Dreptunghiul este construit la nivelul 019R1 și trecut prin encoderul R7 înghețat înaintea injecției.

Muchia țintă lipsește din graful scaffold. Variantele contrafactuale primesc graful scaffold și același slot, iar sursa activării se schimbă. Celelalte muchii rămân fapte publice în acest diagnostic nativ. Graful complet servește pentru etalon și pentru captură. Adresele de început și țintă sunt furnizate de evaluarea nativă A. Distanța etalon este validată numai de evaluator. Un viitor traseu brut trebuie să aducă propriile adrese și obiective din dovezi lingvistice sau din context independent.

| Semantică | Domeniu și limită |
|---|---|
| Adrese de entități, direcție, muchii multiple, hopuri | Reprezentate în graf și validate causal istoric în slotul R6 pentru editarea unei muchii. |
| Identitatea obiectului, proprietate, posesie, cantitate | Reprezentate în contractul tipizat de inventar și VM. Nu există aici un slot neuronal validat care să înlocuiască aceste câmpuri. |
| Negație și informație insuficientă | Contractele păstrează polaritatea și deciziile de abținere. Un fals de inventar și lipsa unei muchii au sensuri diferite. |
| Întrebare / obiectiv | Direcția, hopurile și adresa țintă sunt intrări publice în contractele native. Extragerea autonomă a acestor informații rămâne nemăsurată. |
| Ordine operațională | Lanțurile de muchii au recurență nativă. Operațiile matematice pe inventar păstrează programul tipizat în 015G/080. |
