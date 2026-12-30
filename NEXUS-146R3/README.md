# NEXUS-146R3 owner run guide

**First contact live reparat: reutilizeaza stiva conversationala validata
NEXUS-090R4 (vocabular deschis), nu parserul ingust din NEXUS-146R2.**

## De ce a eșuat varianta anterioară

`NEXUS-146R2/first_contact.py` folosea doar modelul NEXUS-136R4 + parserul
template `"<owner> has <number> <color> <item>"` cu 6 itemi si 4 culori. De
aceea `"I have 10 boxes..."` era respins (owner `in`, fara culoare) si
`"Who am I?"`/orice iesea din template era refuzat. Stiva istorica validata
NEXUS-090R4 stie deja `"I have ..."`, itemi necunoscuti (`penguins`, `zorvaks`),
cantitati, definitii, context si persistenta.

## Ce face NEXUS-146R3

- importa read-only `NEXUS-090R4/run.py` (`verify` + `setup`) si
  `Dialogue090R4`; ruleaza aceeasi stiva ca `NEXUS-090R4 --mode interactive`;
- salveaza sesiunea in folder nou sub `NEXUS-146R3/runs/` (snapshots,
  `transcript.jsonl`, `summary.json`, `LIVE_REPORT.md`);
- comenzi: `/help`, `/examples`, `/state`, `/about`, `/quit`;
- fara antrenament, fara LLM extern, fara internet; `promotion = NONE`.

## Comanda (o linie)

Dintr-o singura linie, din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R3\first_contact.py --device cuda --out .\NEXUS-146R3\runs\first-contact-1
```

Daca folderul exista, foloseste `first-contact-2`.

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

## Limite reale (necesare pentru onestitate)

- Nu exista model invatat de identitate/self; intrebari precum `Who am I?` sau
  `what can you say about you?` nu au raspuns cognitiv si raman neacoperite;
  `/about` ofera doar metadata transparenta a harness-ului.
- `How many items in total?` peste tipuri diferite de item nu este suportat de
  nucleul validat; intrebati pe item (`boxes`, `penguins`, ...). Suma pe acelasi
  item cu atribute diferite (`10 red boxes + 10 yellow boxes`) este ruta validata.
- Orice iese din contractul conversational validat ramane `UNRESOLVED` cu
  explicatie, fara raspuns inventat.
- Dupa iesire trimite `NEXUS-146R3\runs\first-contact-1\LIVE_REPORT.md`.
