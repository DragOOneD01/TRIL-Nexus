# NEXUS-170-AUDIT — Native Educational Interface Inventory (owner run guide)

**Inventar read-only al interfețelor educaționale native și competențelor
reutilizabile din ultimele versiuni L/W/P/C/S** — conform clarificării
owner-ului, doar:
- **L**: `NEXUS-167R5/letter_runtime.py` (runtime-ul folosit de R5R4);
- **W**: `NEXUS-167R6/word_runtime.py`;
- **P**: `NEXUS-167R7/phrase_runtime.py`;
- **C**: `NEXUS-167R8/structure_runtime.py`;
- **S**: `NEXUS-167R9/semantic_runtime.py`;
- **S latest**: `NEXUS-167R11T4/tier4_runtime.py` (lexicon 3000 concepte).

## Ce face

- Verifică sumarele înghețate L/W/P/C/S/Tier4 (status, gates, mastery,
  promotion) și hash-urile artefactelor părinte înregistrate în Tier-4.
- Extrage **static AST** clasele, metodele publice, funcțiile, semnăturile și
  SHA-256 pentru cele 6 fișiere runtime; nu importă și nu execută module din
  proiect; nu antrenează, nu rulează inferență, nu accesează rețeaua.
- Scrie `NATIVE_EDUCATIONAL_INTERFACE_INVENTORY.md` (livrabilul principal),
  `INTERFACE_INVENTORY.json`, `REUSE_MATRIX.json`, `REUSE_MATRIX.md`,
  `REPORT.md`, `summary.json`, `manifest.json`.
- Rezumă reutilizarea pentru curriculumul englez: forms→concept în W
  (sinonime/multiple forme pot merge spre același concept; aceeași formă cu
  concept diferit dă conflict), fraze/construcții în P, structuri explicite în
  C, atomi tipați/claims în S, lexiconul 3000 existent în Tier-4 — **fără
  parser**.
- Notează limitele: W are un concept per formă (polysemy/context necesită
  extensie nouă versionată); L acoperă doar literele din spațiul învățat;
  P/C primesc tokeni/structuri publice explicite, nu parsează sintaxă;
  S are atomi opaci, semantică revizuibilă fără veto; extinderea se face doar
  în versiune nouă, păstrând jurnalele vechi.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-AUDIT\audit.py --out .\NEXUS-170-AUDIT\runs\audit-v1
```

Dacă folderul există, folosește `audit-v2`. După rulare trimite
`NEXUS-170-AUDIT\runs\audit-v1\NATIVE_EDUCATIONAL_INTERFACE_INVENTORY.md`
(precum și `REPORT.md` / `REUSE_MATRIX.md`).
