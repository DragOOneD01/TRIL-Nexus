# NEXUS-146R3R1 owner run guide

**Fix pentru eroarea `Seal mismatch at ...\AGENTS.md` din NEXUS-146R3.**

## Cauza erorii

`NEXUS-090R4/run.py:verify()` verifica manifestul istoric care fixeaza si hash-ul
fisierului `AGENTS.md` din radacina repo-ului. Acel fisier de documentatie s-a
schimbat legitim dupa lansarea NEXUS-090R4, deci `verify()` se oprea inainte de
a porni conversatia. Nu era o corupere a codului/checkpoint-ului.

## Ce face R3R1

- verifica **toate** intrarile din lantul de manifeste NEXUS-090R4/R3/R2/R1;
- orice mismatch pe fisiere runtime (`.py`, date, manifeste, checkpoint) opreste
  sesiunea (fail-closed);
- mismatch-urile doar pe documentatie (`.md`) sunt raportate explicit ca
  `documentation_drift` si nu blocheaza executia (documentatia nu este cod);
- pastreaza `provenance_status = MISMATCH` daca manifestul istoric complet nu
  corespunde, plus `runtime_provenance_status = VERIFIED` daca runtime-ul si
  checkpoint-ul sunt intacte;
- reutilizeste read-only stiva conversationala validata NEXUS-090R4
  (`Dialogue090R4`), aceeasi ca la `NEXUS-090R4 --mode interactive`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R3R1\first_contact.py --device cuda --out .\NEXUS-146R3R1\runs\first-contact-1
```

Daca folderul exista, foloseste `first-contact-2`.

## Comenzi in sesiune

`/help`, `/examples`, `/state`, `/about`, `/quit`.

## Exemple de incercat

```text
I have 10 boxes and 10 penguins.
How many boxes do I have?
How many penguins do I have?
In a warehouse are 10 red boxes and 10 yellow boxes. How many boxes are in the warehouse?
Elin owns 31 marnots.
How many marnots does Elin have left?
Plivets means hand-carved counting tokens.
```

## Limite oneste

- fara model invatat de identitate/self: `Who am I?` / `what can you say about
  you?` nu au raspuns cognitiv (foloseste `/about` doar pentru metadata stivei);
- `How many items in total?` peste tipuri diferite de item nu e suportat de
  nucleul validat; intreba pe item (`boxes`, `penguins`, ...); suma pe acelasi
  item cu atribute diferite este suportata;
- orice iese din contract ramane `UNRESOLVED` cu explicatie, fara fabricare;
- dupa iesire trimite `NEXUS-146R3R1\runs\first-contact-1\LIVE_REPORT.md`.
