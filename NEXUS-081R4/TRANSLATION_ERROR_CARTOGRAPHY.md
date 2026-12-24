# Cartografia erorilor

Notarea predicțiilor arhivate ale celor două checkpointuri acoperă 74 de cazuri istorice și 86 sintetice, în cele cinci condiții vechi. Mai jos sunt primele abateri observabile pentru brațul verificat.

- Istoric, martor. 48 markere relaționale sau de cadru, 18 pointeri de obiect și o încheiere prematură.
- Istoric, progressive. 26 markere, 14 pointeri de obiect, patru încheieri premature, trei pointeri de entitate, trei cazuri de negație și trei cazuri de direcție.
- Sintetic, martor. 41 pointeri de entitate, 33 markere și 12 pointeri de obiect.
- Sintetic, progressive. 38 pointeri de entitate, 34 markere și 14 pointeri de obiect.

Poziția primei abateri este localizare la ieșire. Cadrele lipsă, aparițiile greșite și terminarea sunt marcate separat. Modurile prefix și recovery separă decodarea liberă de continuarea cu prefix corect și de continuarea după o singură perturbare în prefixul evaluatorului. O continuare bună condiționată de prefix nu certifică traducerea autonomă. Din cauza caracterului autoregresiv, o eroare ulterioară poate dispărea sub prefix corect fără ca decodorul să fi învățat să repare singur prima alegere.
