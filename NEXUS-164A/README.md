# NEXUS-164A owner run guide

**164A Cognitive Integration — ponderi 162A înghețate + HRL/nativ în jurul
modelului semantic. Fără antrenament nou.**

## Arme (aceleași rânduri reale, split `salt=NEXUS-158A`)

- **A** — 162A top-1 baseline cu pragul lui înghețat;
- **B** — A + `typed_binding` HRL (validare tip/structură pointeri/sloturi peste
  top-k candidați);
- **C** — B + `verify_repair` (verificare execuție nativă + recuperare din
  candidații typed-valizi);
- **D** — bucla completă cu **8 contracte**: `recall`, `soft_feedback`,
  `acquire_program`, `typed_binding`, `verify_repair`, `frontier`, `cost_vm`,
  `formal_vm` + jurnal de memorie; ordinea contractelor e aleasă de
  **HRL Composer** (`nexus021r1.graph` + `composer.paths`); `frontier` se
  abține la ambiguitate/tie în loc să aleagă arbitrar;
- **E** — referință specificație structurată (graf din curriculum → sinteză
  nativă 157A cu gap guard → J1–J8 152B → VM nativ 151).

Se raportează corecte/greșite/abțineri, **recuperări** (wrong→correct,
abstain→correct) și **regresii** (correct→wrong, correct→abstain) față de A,
statistici typed/repair/frontier/memory, `planner_calls` și ordinea HRL.

Fără antrenament/greutăți noi; fără SVAMP/GSM8K training; fără test oficial
GSM8K; fără LLM extern; fără Colab; `promotion = NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164A\run.py --device cuda --license-ack --out .\NEXUS-164A\runs\cognitive-integration-v1
```

Dacă folderul există, folosește `cognitive-integration-v2`. Opțional
`--frontier-margin 0.02`. După rulare trimite
`NEXUS-164A\runs\cognitive-integration-v1\REPORT.md`.
