# Interfețele reprezentărilor

| Interfață | Dimensiuni și convenții observate |
|---|---|
| Academy R13 | 4096 intrări lexicale hash, lățime 192. Primește ID lexical, trigramă prefix/sufix, două semnale ortografice, poziție, indicator de propoziție și mască. Contextul utilizat de 081 este norma finală 2, apoi media pe tokenii valizi. |
| 005R6 Soft Feedback | Vocabular 260, lățime 1024, 8 blocuri și 16 capete. Muchia de forma R:A>B are șapte tokeni cu delimitatori. Originea și destinația sunt pozițiile 3 și 5 în indexare de la zero. Activările 019R1 sunt extrase din embedding, blocul 1 și ieșirea blocului 2. |
| 005R7/006 | Encoder de muchii la 128, câte 2 × 16 logituri de capăt, adiacență 16 × 16, stare de sosire cu 16 adrese și controler 12 → 48 → 48 → 3. Capturăm propagările și apelurile efective ale controlerului. |
| Binding/VM | Rolurile sunt referințe tipizate către adrese sau sloturi. Inventarul livrează cantități, proprietăți și operații drept premise tipizate către VM. O asociere între cantitate și o activare Frontier poate fi indirectă. |
| 028R9 / checkpoint 081R1 | 46 de tokeni generați, lățime 64, 129 poziții și patru capete. Intrarea adună reprezentările lexicale, de caractere, de formă, de poziție și vectorul Academy proiectat de la 192 la 64. Logiturile de ieșire au 46 + L poziții, unde L include markerul de direcție. Proiecția de revizuire are 6 → 64. |

R9 copiază poziții de sursă, fără un dicționar închis de entități. Forma deloc echivalentă a celor trei ABI-uri motivează măsurarea dinamică. Tensorii nu sunt realiniați sau injectați dintr-un spațiu în altul în faza curentă.
