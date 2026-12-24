# Comparația învățării

A/B/C pornesc din aceeași stare R1 la pasul 128. AdamW este inițializat la 5e-4 și seed-ul implicit este 81091. Nici hard-contrast, nici role-pointer nu intră în funcția obiectivă. Păstrăm cele 394030 de ponderi ale traducătorului. R6, Academy, legarea, verificarea, recuperarea și execuția nativă rămân înghețate.

Bugetul primar este 384 de actualizări noi. Evaluările comune pentru selecție sunt la 128, 192, 256, 384 și 512. C poate verifica suplimentar pragul de stadiu la 320 și 448. Un braț primar întrerupt înainte de termen rămâne incomplet pentru comparația la buget egal. Raportăm separat metricile identice cu dev R2 și diagnosticele suplimentare de structură. Păstrăm curbele, expunerea, forward traces, gradientul encoderului și al proiecției R6 și resursele măsurate local.

D se deschide numai dacă un B/C complet câștigă cel puțin două traduceri directe exacte față de A pe dev, păstrând scorurile de traducere inversă și de comportament HRL. Comparăm aceeași mașină, același seed și același buget. D restaurează optimizatorul, samplerul și stările RNG de la checkpointul selectat. Limita cumulativă este 1024 și există oprire după două evaluări succesive fără câștig semantic. Dacă testul are putere redusă, repetăm comparația cu un al doilea seed înaintea unei concluzii cauzale puternice.

La livrare, A/B/C/D sunt protocoale executabile. Rezultatele de antrenament R3 nu există încă.
