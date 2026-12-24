# Auditul corelațiilor de curriculum

R1 alege familia cu i modulo 12 și construcția ancorei cu i modulo 3. R2 reutilizează setul de 384 de exemple. Întrucât 3 divide 12, familia determină indicele construcției în corpusul istoric. Indicele se referă la o alegere în cadrul familiei de relații, unde enunțurile efective pot folosi cuvinte diferite. Această asociere este o proprietate a generatorului.

| Asociere | Corpus istoric, biți MI | A, martor potrivit | B/C, decorrelat |
|---|---:|---:|---:|
| Familie × indicele construcției | 1,585 | 1,585 | 0,094 |
| Familie × lungimea enunțului | 2,355 | 2,355 | 1,796 |
| Familie × poziția entității | 1,531 | 1,497 | 0,896 |
| Rol × poziția tokenului | 1,406 | 1,308 | 1,076 |
| Cantitate discretă × construcție | 0,546 | 0,553 | 0,545 |
| Interval de cantitate × construcție | 0,035 | 0,033 | 0,048 |
| Tip de relație direcțională × ordinea mențiunilor | 0,010 | 0,013 | 0,001 |
| Negație × indicele construcției | 0,018 | 0,018 | 0,007 |
| Lungimea reprezentării native × construcție | 0,626 | 0,626 | 0,053 |

V-ul lui Cramér pentru familie × construcție scade de la 1,000 la 0,201. Asocierea negației cu markerul lexical și poziția lui rămâne puternică. Lungimea păstrează o parte din informația legitimă despre numărul de cadre și structură. Estimatorul pentru cantități individuale are celule rare. Tabelele pe intervale de zece sunt o verificare suplimentară. Valorile descriptive nu sunt teste de semnificație.

Poziția unui rol se măsoară în clauza corespunzătoare referinței, folosind prima potrivire exactă în acea clauză. Tabelele complete, informația mutuală, informația mutuală normalizată și V-ul lui Cramér sunt în rularea audit-20261220T141850-1797776330240112000. Auditul demonstrează confuzia posibilă în date. Efectul ei asupra învățării rămâne de măsurat.
