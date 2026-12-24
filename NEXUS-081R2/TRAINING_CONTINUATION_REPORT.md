# Protocolul de continuare

Controlul pornește din checkpointul 081R1 de la pasul 128 și reutilizează toate componentele și coeficienții obiectivului de antrenament R1. Se păstrează vocabularul, cele 384 de exemple, ordinea eșantionării reluată după 128 de selecții și programarea pierderilor după pasul cumulativ. AdamW este inițializat la 5e-4. Checkpointul R1 stochează numai ponderi și metadate. Momentele optimizatorului și fluxul aleatoriu PyTorch reîncep, deci controlul este o continuare a ponderilor cu optimizator reinițializat.

Se măsoară restaurarea la 128, apoi 192, 256, 384 și 512 cât permite regula de oprire. Controlul se oprește dacă două evaluări succesive au pierdere în scădere fără un câștig nou în numărul de traduceri exacte pe dev. Bugetul maxim este 384 de actualizări noi și 20 de minute per braț. Raportul păstrează pierderi, scoruri în ambele direcții, copiere, echivalență, cicluri, execuție nativă, gradient și resurse. Selectarea rămâne suma traducerilor exacte pe dev, cu departajare după pierderea dev. Checkpointurile noi păstrează optimizerul.

Numai un control complet sau oprit de regula de stagnare, care ratează praguri intermediare, deschide brațele hard-contrast sau role-pointer. Fiecare braț pornește din același checkpoint R1 și folosește bugetul efectiv al controlului. Hard-contrast întărește termenul comparativ pentru negative cu diferențe semantice punctuale. Role-pointer adaugă doar obiectivul auxiliar de copiere. Nu se extinde capacitatea modelului.

Stare la livrare. Antrenamentul, examenul și retenția sunt executate de proprietar. Continuitatea la pasul 128, curbele noi și câștigurile nu sunt încă măsurate.
